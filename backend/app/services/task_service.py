from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Task, User
from app.schemas.task import (
    TaskCreate,
    TaskExtractionPayload,
    TaskUpdate,
    bangkok_end_of_day,
    normalize_due_date,
)
from app.services import document_service

# draft -> pending is reserved for the confirm endpoint, so it is not allowed here.
ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "draft": {"cancelled"},
    "pending": {"in_progress", "done", "cancelled"},
    "in_progress": {"done", "pending", "cancelled"},
    "done": {"in_progress"},
    "cancelled": {"pending"},
}


def list_tasks(
    db: Session,
    user_id: uuid.UUID,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
    document_id: uuid.UUID | None = None,
) -> tuple[list[Task], int]:
    conditions = [Task.user_id == user_id]
    if status is not None:
        conditions.append(Task.status == status)
    if document_id is not None:
        conditions.append(Task.document_id == document_id)

    total = db.scalar(select(func.count()).select_from(Task).where(*conditions)) or 0
    items = db.scalars(
        select(Task)
        .where(*conditions)
        .order_by(Task.due_date.asc().nulls_last(), Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def get_task_or_404(db: Session, user_id: uuid.UUID, task_id: uuid.UUID) -> Task:
    task = db.scalar(select(Task).where(Task.id == task_id, Task.user_id == user_id))
    if task is None:
        # 404 rather than 403 so other users' task IDs are not confirmed.
        raise AppError("TASK_NOT_FOUND", "Task not found", 404)
    return task


def list_document_tasks(db: Session, user_id: uuid.UUID, document_id: uuid.UUID) -> list[Task]:
    document_service.get_document_or_404(db, user_id, document_id)
    tasks = db.scalars(
        select(Task)
        .where(Task.user_id == user_id, Task.document_id == document_id)
        .order_by(Task.created_at.asc(), Task.id.asc())
    ).all()
    return list(tasks)


def create_task(db: Session, user: User, payload: TaskCreate) -> Task:
    task = Task(
        user_id=user.id,
        document_id=None,
        title=payload.title,
        description=payload.description,
        priority=payload.priority,
        due_date=normalize_due_date(payload.due_date),
        status="pending",
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def confirm_task(db: Session, user_id: uuid.UUID, task_id: uuid.UUID) -> Task:
    task = get_task_or_404(db, user_id, task_id)
    if task.status != "draft":
        raise AppError(
            "INVALID_STATUS_TRANSITION",
            f"Cannot confirm a task with status '{task.status}'",
            422,
        )

    task.status = "pending"
    task.confirmed_at = datetime.now(UTC)
    db.commit()
    db.refresh(task)
    return task


def confirm_bulk(db: Session, user_id: uuid.UUID, task_ids: list[uuid.UUID]) -> tuple[int, int]:
    unique_ids = list(dict.fromkeys(task_ids))
    result = db.execute(
        update(Task)
        .where(
            Task.id.in_(unique_ids),
            Task.user_id == user_id,
            Task.status == "draft",
        )
        .values(status="pending", confirmed_at=datetime.now(UTC), updated_at=func.now())
    )
    db.commit()
    confirmed = result.rowcount or 0
    return confirmed, len(unique_ids) - confirmed


def update_task(db: Session, user_id: uuid.UUID, task_id: uuid.UUID, payload: TaskUpdate) -> Task:
    task = get_task_or_404(db, user_id, task_id)
    fields = payload.model_fields_set

    if "title" in fields and payload.title is not None:
        task.title = payload.title
    if "description" in fields and payload.description is not None:
        task.description = payload.description
    if "priority" in fields and payload.priority is not None:
        task.priority = payload.priority
    if "due_date" in fields:
        task.due_date = normalize_due_date(payload.due_date)

    if "status" in fields and payload.status is not None and payload.status != task.status:
        _apply_status_change(task, payload.status)

    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, user_id: uuid.UUID, task_id: uuid.UUID) -> None:
    task = get_task_or_404(db, user_id, task_id)
    db.delete(task)
    db.commit()


def _apply_status_change(task: Task, target: str) -> None:
    allowed = ALLOWED_TRANSITIONS.get(task.status, set())
    if target not in allowed:
        raise AppError(
            "INVALID_STATUS_TRANSITION",
            f"Cannot change status from '{task.status}' to '{target}'",
            422,
        )

    task.status = target
    if target == "done":
        task.completed_at = datetime.now(UTC)
    elif task.completed_at is not None:
        task.completed_at = None


def replace_draft_tasks(
    db: Session,
    document_id: uuid.UUID,
    user_id: uuid.UUID,
    extraction: TaskExtractionPayload,
) -> int:
    """Replace AI draft tasks for a document in one transaction."""
    delete_draft_tasks(db, document_id)
    for item in extraction.tasks:
        db.add(
            Task(
                user_id=user_id,
                document_id=document_id,
                title=item.title,
                description=item.description,
                priority=item.priority,
                due_date=bangkok_end_of_day(item.due_date) if item.due_date else None,
                status="draft",
                source_page=item.source_page,
            )
        )
    db.commit()
    return len(extraction.tasks)


def delete_draft_tasks(db: Session, document_id: uuid.UUID) -> int:
    result = db.execute(delete(Task).where(Task.document_id == document_id, Task.status == "draft"))
    return result.rowcount or 0
