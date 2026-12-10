import json
import uuid

import pytest
from app.core.config import settings
from app.database import SessionLocal
from app.models import ChatMessage, ChatSession, Document, DocumentChunk, User
from app.services import embedding_service, rag_service
from sqlalchemy import func, select

from tests.conftest import register_user

PASSWORD = "Password123!"


def _vector(primary: float = 1.0, secondary: float = 0.0) -> list[float]:
    return [primary, secondary] + [0.0] * (settings.EMBEDDING_DIMENSION - 2)


def _auth_headers(client, *, email: str = "rag@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _user_id(client, headers: dict[str, str]) -> uuid.UUID:
    return uuid.UUID(client.get("/api/v1/me", headers=headers).json()["id"])


def _create_user() -> uuid.UUID:
    with SessionLocal() as db:
        user = User(
            name="RAG User",
            email=f"rag-{uuid.uuid4()}@example.com",
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        return user.id


def _create_document(
    user_id: uuid.UUID,
    *,
    status: str = "completed",
    chunks: list[tuple[int, str, list[float]]] | None = None,
) -> uuid.UUID:
    with SessionLocal() as db:
        document = Document(
            user_id=user_id,
            filename="meeting.pdf",
            storage_key=f"documents/{user_id}/{uuid.uuid4()}.pdf",
            status=status,
            page_count=3,
            file_size=1024,
        )
        db.add(document)
        db.flush()
        for index, (page_number, content, vector) in enumerate(chunks or []):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    user_id=user_id,
                    chunk_index=index,
                    page_number=page_number,
                    content=content,
                    embedding=vector,
                )
            )
        db.commit()
        return document.id


def test_chunk_pages_keeps_page_boundaries_and_overlap() -> None:
    from app.services.pdf_service import PageText

    chunks = rag_service.chunk_pages(
        [PageText(page_number=1, text="A" * 2500)],
        chunk_size=1000,
        overlap=150,
    )

    assert [len(chunk.content) for chunk in chunks] == [1000, 1000, 800]
    assert [chunk.chunk_index for chunk in chunks] == [0, 1, 2]
    assert all(chunk.page_number == 1 for chunk in chunks)
    assert chunks[0].content[-150:] == chunks[1].content[:150]

    two_pages = rag_service.chunk_pages(
        [
            PageText(page_number=1, text="First page " * 120),
            PageText(page_number=2, text="Second page " * 120),
        ],
        chunk_size=500,
        overlap=50,
    )
    assert {chunk.page_number for chunk in two_pages} == {1, 2}
    assert all(
        ("First page" in chunk.content) != ("Second page" in chunk.content) for chunk in two_pages
    )


def test_index_document_replaces_existing_chunks(monkeypatch) -> None:
    from app.services.pdf_service import PageText

    user_id = _create_user()
    document_id = _create_document(user_id, chunks=[(1, "old chunk", _vector())])

    calls: list[list[str]] = []

    def fake_embed(texts, task_type="RETRIEVAL_DOCUMENT"):
        calls.append(list(texts))
        return [_vector() for _ in texts]

    monkeypatch.setattr(embedding_service, "embed_texts", fake_embed)

    with SessionLocal() as db:
        count = rag_service.index_document(
            db,
            document_id,
            user_id,
            [PageText(page_number=2, text="ข้อความใหม่ " * 200)],
        )

    assert count > 0
    assert calls and "ข้อความใหม่" in calls[0][0]
    with SessionLocal() as db:
        stored = db.scalars(
            select(DocumentChunk).where(DocumentChunk.document_id == document_id)
        ).all()
    assert len(stored) == count
    assert all(chunk.content != "old chunk" for chunk in stored)
    assert all(chunk.page_number == 2 for chunk in stored)


def test_search_chunks_filters_by_similarity_and_orders_results() -> None:
    user_id = _create_user()
    document_id = _create_document(
        user_id,
        chunks=[
            (1, "relevant", _vector(1.0, 0.0)),
            (2, "unrelated", _vector(0.0, 1.0)),
        ],
    )

    with SessionLocal() as db:
        results = rag_service.search_chunks(
            db,
            user_id=user_id,
            document_id=document_id,
            query_vector=_vector(1.0, 0.0),
        )

    assert [result.chunk.content for result in results] == ["relevant"]
    assert results[0].similarity == 1.0


def test_chat_requires_completed_indexed_document(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)

    queued_id = _create_document(user_id, status="queued")
    response = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(queued_id)},
        headers=headers,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DOCUMENT_NOT_READY"

    unindexed_id = _create_document(user_id, status="completed", chunks=[])
    response = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(unindexed_id)},
        headers=headers,
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "DOCUMENT_NOT_INDEXED"


def test_chat_answers_with_real_citation_and_updates_title(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    chunk_text = "กำหนดส่งรายงานประจำปีคือวันที่ 31 มกราคม 2027"
    document_id = _create_document(
        user_id,
        chunks=[(3, chunk_text, _vector(1.0, 0.0))],
    )

    created = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=headers,
    )
    assert created.status_code == 201
    session_id = created.json()["id"]

    with SessionLocal() as db:
        chunk_id = str(
            db.scalar(select(DocumentChunk.id).where(DocumentChunk.document_id == document_id))
        )

    monkeypatch.setattr(
        embedding_service,
        "embed_query",
        lambda _: _vector(1.0, 0.0),
    )
    captured: dict = {}

    def fake_request(prompt, schema, **kwargs):
        captured["prompt"] = prompt
        captured["system"] = kwargs.get("system_instruction")
        return json.dumps(
            {
                "answer": "ต้องส่งภายในวันที่ 31 มกราคม 2027 [1]",
                "used_sources": [1, 99],
                "insufficient": False,
            }
        )

    monkeypatch.setattr("app.services.rag_service.gemini_service.request_structured", fake_request)

    question = "ต้องส่งรายงานประจำปีเมื่อไร"
    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": question},
        headers=headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["user_message"]["content"] == question
    assert body["assistant_message"]["citations"] == [
        {
            "chunk_id": chunk_id,
            "source_number": 1,
            "page_number": 3,
            "snippet": chunk_text,
            "similarity": 1.0,
        }
    ]
    assert body["session"]["message_count"] == 2
    assert body["session"]["title"] == question
    assert "หน้า 3" in captured["prompt"]
    assert captured["system"] and "insufficient" in captured["system"]

    detail = client.get(f"/api/v1/chat/sessions/{session_id}", headers=headers)
    assert detail.status_code == 200
    assert [message["role"] for message in detail.json()["messages"]] == ["user", "assistant"]

    sessions = client.get(
        f"/api/v1/chat/sessions?document_id={document_id}",
        headers=headers,
    )
    assert sessions.status_code == 200
    assert sessions.json()[0]["message_count"] == 2


def test_chat_without_context_does_not_call_generation(client, monkeypatch) -> None:
    headers = _auth_headers(client, email="no-context@example.com")
    user_id = _user_id(client, headers)
    document_id = _create_document(
        user_id,
        chunks=[(1, "เนื้อหาเรื่องแผนการตลาด", _vector(1.0, 0.0))],
    )

    session_id = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=headers,
    ).json()["id"]

    monkeypatch.setattr(embedding_service, "embed_query", lambda _: _vector(0.0, 1.0))

    def fail_if_called(*args, **kwargs):
        raise AssertionError("Gemini must not be called without context")

    monkeypatch.setattr(rag_service.gemini_service, "request_structured", fail_if_called)

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": "ราคาหุ้น Tesla วันนี้เท่าไร"},
        headers=headers,
    )

    assert response.status_code == 201
    assistant = response.json()["assistant_message"]
    assert assistant["content"] == rag_service.NO_CONTEXT_ANSWER
    assert assistant["citations"] == []
    assert assistant["model_name"] is None


def test_chat_session_and_document_ownership(client) -> None:
    owner_headers = _auth_headers(client, email="owner@example.com")
    owner_id = _user_id(client, owner_headers)
    document_id = _create_document(
        owner_id,
        chunks=[(1, "owner content", _vector())],
    )
    session_id = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=owner_headers,
    ).json()["id"]

    other_headers = _auth_headers(client, email="other@example.com")

    assert (
        client.get(f"/api/v1/chat/sessions/{session_id}", headers=other_headers).status_code == 404
    )
    assert (
        client.post(
            "/api/v1/chat/sessions",
            json={"document_id": str(document_id)},
            headers=other_headers,
        ).status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/chat/sessions/{session_id}", headers=other_headers).status_code
        == 404
    )


def test_deleting_document_cascades_chunks_sessions_and_messages(client) -> None:
    headers = _auth_headers(client, email="delete@example.com")
    user_id = _user_id(client, headers)
    document_id = _create_document(
        user_id,
        chunks=[(1, "content", _vector())],
    )
    session_id = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=headers,
    ).json()["id"]

    with SessionLocal() as db:
        db.add(
            ChatMessage(
                session_id=uuid.UUID(session_id),
                role="user",
                content="hello",
                citations=[],
            )
        )
        db.commit()

    assert client.delete(f"/api/v1/documents/{document_id}", headers=headers).status_code == 204

    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(DocumentChunk)) == 0
        assert db.scalar(select(func.count()).select_from(ChatSession)) == 0
        assert db.scalar(select(func.count()).select_from(ChatMessage)) == 0


def test_embedding_service_validates_dimension_and_transient_errors(monkeypatch) -> None:
    class FakeResponse:
        def __init__(self, status_code: int, payload: dict) -> None:
            self.status_code = status_code
            self._payload = payload

        def json(self) -> dict:
            return self._payload

    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-key")
    with pytest.raises(embedding_service.AITransientError):
        embedding_service._validate_dimensions([[0.1, 0.2]])

    monkeypatch.setattr(
        embedding_service.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(429, {}),
    )
    with pytest.raises(embedding_service.AITransientError):
        embedding_service._embed_batch(["hello"], "RETRIEVAL_DOCUMENT")

    assert embedding_service.embed_texts([]) == []


def test_index_document_requires_valid_chunk_settings() -> None:
    with pytest.raises(ValueError):
        rag_service.chunk_pages([], chunk_size=0)


def test_session_not_found_is_404(client) -> None:
    headers = _auth_headers(client, email="missing@example.com")
    response = client.get(f"/api/v1/chat/sessions/{uuid.uuid4()}", headers=headers)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "CHAT_SESSION_NOT_FOUND"


def test_chat_rejects_empty_message(client) -> None:
    headers = _auth_headers(client, email="empty@example.com")
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id, chunks=[(1, "content", _vector())])
    session_id = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=headers,
    ).json()["id"]

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": "   "},
        headers=headers,
    )
    assert response.status_code == 422


def test_chat_ai_failure_returns_503(client, monkeypatch) -> None:
    headers = _auth_headers(client, email="ai-fail@example.com")
    user_id = _user_id(client, headers)
    document_id = _create_document(user_id, chunks=[(1, "content", _vector())])
    session_id = client.post(
        "/api/v1/chat/sessions",
        json={"document_id": str(document_id)},
        headers=headers,
    ).json()["id"]

    monkeypatch.setattr(embedding_service, "embed_query", lambda _: _vector())

    def fail(*args, **kwargs):
        raise rag_service.gemini_service.AITransientError("quota")

    monkeypatch.setattr(rag_service.gemini_service, "request_structured", fail)

    response = client.post(
        f"/api/v1/chat/sessions/{session_id}/messages",
        json={"content": "ถามอะไรสักอย่าง"},
        headers=headers,
    )
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "CHAT_AI_UNAVAILABLE"
