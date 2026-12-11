import uuid
from datetime import UTC, datetime, timedelta

import boto3
import pymupdf
import pytest
from app.core.config import settings
from app.database import SessionLocal
from app.models import Document
from botocore.config import Config

from tests.conftest import register_user

PASSWORD = "Password123!"


def _s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.S3_ENDPOINT_URL,
        region_name=settings.S3_REGION,
        aws_access_key_id=settings.S3_ACCESS_KEY,
        aws_secret_access_key=settings.S3_SECRET_KEY,
        config=Config(s3={"addressing_style": "path"}),
    )


def _object_keys() -> list[str]:
    response = _s3_client().list_objects_v2(Bucket=settings.S3_BUCKET, Prefix="documents/")
    return [item["Key"] for item in response.get("Contents", [])]


def _pdf_bytes(pages: int = 1) -> bytes:
    pdf = pymupdf.open()
    for index in range(pages):
        page = pdf.new_page()
        page.insert_text((72, 72), f"Page {index + 1} content")
    data = pdf.tobytes()
    pdf.close()
    return data


def _auth_headers(client, *, email: str = "user@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _upload(
    client,
    headers: dict[str, str],
    *,
    data: bytes | None = None,
    filename: str = "sample.pdf",
    content_type: str = "application/pdf",
):
    return client.post(
        "/api/v1/documents",
        files={"file": (filename, data if data is not None else _pdf_bytes(), content_type)},
        headers=headers,
    )


def test_upload_list_detail_status_and_file(client) -> None:
    headers = _auth_headers(client)

    upload = _upload(client, headers, data=_pdf_bytes(pages=2), filename="meeting.pdf")
    assert upload.status_code == 202
    body = upload.json()
    document_id = uuid.UUID(body["document_id"])
    assert body["filename"] == "meeting.pdf"
    assert body["status"] == "queued"
    assert body["page_count"] == 2

    listing = client.get("/api/v1/documents", headers=headers)
    assert listing.status_code == 200
    listing_body = listing.json()
    assert listing_body["total"] == 1
    assert listing_body["page"] == 1
    assert listing_body["page_size"] == 20
    assert listing_body["items"][0]["id"] == str(document_id)

    detail = client.get(f"/api/v1/documents/{document_id}", headers=headers)
    assert detail.status_code == 200
    detail_body = detail.json()
    assert detail_body["file_size"] > 0
    assert detail_body["mime_type"] == "application/pdf"
    # Internal fields must not leak to clients.
    assert "storage_key" not in detail_body
    assert "user_id" not in detail_body

    status_response = client.get(f"/api/v1/documents/{document_id}/status", headers=headers)
    assert status_response.status_code == 200
    assert status_response.json()["status"] == "queued"
    assert status_response.json()["attempt_count"] == 0

    file_response = client.get(f"/api/v1/documents/{document_id}/file", headers=headers)
    assert file_response.status_code == 200
    assert file_response.headers["content-type"].startswith("application/pdf")
    assert file_response.headers["cache-control"] == "private, no-store"
    assert "meeting.pdf" in file_response.headers["content-disposition"]
    assert file_response.content.startswith(b"%PDF-")


def test_upload_rejects_non_pdf_and_unsupported_types(client) -> None:
    headers = _auth_headers(client)

    not_a_pdf = _upload(client, headers, data=b"this is plain text")
    broken_pdf = _upload(client, headers, data=b"%PDF-1.7\nthis is not really a pdf")
    wrong_type = _upload(
        client,
        headers,
        data=_pdf_bytes(),
        filename="photo.png",
        content_type="image/png",
    )
    empty = _upload(client, headers, data=b"")

    assert not_a_pdf.status_code == 415
    assert not_a_pdf.json()["error"]["code"] == "INVALID_FILE_TYPE"
    assert broken_pdf.status_code == 422
    assert broken_pdf.json()["error"]["code"] == "INVALID_PDF"
    assert wrong_type.status_code == 415
    assert wrong_type.json()["error"]["code"] == "INVALID_FILE_TYPE"
    assert empty.status_code == 415
    assert empty.json()["error"]["code"] == "INVALID_FILE_TYPE"


def test_upload_rejects_oversized_file(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    monkeypatch.setattr(settings, "MAX_UPLOAD_SIZE_MB", 0)

    response = _upload(client, headers, data=_pdf_bytes())

    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_upload_rejects_too_many_pages(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    monkeypatch.setattr(settings, "MAX_PDF_PAGES", 2)

    response = _upload(client, headers, data=_pdf_bytes(pages=3))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "TOO_MANY_PAGES"


def test_daily_file_quota_is_enforced(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    monkeypatch.setattr(settings, "DAILY_FILE_QUOTA", 1)

    assert _upload(client, headers).status_code == 202

    blocked = _upload(client, headers)

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "DAILY_FILE_QUOTA_EXCEEDED"


def test_daily_page_quota_is_enforced(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    monkeypatch.setattr(settings, "DAILY_PAGE_QUOTA", 2)

    assert _upload(client, headers, data=_pdf_bytes(pages=2)).status_code == 202

    blocked = _upload(client, headers, data=_pdf_bytes(pages=1))

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "DAILY_PAGE_QUOTA_EXCEEDED"


def test_global_daily_quota_is_enforced(client, monkeypatch) -> None:
    first_user = _auth_headers(client, email="first@example.com")
    second_user = _auth_headers(client, email="second@example.com")
    monkeypatch.setattr(settings, "GLOBAL_DAILY_FILE_QUOTA", 1)

    assert _upload(client, first_user).status_code == 202

    blocked = _upload(client, second_user)

    assert blocked.status_code == 429
    assert blocked.json()["error"]["code"] == "GLOBAL_QUOTA_EXCEEDED"


def test_documents_are_isolated_between_users(client) -> None:
    owner = _auth_headers(client, email="owner@example.com")
    other = _auth_headers(client, email="other@example.com")
    document_id = _upload(client, owner).json()["document_id"]

    other_list = client.get("/api/v1/documents", headers=other)
    other_detail = client.get(f"/api/v1/documents/{document_id}", headers=other)
    other_file = client.get(f"/api/v1/documents/{document_id}/file", headers=other)
    other_delete = client.delete(f"/api/v1/documents/{document_id}", headers=other)

    assert other_list.json()["total"] == 0
    assert other_detail.status_code == 404
    assert other_detail.json()["error"]["code"] == "DOCUMENT_NOT_FOUND"
    assert other_file.status_code == 404
    assert other_delete.status_code == 404

    # The owner's document is untouched.
    assert client.get(f"/api/v1/documents/{document_id}", headers=owner).status_code == 200


def test_delete_removes_record_and_stored_object(client) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers).json()["document_id"]
    assert len(_object_keys()) == 1

    response = client.delete(f"/api/v1/documents/{document_id}", headers=headers)

    assert response.status_code == 204
    assert _object_keys() == []
    assert client.get(f"/api/v1/documents/{document_id}", headers=headers).status_code == 404


def test_filename_is_sanitized(client) -> None:
    headers = _auth_headers(client)

    response = _upload(client, headers, filename="../../evil path/My Document.pdf")

    assert response.status_code == 202
    assert response.json()["filename"] == "My Document.pdf"


def test_documents_require_authentication(client) -> None:
    response = client.get("/api/v1/documents")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_status_marks_stale_queued_document_as_failed(client) -> None:
    headers = _auth_headers(client)
    document_id = uuid.UUID(_upload(client, headers).json()["document_id"])

    with SessionLocal() as db:
        document = db.get(Document, document_id)
        assert document is not None
        stale = datetime.now(UTC) - timedelta(minutes=31)
        document.created_at = stale
        document.updated_at = stale
        db.commit()

    response = client.get(f"/api/v1/documents/{document_id}/status", headers=headers)

    assert response.status_code == 200
    assert response.json()["status"] == "failed"
    assert response.json()["error_code"] == "QUEUE_TIMEOUT"


def test_list_pagination_and_status_filter(client) -> None:
    headers = _auth_headers(client)
    for _ in range(3):
        assert _upload(client, headers).status_code == 202

    first_page = client.get(
        "/api/v1/documents", params={"page": 1, "page_size": 2}, headers=headers
    )
    second_page = client.get(
        "/api/v1/documents", params={"page": 2, "page_size": 2}, headers=headers
    )
    queued = client.get("/api/v1/documents", params={"status": "queued"}, headers=headers)
    failed = client.get("/api/v1/documents", params={"status": "failed"}, headers=headers)

    assert first_page.json()["total"] == 3
    assert len(first_page.json()["items"]) == 2
    assert len(second_page.json()["items"]) == 1
    assert queued.json()["total"] == 3
    assert failed.json()["total"] == 0

    invalid = client.get("/api/v1/documents", params={"status": "unknown"}, headers=headers)
    assert invalid.status_code == 422


@pytest.mark.parametrize("page_size", [0, 101])
def test_list_rejects_invalid_page_size(client, page_size: int) -> None:
    headers = _auth_headers(client)

    response = client.get(
        "/api/v1/documents",
        params={"page_size": page_size},
        headers=headers,
    )

    assert response.status_code == 422
