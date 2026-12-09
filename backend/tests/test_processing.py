import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pymupdf
import pytest
from app.core.config import settings
from app.core.errors import AppError
from app.database import SessionLocal
from app.models import Document
from app.schemas.summary import SummaryPayload
from app.schemas.task import TaskExtractionPayload
from app.services import gemini_service, pdf_service, task_extraction
from app.workers.tasks import process_document_task
from celery.exceptions import Retry

from tests.conftest import register_user

PASSWORD = "Password123!"


@pytest.fixture(autouse=True)
def _stub_task_extraction(monkeypatch) -> None:
    """Processing tests focus on summary/status; task extraction is covered in test_tasks.py."""
    monkeypatch.setattr(
        task_extraction,
        "extract_tasks",
        lambda _: TaskExtractionPayload(tasks=[]),
    )


def _text_pdf(pages: int = 1) -> bytes:
    pdf = pymupdf.open()
    for index in range(pages):
        page = pdf.new_page()
        body = (
            f"Page {index + 1}. This quarterly meeting covers the product roadmap, "
            "the hiring plan, and the approved budget for the next quarter. "
            "The team agreed to deliver the document intelligence beta by March."
        )
        page.insert_textbox(pymupdf.Rect(72, 72, 520, 760), body, fontsize=11)
    data = pdf.tobytes()
    pdf.close()
    return data


def _blank_pdf(pages: int = 1) -> bytes:
    pdf = pymupdf.open()
    for _ in range(pages):
        pdf.new_page()
    data = pdf.tobytes()
    pdf.close()
    return data


def _auth_headers(client, *, email: str = "user@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _upload(client, headers: dict[str, str], data: bytes | None = None) -> str:
    response = client.post(
        "/api/v1/documents",
        files={
            "file": ("meeting.pdf", data if data is not None else _text_pdf(), "application/pdf")
        },
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()["document_id"]


def _fake_summary(**overrides: Any) -> SummaryPayload:
    values: dict[str, Any] = {
        "summary": "เอกสารสรุปแผนงานประจำไตรมาสและงบประมาณที่ได้รับอนุมัติ",
        "key_points": ["แผนงานไตรมาสถัดไป", "แผนการรับพนักงาน", "งบประมาณที่อนุมัติ"],
    }
    values.update(overrides)
    return SummaryPayload(**values)


def test_extract_text_and_reject_missing_text_layer() -> None:
    extracted = pdf_service.extract_text(_text_pdf(pages=2))

    assert len(extracted.pages) == 2
    assert extracted.pages[0].page_number == 1
    assert "[Page 2]" in extracted.text
    assert extracted.char_count >= settings.MIN_TEXT_LENGTH

    with pytest.raises(AppError) as exc_info:
        pdf_service.extract_text(_blank_pdf())

    assert exc_info.value.code == "NO_TEXT_LAYER"
    assert exc_info.value.status_code == 422


def test_gemini_parser_accepts_fenced_json_and_rejects_invalid_output() -> None:
    payload = gemini_service._parse_summary(
        '```json\n{"summary": "สรุป", "key_points": ["หนึ่ง", "สอง"]}\n```'
    )
    assert payload.summary == "สรุป"
    assert payload.key_points == ["หนึ่ง", "สอง"]

    with pytest.raises(gemini_service.AITransientError):
        gemini_service._parse_summary('{"summary": "", "key_points": []}')


def test_gemini_without_api_key_is_a_permanent_error(monkeypatch) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "replace_me")

    with pytest.raises(gemini_service.AIPermanentError):
        gemini_service.generate_summary("some text")


def test_process_document_stores_summary_and_completes(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)
    payload = _fake_summary()
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: payload)

    process_document_task.run(document_id)

    detail = client.get(f"/api/v1/documents/{document_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["status"] == "completed"
    assert detail.json()["processed_at"] is not None

    summary = client.get(f"/api/v1/documents/{document_id}/summary", headers=headers)
    assert summary.status_code == 200
    body = summary.json()
    assert body["document_id"] == document_id
    assert body["summary"] == payload.summary
    assert body["key_points"] == payload.key_points
    assert body["model_name"] == settings.GEMINI_MODEL


def test_process_document_without_text_layer_fails_permanently(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers, data=_blank_pdf())

    called = False

    def _should_not_run(_: str) -> SummaryPayload:
        nonlocal called
        called = True
        return _fake_summary()

    monkeypatch.setattr(gemini_service, "generate_summary", _should_not_run)

    process_document_task.run(document_id)

    detail = client.get(f"/api/v1/documents/{document_id}", headers=headers)
    assert detail.json()["status"] == "failed"
    assert detail.json()["error_code"] == "NO_TEXT_LAYER"
    assert called is False
    assert (
        client.get(f"/api/v1/documents/{document_id}/summary", headers=headers).status_code == 404
    )


def test_transient_ai_errors_retry_then_fail_after_max_attempts(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)

    def _transient(_: str) -> SummaryPayload:
        raise gemini_service.AITransientError("provider unavailable")

    monkeypatch.setattr(gemini_service, "generate_summary", _transient)

    with pytest.raises(Retry):
        process_document_task.run(document_id)
    after_first = client.get(f"/api/v1/documents/{document_id}", headers=headers).json()
    assert after_first["status"] == "queued"
    assert after_first["attempt_count"] == 1

    with pytest.raises(Retry):
        process_document_task.run(document_id)

    process_document_task.run(document_id)

    after_last = client.get(f"/api/v1/documents/{document_id}", headers=headers).json()
    assert after_last["status"] == "failed"
    assert after_last["error_code"] == "AI_PROVIDER_ERROR"
    assert after_last["attempt_count"] == settings.MAX_JOB_ATTEMPTS


def test_reprocessing_a_completed_document_updates_summary(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    first = _fake_summary(summary="สรุปเวอร์ชันแรก", key_points=["หนึ่ง"])
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: first)
    document_id = _upload(client, headers)
    process_document_task.run(document_id)

    reprocess = client.post(f"/api/v1/documents/{document_id}/reprocess", headers=headers)
    assert reprocess.status_code == 202
    assert reprocess.json()["status"] == "queued"
    assert reprocess.json()["attempt_count"] == 0

    # The previous summary stays visible until the new run succeeds.
    kept = client.get(f"/api/v1/documents/{document_id}/summary", headers=headers)
    assert kept.json()["summary"] == "สรุปเวอร์ชันแรก"

    second = _fake_summary(summary="สรุปเวอร์ชันที่สอง", key_points=["สอง"])
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: second)
    process_document_task.run(document_id)

    updated = client.get(f"/api/v1/documents/{document_id}/summary", headers=headers)
    assert updated.status_code == 200
    assert updated.json()["summary"] == "สรุปเวอร์ชันที่สอง"


def test_reprocess_is_rejected_while_queued(client) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)

    response = client.post(f"/api/v1/documents/{document_id}/reprocess", headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DOCUMENT_BUSY"


def test_reprocess_is_rejected_while_processing(client) -> None:
    headers = _auth_headers(client)
    document_id = uuid.UUID(_upload(client, headers))

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        document.status = "processing"
        document.processing_started_at = datetime.now(UTC)
        db.commit()

    response = client.post(f"/api/v1/documents/{document_id}/reprocess", headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DOCUMENT_BUSY"


def test_duplicate_delivery_is_a_noop(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    payload = _fake_summary(summary="สรุปเดียว", key_points=["หนึ่ง"])
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: payload)
    document_id = _upload(client, headers)

    process_document_task.run(document_id)
    process_document_task.run(document_id)

    with SessionLocal() as db:
        document = db.get(Document, uuid.UUID(document_id))
        assert document is not None
        assert document.attempt_count == 1
        assert document.status == "completed"


def test_summary_is_isolated_between_users(client, monkeypatch) -> None:
    owner = _auth_headers(client, email="owner@example.com")
    other = _auth_headers(client, email="other@example.com")
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: _fake_summary())
    document_id = _upload(client, owner)
    process_document_task.run(document_id)

    response = client.get(f"/api/v1/documents/{document_id}/summary", headers=other)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"


def test_enqueue_failure_marks_document_failed(client, monkeypatch) -> None:
    headers = _auth_headers(client)

    def _broken_delay(*args, **kwargs) -> None:
        raise RuntimeError("broker unavailable")

    monkeypatch.setattr(process_document_task, "delay", _broken_delay)

    response = client.post(
        "/api/v1/documents",
        files={"file": ("meeting.pdf", _text_pdf(), "application/pdf")},
        headers=headers,
    )

    assert response.status_code == 202
    document_id = response.json()["document_id"]
    detail = client.get(f"/api/v1/documents/{document_id}", headers=headers)
    assert detail.json()["status"] == "failed"
    assert detail.json()["error_code"] == "QUEUE_TIMEOUT"


def test_stale_processing_document_is_marked_failed(client) -> None:
    headers = _auth_headers(client)
    document_id = uuid.UUID(_upload(client, headers))

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        document.status = "processing"
        document.processing_started_at = datetime.now(UTC) - timedelta(minutes=16)
        db.commit()

    response = client.get(f"/api/v1/documents/{document_id}/status", headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert response.json()["error_code"] == "PROCESSING_TIMEOUT"
