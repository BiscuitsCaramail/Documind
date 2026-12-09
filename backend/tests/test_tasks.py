import json
import uuid
from datetime import UTC, date, datetime

import pymupdf
import pytest
from app.database import SessionLocal
from app.models import Task
from app.schemas.summary import SummaryPayload
from app.schemas.task import (
    ExtractedTask,
    TaskExtractionPayload,
    bangkok_end_of_day,
    normalize_due_date,
)
from app.services import gemini_service, task_extraction
from app.workers.tasks import process_document_task
from pydantic import ValidationError
from sqlalchemy import select

from tests.conftest import register_user

PASSWORD = "Password123!"


def _text_pdf(pages: int = 2) -> bytes:
    pdf = pymupdf.open()
    for index in range(pages):
        page = pdf.new_page()
        page.insert_text(
            (72, 72),
            f"Page {index + 1}. Send the weekly progress report to the product manager "
            "and schedule the next planning meeting.",
        )
    data = pdf.tobytes()
    pdf.close()
    return data


def _auth_headers(client, *, email: str = "user@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _upload(client, headers: dict[str, str], pages: int = 2) -> str:
    response = client.post(
        "/api/v1/documents",
        files={"file": ("meeting.pdf", _text_pdf(pages), "application/pdf")},
        headers=headers,
    )
    assert response.status_code == 202
    return response.json()["document_id"]


def _fake_extraction() -> TaskExtractionPayload:
    return TaskExtractionPayload(
        tasks=[
            ExtractedTask(
                title="ส่งรายงานความคืบหน้า",
                description="จัดทำและส่งรายงานให้ทีมภายในวันที่กำหนด",
                priority="high",
                due_date=date(2027, 3, 15),
                source_page=1,
            ),
            ExtractedTask(
                title="นัดประชุมทีม",
                description='หาวันประชุมที่ทุกคนว่าง (ระบุในเอกสาร: "ภายในสัปดาห์หน้า")',
                priority="medium",
                due_date=None,
                source_page=2,
            ),
        ]
    )


def _process_document(monkeypatch, document_id: str, extraction=None) -> None:
    summary = SummaryPayload(summary="สรุปเอกสารทดสอบ", key_points=["หนึ่ง", "สอง", "สาม"])
    monkeypatch.setattr(gemini_service, "generate_summary", lambda _: summary)
    monkeypatch.setattr(
        task_extraction,
        "extract_tasks",
        lambda _: extraction if extraction is not None else _fake_extraction(),
    )
    process_document_task.run(document_id)


def _document_tasks(client, headers: dict[str, str], document_id: str) -> list[dict]:
    response = client.get(f"/api/v1/documents/{document_id}/tasks", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_due_date_normalization_handles_dates_buddhist_years_and_timezones() -> None:
    assert bangkok_end_of_day(date(2026, 12, 15)) == datetime(2026, 12, 15, 16, 59, 59, tzinfo=UTC)

    # date-only input means 23:59:59 Asia/Bangkok
    assert normalize_due_date(date(2026, 12, 15)) == datetime(2026, 12, 15, 16, 59, 59, tzinfo=UTC)
    # naive midnight is treated as a date-only value
    assert normalize_due_date(datetime(2026, 12, 15)) == datetime(
        2026, 12, 15, 16, 59, 59, tzinfo=UTC
    )
    # explicit time is converted from Bangkok to UTC
    assert normalize_due_date(datetime(2026, 12, 15, 9, 30)) == datetime(
        2026, 12, 15, 2, 30, tzinfo=UTC
    )
    # Buddhist Era years become Gregorian ones
    assert normalize_due_date(date(2569, 3, 15)) == datetime(2026, 3, 15, 16, 59, 59, tzinfo=UTC)
    assert normalize_due_date(None) is None


def test_extracted_task_rejects_invalid_priority_and_normalizes_year() -> None:
    task = ExtractedTask(title="ส่งรายงาน", priority="high", due_date=date(2569, 3, 15))
    assert task.due_date == date(2026, 3, 15)

    tolerant = ExtractedTask(
        title="งานไม่มีกำหนด",
        description=None,
        due_date="",
        source_page=0,
    )
    assert tolerant.description == ""
    assert tolerant.due_date is None
    assert tolerant.source_page is None

    with pytest.raises(ValidationError):
        ExtractedTask(title="ส่งรายงาน", priority="urgent")

    with pytest.raises(ValidationError):
        ExtractedTask(title="   ")


def test_task_extraction_validates_structured_output(monkeypatch) -> None:
    raw = json.dumps(
        {
            "tasks": [
                {
                    "title": "ส่งรายงาน",
                    "description": "จัดทำรายงาน",
                    "priority": "high",
                    "due_date": "2569-03-15",
                    "source_page": 2,
                }
            ]
        }
    )
    monkeypatch.setattr(gemini_service, "request_structured", lambda *_: raw)

    payload = task_extraction.extract_tasks("document text")

    assert len(payload.tasks) == 1
    assert payload.tasks[0].due_date == date(2026, 3, 15)
    assert payload.tasks[0].source_page == 2

    bad = json.dumps({"tasks": [{"title": "x", "priority": "urgent"}]})
    monkeypatch.setattr(gemini_service, "request_structured", lambda *_: bad)
    with pytest.raises(gemini_service.AITransientError):
        task_extraction.extract_tasks("document text")


def test_worker_stores_draft_tasks_and_document_tasks_endpoint(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)

    _process_document(monkeypatch, document_id)

    detail = client.get(f"/api/v1/documents/{document_id}", headers=headers)
    assert detail.json()["status"] == "completed"

    tasks = _document_tasks(client, headers, document_id)
    assert [task["status"] for task in tasks] == ["draft", "draft"]
    by_title = {task["title"]: task for task in tasks}
    assert set(by_title) == {"ส่งรายงานความคืบหน้า", "นัดประชุมทีม"}

    report = by_title["ส่งรายงานความคืบหน้า"]
    assert report["priority"] == "high"
    assert report["source_page"] == 1
    assert report["due_date"].startswith("2027-03-15T16:59:59")

    meeting = by_title["นัดประชุมทีม"]
    assert meeting["due_date"] is None
    assert "ระบุในเอกสาร" in meeting["description"]

    filtered = client.get(f"/api/v1/tasks?document_id={document_id}&status=draft", headers=headers)
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 2


def test_confirm_single_and_bulk_draft_tasks(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)
    _process_document(monkeypatch, document_id)
    tasks = _document_tasks(client, headers, document_id)

    confirmed = client.post(f"/api/v1/tasks/{tasks[0]['id']}/confirm", headers=headers)
    assert confirmed.status_code == 200
    assert confirmed.json()["status"] == "pending"
    assert confirmed.json()["confirmed_at"] is not None

    # A second confirm is an invalid transition.
    again = client.post(f"/api/v1/tasks/{tasks[0]['id']}/confirm", headers=headers)
    assert again.status_code == 422
    assert again.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"

    bulk = client.post(
        "/api/v1/tasks/confirm-bulk",
        json={"task_ids": [tasks[1]["id"], tasks[1]["id"]]},
        headers=headers,
    )
    assert bulk.status_code == 200
    assert bulk.json() == {"confirmed": 1, "skipped": 0}

    repeat = client.post(
        "/api/v1/tasks/confirm-bulk",
        json={"task_ids": [tasks[1]["id"]]},
        headers=headers,
    )
    assert repeat.json() == {"confirmed": 0, "skipped": 1}


def test_task_transition_rules_and_manual_creation(client) -> None:
    headers = _auth_headers(client)

    created = client.post(
        "/api/v1/tasks",
        json={
            "title": "จัดทำรายงาน",
            "description": "สรุปผลการประชุม",
            "priority": "medium",
            "due_date": "2026-12-15",
        },
        headers=headers,
    )
    assert created.status_code == 201
    task = created.json()
    assert task["status"] == "pending"
    assert task["document_id"] is None
    assert task["due_date"].startswith("2026-12-15T16:59:59")

    # Clients cannot create drafts; that status is reserved for AI output.
    draft = client.post(
        "/api/v1/tasks",
        json={"title": "แอบสร้าง draft", "status": "draft"},
        headers=headers,
    )
    assert draft.status_code == 422
    assert draft.json()["error"]["code"] == "VALIDATION_ERROR"

    done = client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "done"}, headers=headers)
    assert done.status_code == 200
    assert done.json()["status"] == "done"
    assert done.json()["completed_at"] is not None

    reopen = client.patch(
        f"/api/v1/tasks/{task['id']}", json={"status": "in_progress"}, headers=headers
    )
    assert reopen.status_code == 200
    assert reopen.json()["completed_at"] is None

    skipped = client.patch(
        f"/api/v1/tasks/{task['id']}", json={"status": "cancelled"}, headers=headers
    )
    assert skipped.status_code == 200

    restore = client.patch(
        f"/api/v1/tasks/{task['id']}", json={"status": "pending"}, headers=headers
    )
    assert restore.status_code == 200

    invalid = client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "draft"}, headers=headers)
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_draft_cannot_be_completed_without_confirmation(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)
    _process_document(monkeypatch, document_id)
    task = _document_tasks(client, headers, document_id)[0]

    response = client.patch(f"/api/v1/tasks/{task['id']}", json={"status": "done"}, headers=headers)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_STATUS_TRANSITION"


def test_reprocess_replaces_drafts_without_losing_confirmed_tasks(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)
    _process_document(monkeypatch, document_id)

    tasks = _document_tasks(client, headers, document_id)
    client.post(f"/api/v1/tasks/{tasks[0]['id']}/confirm", headers=headers)

    reprocess = client.post(f"/api/v1/documents/{document_id}/reprocess", headers=headers)
    assert reprocess.status_code == 202
    _process_document(monkeypatch, document_id)

    after = _document_tasks(client, headers, document_id)
    assert len(after) == 3
    statuses = sorted(task["status"] for task in after)
    assert statuses == ["draft", "draft", "pending"]
    assert len({task["id"] for task in after}) == 3


def test_deleting_document_drops_drafts_and_keeps_confirmed_tasks(client, monkeypatch) -> None:
    headers = _auth_headers(client)
    document_id = _upload(client, headers)
    _process_document(monkeypatch, document_id)

    tasks = _document_tasks(client, headers, document_id)
    kept_id = tasks[0]["id"]
    client.post(f"/api/v1/tasks/{kept_id}/confirm", headers=headers)

    me = client.get("/api/v1/me", headers=headers)
    assert me.status_code == 200
    user_id = uuid.UUID(me.json()["id"])

    deleted = client.delete(f"/api/v1/documents/{document_id}", headers=headers)
    assert deleted.status_code == 204

    with SessionLocal() as db:
        rows = db.scalars(select(Task).where(Task.user_id == user_id)).all()
        assert len(rows) == 1
        assert str(rows[0].id) == kept_id
        assert rows[0].document_id is None
        assert rows[0].status == "pending"


def test_tasks_are_isolated_between_users(client, monkeypatch) -> None:
    owner = _auth_headers(client, email="owner@example.com")
    other = _auth_headers(client, email="other@example.com")
    document_id = _upload(client, owner)
    _process_document(monkeypatch, document_id)
    task = _document_tasks(client, owner, document_id)[0]
    task_id = task["id"]
    expected_title = task["title"]

    assert client.get(f"/api/v1/documents/{document_id}/tasks", headers=other).status_code == 404
    assert client.get(f"/api/v1/tasks/{task_id}", headers=other).status_code == 404

    update = client.patch(f"/api/v1/tasks/{task_id}", json={"title": "x"}, headers=other)
    assert update.status_code == 404
    assert update.json()["error"]["code"] == "TASK_NOT_FOUND"

    delete = client.delete(f"/api/v1/tasks/{task_id}", headers=other)
    assert delete.status_code == 404

    # The owner still sees the untouched task.
    assert client.get(f"/api/v1/tasks/{task_id}", headers=owner).json()["title"] == expected_title


def test_task_list_pagination_and_delete(client) -> None:
    headers = _auth_headers(client)
    for index in range(3):
        assert (
            client.post(
                "/api/v1/tasks",
                json={"title": f"งานที่ {index + 1}"},
                headers=headers,
            ).status_code
            == 201
        )

    page = client.get("/api/v1/tasks?page=1&page_size=2", headers=headers)
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 2

    task_id = page.json()["items"][0]["id"]
    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers).status_code == 204
    assert client.get(f"/api/v1/tasks/{task_id}", headers=headers).status_code == 404
