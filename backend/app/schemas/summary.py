import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SummaryPayload(BaseModel):
    """Validated structured output returned by the AI provider."""

    summary: str = Field(min_length=1, max_length=20_000)
    key_points: list[str] = Field(min_length=1, max_length=20)

    @field_validator("summary")
    @classmethod
    def strip_summary(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("summary must not be blank")
        return value

    @field_validator("key_points")
    @classmethod
    def strip_key_points(cls, values: list[str]) -> list[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if not cleaned:
            raise ValueError("key_points must not be empty")
        return cleaned


class SummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: uuid.UUID
    summary: str
    key_points: list[str]
    model_name: str
    created_at: datetime
    updated_at: datetime
