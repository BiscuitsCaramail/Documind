from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.models import ChatMessage, ChatSession, Document, DocumentChunk, User
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatMessageResponse,
    ChatSessionCreate,
    ChatSessionDetail,
    ChatSessionSummary,
)
from app.services import document_service, gemini_service, rag_service

logger = logging.getLogger(__name__)

DEFAULT_TITLE = "แชทใหม่"


def create_session(
    db: Session,
    user: User,
    payload: ChatSessionCreate,
) -> ChatSessionSummary:
    document = document_service.get_document_or_404(db, user.id, payload.document_id)
    _ensure_chat_ready(db, document)

    session = ChatSession(
        user_id=user.id,
        document_id=document.id,
        title=payload.title or DEFAULT_TITLE,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return _to_summary(session, message_count=0)


def list_sessions(
    db: Session,
    user_id: uuid.UUID,
    document_id: uuid.UUID,
) -> list[ChatSessionSummary]:
    document_service.get_document_or_404(db, user_id, document_id)
    message_count = (
        select(func.count(ChatMessage.id))
        .where(ChatMessage.session_id == ChatSession.id)
        .scalar_subquery()
    )
    rows = db.execute(
        select(ChatSession, message_count.label("message_count"))
        .where(ChatSession.user_id == user_id, ChatSession.document_id == document_id)
        .order_by(ChatSession.updated_at.desc(), ChatSession.created_at.desc())
    ).all()
    return [_to_summary(session, count) for session, count in rows]


def get_session_or_404(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> ChatSession:
    session = db.scalar(
        select(ChatSession).where(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id,
        )
    )
    if session is None:
        raise AppError("CHAT_SESSION_NOT_FOUND", "Chat session not found", 404)
    return session


def get_session_detail(
    db: Session,
    user_id: uuid.UUID,
    session_id: uuid.UUID,
) -> ChatSessionDetail:
    session = get_session_or_404(db, user_id, session_id)
    messages = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.asc())
        ).all()
    )
    return ChatSessionDetail(
        **_to_summary(session, len(messages)).model_dump(),
        messages=[ChatMessageResponse.model_validate(message) for message in messages],
    )


def delete_session(db: Session, user_id: uuid.UUID, session_id: uuid.UUID) -> None:
    session = get_session_or_404(db, user_id, session_id)
    db.delete(session)
    db.commit()


def ask(
    db: Session,
    user: User,
    session_id: uuid.UUID,
    payload: ChatAskRequest,
) -> ChatAskResponse:
    session = get_session_or_404(db, user.id, session_id)
    document = document_service.get_document_or_404(db, user.id, session.document_id)
    _ensure_chat_ready(db, document)

    history = list(
        db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(settings.RAG_HISTORY_MESSAGES)
        ).all()
    )
    history.reverse()

    try:
        result = rag_service.answer_question(
            db,
            user_id=user.id,
            document=document,
            question=payload.content,
            history=history,
        )
    except (gemini_service.AITransientError, gemini_service.AIPermanentError) as exc:
        logger.warning(
            "chat_ai_error",
            extra={
                "extra_fields": {
                    "user_id": str(user.id),
                    "session_id": str(session.id),
                    "error_type": type(exc).__name__,
                }
            },
        )
        raise AppError(
            "CHAT_AI_UNAVAILABLE",
            "The AI provider is temporarily unavailable. Please try again.",
            503,
        ) from exc

    now = datetime.now(UTC)
    user_message = ChatMessage(
        session_id=session.id,
        role="user",
        content=payload.content,
        citations=[],
        created_at=now,
    )
    assistant_message = ChatMessage(
        session_id=session.id,
        role="assistant",
        content=result.answer,
        citations=result.citations,
        model_name=result.model_name,
        created_at=now + timedelta(microseconds=1),
    )
    if session.title == DEFAULT_TITLE:
        session.title = payload.content[:60]
    session.updated_at = now + timedelta(microseconds=2)

    db.add_all([user_message, assistant_message])
    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)
    db.refresh(session)

    message_count = db.scalar(
        select(func.count(ChatMessage.id)).where(ChatMessage.session_id == session.id)
    )
    return ChatAskResponse(
        session=_to_summary(session, int(message_count or 0)),
        user_message=ChatMessageResponse.model_validate(user_message),
        assistant_message=ChatMessageResponse.model_validate(assistant_message),
    )


def _ensure_chat_ready(db: Session, document: Document) -> None:
    if document.status != "completed":
        raise AppError(
            "DOCUMENT_NOT_READY",
            "The document must finish processing before it can be used for chat",
            409,
        )

    chunk_count = db.scalar(
        select(func.count())
        .select_from(DocumentChunk)
        .where(DocumentChunk.document_id == document.id)
    )
    if not chunk_count:
        raise AppError(
            "DOCUMENT_NOT_INDEXED",
            "This document has no search index yet. Reindex it before chatting.",
            409,
        )


def _to_summary(session: ChatSession, message_count: int) -> ChatSessionSummary:
    return ChatSessionSummary(
        id=session.id,
        document_id=session.document_id,
        title=session.title,
        message_count=message_count,
        created_at=session.created_at,
        updated_at=session.updated_at,
    )
