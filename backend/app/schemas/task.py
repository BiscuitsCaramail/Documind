from __future__ import annotations

import uuid
from datetime import UTC, date, datetime, time
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator

BANGKOK = ZoneInfo("Asia/Bangkok")
MIN_YEAR = 2000
MAX_YEAR = 2100

TaskPriority = Literal["low", "medium", "high"]
TaskStatus = Literal["draft", "pending", "in_progress", "done", "cancelled"]


def _normalize_year(year: int) -> int:
    """Convert a Buddhist Era year to Gregorian and enforce the valid range."""
    if year > 2400:
        year -= 543
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise ValueError(f"year must be between {MIN_YEAR} and {MAX_YEAR}")
    return year


def bangkok_end_of_day(value: date) -> datetime:
    """A date-only deadline means 23:59:59 Asia/Bangkok, stored as UTC."""
    return datetime.combine(value, time(23, 59, 59), tzinfo=BANGKOK).astimezone(UTC)


def normalize_due_date(value: date | datetime | None) -> datetime | None:
    """Normalize user/AI input into an aware UTC datetime.

    - date-only (including naive midnight) -> 23:59:59 Asia/Bangkok
    - aware datetime -> converted to UTC as-is
    - Buddhist Era years (e.g. 2569) -> Gregorian (2026)
    """
    if value is None:
        return None

    if isinstance(value, datetime):
        if value.tzinfo is None:
            local = value.replace(tzinfo=BANGKOK)
            if local.time() == time(0, 0):
                local = local.replace(hour=23, minute=59, second=59)
        else:
            local = value.astimezone(BANGKOK)
        local = local.replace(year=_normalize_year(local.year))
        return local.astimezone(UTC)

    normalized = value.replace(year=_normalize_year(value.year))
    return bangkok_end_of_day(normalized)


class ExtractedTask(BaseModel):
    """One action item returned by the AI provider."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=5000)
    priority: TaskPriority = "medium"
    due_date: date | None = None
    source_page: int | None = Field(default=None, ge=1)

    @field_validator("description", mode="before")
    @classmethod
    def default_description(cls, value: object) -> object:
        return "" if value is None else value

    @field_validator("due_date", mode="before")
    @classmethod
    def blank_due_date_is_null(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("source_page", mode="before")
    @classmethod
    def non_positive_page_is_null(cls, value: object) -> object:
        if isinstance(value, int) and value < 1:
            return None
        return value

    @field_validator("due_date")
    @classmethod
    def validate_due_date(cls, value: date | None) -> date | None:
        if value is None:
            return None
        return value.replace(year=_normalize_year(value.year))


class TaskExtractionPayload(BaseModel):
    tasks: list[ExtractedTask] = Field(default_factory=list, max_length=20)


class TaskCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=5000)
    priority: TaskPriority = "medium"
    due_date: datetime | None = None


class TaskUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = Field(default=None, max_length=5000)
    priority: TaskPriority | None = None
    due_date: datetime | None = None
    status: TaskStatus | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    document_id: uuid.UUID | None
    title: str
    description: str
    priority: str
    due_date: datetime | None
    status: str
    source_page: int | None
    confirmed_at: datetime | None
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class TaskListResponse(BaseModel):
    items: list[TaskResponse]
    page: int
    page_size: int
    total: int


class BulkConfirmRequest(BaseModel):
    task_ids: list[uuid.UUID] = Field(min_length=1, max_length=100)


class BulkConfirmResponse(BaseModel):
    confirmed: int
    skipped: int
