from __future__ import annotations

import uuid
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

NotificationType = Literal["due_3d", "due_1d", "due_today"]


class NotificationResponse(BaseModel):
    id: uuid.UUID
    task_id: uuid.UUID
    task_title: str
    document_id: uuid.UUID | None
    type: NotificationType
    notify_date: date
    title: str
    body: str
    due_date: datetime | None
    read_at: datetime | None
    created_at: datetime


class NotificationListResponse(BaseModel):
    items: list[NotificationResponse]
    page: int
    page_size: int
    total: int
    unread_count: int


class UnreadCountResponse(BaseModel):
    unread_count: int


class MarkAllReadResponse(BaseModel):
    updated: int
