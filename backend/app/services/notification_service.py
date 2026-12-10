from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import Date, cast, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.models import Notification, Task
from app.schemas.notification import NotificationResponse

BANGKOK = ZoneInfo("Asia/Bangkok")

# Reminder rounds: days before the due date -> notification type.
REMINDER_TYPES: dict[int, str] = {
    0: "due_today",
    1: "due_1d",
    3: "due_3d",
}

REMINDER_TITLES: dict[str, str] = {
    "due_3d": "งานใกล้ครบกำหนด (อีก 3 วัน)",
    "due_1d": "งานครบกำหนดพรุ่งนี้",
    "due_today": "งานครบกำหนดวันนี้",
}

ACTIVE_TASK_STATUSES = ("pending", "in_progress")


def generate_due_notifications(db: Session, *, now: datetime | None = None) -> dict[str, int | str]:
    """Create in-app reminders for tasks due in 3, 1 or 0 days (Bangkok time).

    Idempotent: the unique constraint ``(task_id, type, notify_date)`` makes a
    second run on the same day a no-op.
    """
    now_utc = (now or datetime.now(UTC)).astimezone(UTC)
    today = now_utc.astimezone(BANGKOK).date()
    targets = {today + timedelta(days=days): type_ for days, type_ in REMINDER_TYPES.items()}

    due_bangkok_date = cast(func.timezone("Asia/Bangkok", Task.due_date), Date)
    tasks = db.scalars(
        select(Task).where(
            Task.status.in_(ACTIVE_TASK_STATUSES),
            Task.due_date.is_not(None),
            due_bangkok_date.in_(list(targets)),
        )
    ).all()

    rows: list[dict] = []
    for task in tasks:
        assert task.due_date is not None
        due_date = task.due_date.astimezone(BANGKOK).date()
        type_ = targets.get(due_date)
        if type_ is None:
            continue
        rows.append(
            {
                "user_id": task.user_id,
                "task_id": task.id,
                "type": type_,
                "notify_date": today,
                "title": REMINDER_TITLES[type_],
                "body": f"“{task.title}” มีกำหนดส่งวันที่ {due_date:%d/%m/%Y}",
            }
        )

    if not rows:
        return {"created": 0, "skipped": 0, "date": today.isoformat()}

    statement = (
        pg_insert(Notification)
        .values(rows)
        .on_conflict_do_nothing(constraint="uq_notifications_task_type_date")
        .returning(Notification.id)
    )
    inserted = db.execute(statement).scalars().all()
    db.commit()

    created = len(inserted)
    return {
        "created": created,
        "skipped": len(rows) - created,
        "date": today.isoformat(),
    }


def list_notifications(
    db: Session,
    user_id: uuid.UUID,
    *,
    page: int,
    page_size: int,
    unread_only: bool = False,
) -> tuple[list[Notification], int, int]:
    conditions = [Notification.user_id == user_id]
    if unread_only:
        conditions.append(Notification.read_at.is_(None))

    total = db.scalar(select(func.count()).select_from(Notification).where(*conditions)) or 0
    items = db.scalars(
        select(Notification)
        .options(joinedload(Notification.task))
        .where(*conditions)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total, unread_count(db, user_id)


def unread_count(db: Session, user_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        )
        or 0
    )


def mark_read(db: Session, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
    notification = db.scalar(
        select(Notification)
        .options(joinedload(Notification.task))
        .where(Notification.id == notification_id, Notification.user_id == user_id)
    )
    if notification is None:
        # 404 keeps other users' notification IDs private.
        raise AppError("NOTIFICATION_NOT_FOUND", "Notification not found", 404)

    if notification.read_at is None:
        notification.read_at = datetime.now(UTC)
        db.commit()
        db.refresh(notification)
    return notification


def mark_all_read(db: Session, user_id: uuid.UUID) -> int:
    result = db.execute(
        update(Notification)
        .where(Notification.user_id == user_id, Notification.read_at.is_(None))
        .values(read_at=datetime.now(UTC))
    )
    db.commit()
    return result.rowcount or 0


def serialize_notification(notification: Notification) -> NotificationResponse:
    task = notification.task
    return NotificationResponse(
        id=notification.id,
        task_id=notification.task_id,
        task_title=task.title,
        document_id=task.document_id,
        type=notification.type,
        notify_date=notification.notify_date,
        title=notification.title,
        body=notification.body,
        due_date=task.due_date,
        read_at=notification.read_at,
        created_at=notification.created_at,
    )
