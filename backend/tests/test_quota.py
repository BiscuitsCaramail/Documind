import uuid
from datetime import UTC, datetime, timedelta

import pytest
from app.core.config import settings
from app.core.errors import AppError
from app.database import SessionLocal
from app.models import ChatSession, Document, DocumentChunk
from app.services import quota_service
from app.workers.tasks import process_document_task

from tests.conftest import register_user

PASSWORD = "Password123!"


def _auth_headers(client, *, email: str = "quota@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _user_id(client, headers: dict[str, str]) -> uuid.UUID:
    return uuid.UUID(client.get("/api/v1/me", headers=headers).json()["id"])


def _create_document(
    user_id: uuid.UUID,
    *,
    status: str = "completed",
    with_chunk: bool = True,
) -> uuid.UUID:
    with SessionLocal() as db:
        document = Document(
            user_id=user_id,
            filename="meeting.pdf",
            storage_key=f"documents/{user_id}/{uuid.uuid4()}.pdf",
            status=status,
            page_count=1,
            file_size=1024,
        )
        db.add(document)
        db.flush()
        if with_chunk:
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    user_id=user_id,
                    chunk_index=0,
                    page_number=1,
                    content="The access review is due by 2027-02-28.",
                    embedding=[1.0] + [0.0] * (settings.EMBEDDING_DIMENSION - 1),
                )
            )
        db.commit()
        return document.id


def test_consume_tracks_usage_and_remaining() -> None:
    assert quota_service.remaining(quota_service.GENERATION) == settings.AI_DAILY_GENERATION_LIMIT

    quota_service.consume(quota_service.GENERATION)
    quota_service.consume(quota_service.GENERATION)
    quota_service.consume(quota_service.EMBEDDING)

    assert quota_service.used(quota_service.GENERATION) == 2
    assert quota_service.used(quota_service.EMBEDDING) == 1
    assert (
        quota_service.remaining(quota_service.GENERATION) == settings.AI_DAILY_GENERATION_LIMIT - 2
    )
    assert quota_service.is_paused() is False


def test_limit_pauses_and_blocks_further_calls(monkeypatch) -> None:
    monkeypatch.setattr(settings, "AI_DAILY_GENERATION_LIMIT", 2)

    quota_service.consume(quota_service.GENERATION)
    quota_service.consume(quota_service.GENERATION)

    with pytest.raises(AppError) as excinfo:
        quota_service.consume(quota_service.GENERATION)

    assert excinfo.value.code == "AI_QUOTA_EXHAUSTED"
    assert excinfo.value.status_code == 503
    assert quota_service.is_paused() is True
    assert quota_service.paused_reason() == "daily_budget"

    # A paused budget blocks other kinds too, so the worker stays idle.
    with pytest.raises(AppError):
        quota_service.consume(quota_service.EMBEDDING)


def test_pause_ends_with_the_bangkok_day(monkeypatch) -> None:
    quota_service.trip("provider_429")
    assert quota_service.is_paused() is True

    tomorrow = quota_service._today() + timedelta(days=1)
    monkeypatch.setattr(quota_service, "_today", lambda now=None: tomorrow)

    assert quota_service.is_paused() is False
    assert quota_service.status()["paused"] is False


def test_status_endpoint_reports_the_budget(client) -> None:
    quota_service.consume(quota_service.GENERATION)
    quota_service.consume(quota_service.EMBEDDING)
    quota_service.consume(quota_service.EMBEDDING)

    response = client.get("/api/v1/health/ai-quota")

    assert response.status_code == 200
    body = response.json()
    assert body["paused"] is False
    assert body["generation"]["used"] == 1
    assert body["generation"]["limit"] == settings.AI_DAILY_GENERATION_LIMIT
    assert body["generation"]["remaining"] == settings.AI_DAILY_GENERATION_LIMIT - 1
    assert body["embedding"]["used"] == 2
    assert body["resume_at"] is not None


def test_upload_is_rejected_while_paused(client) -> None:
    headers = _auth_headers(client)
    quota_service.trip("daily_budget")

    response = client.post(
        "/api/v1/documents",
        files={"file": ("meeting.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "AI_QUOTA_EXHAUSTED"
    assert error["details"]["paused_reason"] == "daily_budget"


def test_worker_skips_processing_while_paused(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id, status="queued", with_chunk=False)
    quota_service.trip("daily_budget")

    process_document_task.run(str(document_id))

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        assert document.status == "queued"
        assert document.attempt_count == 0


def test_quota_error_mid_processing_returns_document_to_the_queue(client, monkeypatch) -> None:
    from app.workers import tasks as worker_tasks

    class _Extracted:
        text = "Meeting notes"
        pages: list = []
        char_count = len(text)

    def _quota_hit(_text: str):
        raise AppError("AI_QUOTA_EXHAUSTED", "budget spent", 503)

    monkeypatch.setattr(worker_tasks.gemini_service, "generate_summary", _quota_hit)
    monkeypatch.setattr(worker_tasks.storage_service, "download_pdf_bytes", lambda _key: b"%PDF")
    monkeypatch.setattr(worker_tasks.pdf_service, "extract_text", lambda _pdf: _Extracted())

    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id, status="queued", with_chunk=False)

    process_document_task.run(str(document_id))

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        assert document.status == "queued"
        assert document.error_code is None
        assert document.attempt_count == 0


def test_queue_timeout_is_deferred_while_paused(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id, status="queued", with_chunk=False)

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        stale = datetime.now(UTC) - timedelta(minutes=31)
        document.created_at = stale
        document.updated_at = stale
        db.commit()

    quota_service.trip("daily_budget")
    paused = client.get(f"/api/v1/documents/{document_id}/status", headers=headers)
    assert paused.json()["status"] == "queued"

    quota_service.clear_pause()
    expired = client.get(f"/api/v1/documents/{document_id}/status", headers=headers)
    assert expired.json()["status"] == "failed"
    assert expired.json()["error_code"] == "QUEUE_TIMEOUT"


def test_chat_is_blocked_while_paused(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id)

    created = client.post(
        "/api/v1/chat/sessions", json={"document_id": str(document_id)}, headers=headers
    )
    assert created.status_code == 201
    session_id = created.json()["id"]

    quota_service.trip("provider_429")

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": "When is the access review due?"},
        headers=headers,
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "AI_QUOTA_EXHAUSTED"

    with SessionLocal() as db:
        assert db.get(ChatSession, uuid.UUID(session_id)) is not None
