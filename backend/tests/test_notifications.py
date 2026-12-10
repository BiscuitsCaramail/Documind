import uuid
from datetime import UTC, date, datetime, timedelta

from app.database import SessionLocal
from app.models import Notification, Task
from app.schemas.task import bangkok_end_of_day
from app.services import notification_service
from sqlalchemy import func, select

from tests.conftest import register_user

PASSWORD = "Password123!"
NOW = datetime(2026, 12, 10, 2, 0, tzinfo=UTC)  # 09:00 Asia/Bangkok
TODAY = date(2026, 12, 10)


def _auth_headers(client, *, email: str = "notify@example.com") -> dict[str, str]:
    assert register_user(client, email=email).status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD})
    assert login.status_code == 200
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _user_id(client, headers: dict[str, str]) -> uuid.UUID:
    return uuid.UUID(client.get("/api/v1/me", headers=headers).json()["id"])


def _create_task(
    user_id: uuid.UUID,
    *,
    title: str = "Send report",
    due_date: datetime | None = None,
    status: str = "pending",
) -> uuid.UUID:
    with SessionLocal() as db:
        task = Task(
            user_id=user_id,
            title=title,
            description="",
            priority="medium",
            due_date=due_date,
            status=status,
        )
        db.add(task)
        db.commit()
        return task.id


def _generate(now: datetime = NOW) -> dict:
    with SessionLocal() as db:
        return notification_service.generate_due_notifications(db, now=now)


def _notifications() -> list[Notification]:
    with SessionLocal() as db:
        return list(db.scalars(select(Notification).order_by(Notification.type.asc())).all())


def test_generate_creates_one_reminder_per_round() -> None:
    headers_user = uuid.uuid4()
    # Dedicated SQL user so the FK is valid without going through the API.
    with SessionLocal() as db:
        from app.models import User

        user = User(
            name="Notification User",
            email=f"notify-{headers_user}@example.com",
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        user_id = user.id

    _create_task(user_id, title="Due today", due_date=bangkok_end_of_day(TODAY))
    _create_task(
        user_id, title="Due tomorrow", due_date=bangkok_end_of_day(TODAY + timedelta(days=1))
    )
    _create_task(
        user_id, title="Due in 3 days", due_date=bangkok_end_of_day(TODAY + timedelta(days=3))
    )
    # Excluded: wrong window, finished, draft, no due date.
    _create_task(
        user_id, title="Due in 2 days", due_date=bangkok_end_of_day(TODAY + timedelta(days=2))
    )
    _create_task(user_id, title="Done", due_date=bangkok_end_of_day(TODAY), status="done")
    _create_task(user_id, title="Draft", due_date=bangkok_end_of_day(TODAY), status="draft")
    _create_task(user_id, title="No due date")

    stats = _generate()
    assert stats["created"] == 3

    notifications = _notifications()
    assert {item.type for item in notifications} == {"due_today", "due_1d", "due_3d"}
    assert all(item.notify_date == TODAY for item in notifications)
    assert all(item.user_id == user_id for item in notifications)


def test_generate_is_idempotent_on_a_second_run() -> None:
    with SessionLocal() as db:
        from app.models import User

        user = User(
            name="Notify",
            email=f"notify-{uuid.uuid4()}@example.com",
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        user_id = user.id

    _create_task(user_id, due_date=bangkok_end_of_day(TODAY))

    first = _generate()
    second = _generate()

    assert first["created"] == 1
    assert second["created"] == 0
    assert second["skipped"] == 1

    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(Notification))
    assert count == 1


def test_generate_uses_bangkok_calendar_date() -> None:
    with SessionLocal() as db:
        from app.models import User

        user = User(
            name="Notify",
            email=f"notify-{uuid.uuid4()}@example.com",
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        user_id = user.id

    # 00:30 Bangkok on Dec 13 is still Dec 12 in UTC; it must count as due in 3 days.
    late_night = datetime(2026, 12, 13, 0, 30, tzinfo=notification_service.BANGKOK)
    _create_task(user_id, title="Late night", due_date=late_night)

    stats = _generate()
    assert stats["created"] == 1

    notifications = _notifications()
    assert len(notifications) == 1
    assert notifications[0].type == "due_3d"


def test_list_marks_read_and_unread_count(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    _create_task(user_id, due_date=bangkok_end_of_day(TODAY))
    _generate()

    response = client.get("/api/v1/notifications", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["unread_count"] == 1
    assert body["items"][0]["task_title"] == "Send report"
    assert body["items"][0]["read_at"] is None
    assert body["items"][0]["due_date"] is not None

    notification_id = body["items"][0]["id"]
    read = client.post(f"/api/v1/notifications/{notification_id}/read", headers=headers)
    assert read.status_code == 200
    assert read.json()["read_at"] is not None

    # Marking read twice is safe and keeps the original timestamp.
    again = client.post(f"/api/v1/notifications/{notification_id}/read", headers=headers)
    assert again.status_code == 200
    assert again.json()["read_at"] == read.json()["read_at"]

    assert client.get("/api/v1/notifications/unread-count", headers=headers).json() == {
        "unread_count": 0
    }
    assert (
        client.get("/api/v1/notifications?unread_only=true", headers=headers).json()["total"] == 0
    )


def test_mark_all_read_returns_updated_rows(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    _create_task(user_id, title="A", due_date=bangkok_end_of_day(TODAY))
    _create_task(user_id, title="B", due_date=bangkok_end_of_day(TODAY + timedelta(days=1)))
    _generate()

    response = client.post("/api/v1/notifications/read-all", headers=headers)
    assert response.status_code == 200
    assert response.json() == {"updated": 2}
    assert (
        client.get("/api/v1/notifications/unread-count", headers=headers).json()["unread_count"]
        == 0
    )
    # Nothing left to update on a second call.
    assert client.post("/api/v1/notifications/read-all", headers=headers).json() == {"updated": 0}


def test_notifications_are_isolated_between_users(client) -> None:
    owner = _auth_headers(client, email="owner@example.com")
    other = _auth_headers(client, email="other@example.com")
    owner_id = _user_id(client, owner)
    _create_task(owner_id, due_date=bangkok_end_of_day(TODAY))
    _generate()

    notification_id = client.get("/api/v1/notifications", headers=owner).json()["items"][0]["id"]

    assert client.get("/api/v1/notifications", headers=other).json()["total"] == 0
    assert (
        client.get("/api/v1/notifications/unread-count", headers=other).json()["unread_count"] == 0
    )
    assert (
        client.post(f"/api/v1/notifications/{notification_id}/read", headers=other).status_code
        == 404
    )


def test_deleting_task_cascades_notifications(client) -> None:
    headers = _auth_headers(client)
    user_id = _user_id(client, headers)
    task_id = _create_task(user_id, due_date=bangkok_end_of_day(TODAY))
    _generate()

    assert client.delete(f"/api/v1/tasks/{task_id}", headers=headers).status_code == 204
    assert client.get("/api/v1/notifications", headers=headers).json()["total"] == 0


def test_celery_task_wrapper_generates_for_today() -> None:
    from app.models import User
    from app.workers.notifications import generate_due_notifications_task

    with SessionLocal() as db:
        user = User(
            name="Beat User",
            email=f"beat-{uuid.uuid4()}@example.com",
            password_hash="not-used",
        )
        db.add(user)
        db.commit()
        user_id = user.id

    today_bangkok = datetime.now(notification_service.BANGKOK).date()
    _create_task(user_id, title="Beat task", due_date=bangkok_end_of_day(today_bangkok))

    stats = generate_due_notifications_task.run()
    assert stats["created"] == 1

    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(Notification))
    assert count == 1


def test_beat_schedule_registers_the_daily_job() -> None:
    from app.core.config import settings
    from app.workers.celery_app import celery_app

    entry = celery_app.conf.beat_schedule["due-task-notifications"]
    assert entry["task"] == "notifications.generate"
    expected_hour = (settings.NOTIFICATION_DAILY_HOUR_BANGKOK - 7) % 24
    assert entry["schedule"].hour == {expected_hour}
