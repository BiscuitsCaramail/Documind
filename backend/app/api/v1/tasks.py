import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models import Task, User
from app.schemas.task import (
    BulkConfirmRequest,
    BulkConfirmResponse,
    TaskCreate,
    TaskListResponse,
    TaskResponse,
    TaskUpdate,
)
from app.services import task_service

router = APIRouter(prefix="/tasks", tags=["tasks"])

TaskStatusFilter = Literal["draft", "pending", "in_progress", "done", "cancelled"]


@router.get("", response_model=TaskListResponse)
def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: TaskStatusFilter | None = Query(default=None, alias="status"),
    document_id: uuid.UUID | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TaskListResponse:
    items, total = task_service.list_tasks(
        db,
        user.id,
        page=page,
        page_size=page_size,
        status=status_filter,
        document_id=document_id,
    )
    return TaskListResponse(
        items=[TaskResponse.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.post("", status_code=status.HTTP_201_CREATED, response_model=TaskResponse)
def create_task(
    payload: TaskCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    return task_service.create_task(db, user, payload)


@router.post("/confirm-bulk", response_model=BulkConfirmResponse)
def confirm_bulk(
    payload: BulkConfirmRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BulkConfirmResponse:
    confirmed, skipped = task_service.confirm_bulk(db, user.id, payload.task_ids)
    return BulkConfirmResponse(confirmed=confirmed, skipped=skipped)


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    return task_service.get_task_or_404(db, user.id, task_id)


@router.post("/{task_id}/confirm", response_model=TaskResponse)
def confirm_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    return task_service.confirm_task(db, user.id, task_id)


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Task:
    return task_service.update_task(db, user.id, task_id, payload)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    task_service.delete_task(db, user.id, task_id)
