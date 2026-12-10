from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ChatRole = Literal["user", "assistant"]


class Citation(BaseModel):
    chunk_id: uuid.UUID
    source_number: int
    page_number: int
    snippet: str
    similarity: float


class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: ChatRole
    content: str
    citations: list[Citation]
    model_name: str | None
    created_at: datetime


class ChatSessionSummary(BaseModel):
    id: uuid.UUID
    document_id: uuid.UUID
    title: str
    message_count: int
    created_at: datetime
    updated_at: datetime


class ChatSessionDetail(ChatSessionSummary):
    messages: list[ChatMessageResponse]


class ChatSessionCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    document_id: uuid.UUID
    title: str | None = Field(default=None, max_length=120)


class ChatAskRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    content: str = Field(min_length=1, max_length=2000)


class ChatAskResponse(BaseModel):
    session: ChatSessionSummary
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse


class ChatAnswerPayload(BaseModel):
    """Structured answer returned by Gemini for a RAG question."""

    model_config = ConfigDict(str_strip_whitespace=True)

    answer: str = Field(min_length=1, max_length=8000)
    used_sources: list[int] = Field(default_factory=list, max_length=20)
    insufficient: bool = False
