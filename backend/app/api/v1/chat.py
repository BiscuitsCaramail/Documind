import logging
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.database import get_db
from app.models import User
from app.schemas.chat import (
    ChatAskRequest,
    ChatAskResponse,
    ChatSessionCreate,
    ChatSessionDetail,
    ChatSessionSummary,
)
from app.services import chat_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.get("/sessions", response_model=list[ChatSessionSummary])
def list_chat_sessions(
    document_id: uuid.UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChatSessionSummary]:
    return chat_service.list_sessions(db, user.id, document_id)


@router.post(
    "/sessions",
    status_code=status.HTTP_201_CREATED,
    response_model=ChatSessionSummary,
)
def create_chat_session(
    payload: ChatSessionCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionSummary:
    session = chat_service.create_session(db, user, payload)
    logger.info(
        "chat_session_created",
        extra={
            "extra_fields": {
                "user_id": str(user.id),
                "session_id": str(session.id),
                "document_id": str(session.document_id),
            }
        },
    )
    return session


@router.get("/sessions/{session_id}", response_model=ChatSessionDetail)
def get_chat_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatSessionDetail:
    return chat_service.get_session_detail(db, user.id, session_id)


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat_session(
    session_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    chat_service.delete_session(db, user.id, session_id)
    logger.info(
        "chat_session_deleted",
        extra={"extra_fields": {"user_id": str(user.id), "session_id": str(session_id)}},
    )


@router.post(
    "/sessions/{session_id}/messages",
    status_code=status.HTTP_201_CREATED,
    response_model=ChatAskResponse,
)
def ask_chat_session(
    session_id: uuid.UUID,
    payload: ChatAskRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatAskResponse:
    response = chat_service.ask(db, user, session_id, payload)
    logger.info(
        "chat_message_answered",
        extra={
            "extra_fields": {
                "user_id": str(user.id),
                "session_id": str(session_id),
                "citations": len(response.assistant_message.citations),
                "model": response.assistant_message.model_name,
            }
        },
    )
    return response
