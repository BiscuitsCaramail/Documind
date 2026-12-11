import logging
import uuid
from typing import Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.api.deps import get_current_user
from app.core.errors import AppError
from app.database import get_db
from app.models import Document, User
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentStatusResponse,
    DocumentUploadResponse,
)
from app.schemas.summary import SummaryResponse
from app.schemas.task import TaskResponse
from app.services import (
    document_processing,
    document_service,
    quota_service,
    storage_service,
    task_service,
)
from app.workers.tasks import process_document_task

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/octet-stream",
    "",
}
DocumentStatus = Literal["queued", "processing", "completed", "failed"]


def _content_disposition(filename: str) -> str:
    fallback = filename.encode("ascii", "ignore").decode().replace('"', "") or "document.pdf"
    return f"inline; filename=\"{fallback}\"; filename*=UTF-8''{quote(filename)}"


def _enqueue_or_fail(db: Session, document: Document) -> Document:
    """Queue processing; a broker failure is visible as failed/QUEUE_TIMEOUT."""
    try:
        process_document_task.delay(str(document.id))
    except Exception:
        logger.exception(
            "enqueue_failed",
            extra={"extra_fields": {"document_id": str(document.id)}},
        )
        document_processing.mark_failed(
            db,
            document.id,
            "QUEUE_TIMEOUT",
            "The document could not be queued for processing. Please try again.",
        )
        db.refresh(document)
    return document


@router.get("", response_model=DocumentListResponse)
def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: DocumentStatus | None = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    items, total = document_service.list_documents(
        db,
        user.id,
        page=page,
        page_size=page_size,
        status=status_filter,
    )
    return DocumentListResponse(
        items=[DocumentResponse.model_validate(item) for item in items],
        page=page,
        page_size=page_size,
        total=total,
    )


@router.post("", status_code=status.HTTP_202_ACCEPTED, response_model=DocumentUploadResponse)
def upload_document(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DocumentUploadResponse:
    content_type = (file.content_type or "").lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise AppError("INVALID_FILE_TYPE", "Only PDF uploads are supported", 415)

    # Don't accept files the worker cannot process today.
    quota_service.raise_if_paused()

    prepared = document_service.prepare_upload(file)
    try:
        document = document_service.create_document(db, user, prepared)
    finally:
        prepared.file.close()

    document = _enqueue_or_fail(db, document)

    logger.info(
        "document_uploaded",
        extra={
            "extra_fields": {
                "user_id": str(user.id),
                "document_id": str(document.id),
                "file_size": document.file_size,
                "page_count": document.page_count,
                "status": document.status,
            }
        },
    )
    return DocumentUploadResponse(
        document_id=document.id,
        filename=document.filename,
        status=document.status,
        page_count=document.page_count,
    )


@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Document:
    return document_service.get_document_or_404(db, user.id, document_id)


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
def get_document_status(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Document:
    document = document_service.get_document_or_404(db, user.id, document_id)
    return document_service.apply_stale_transitions(db, document)


@router.get("/{document_id}/summary", response_model=SummaryResponse)
def get_document_summary(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SummaryResponse:
    document = document_service.get_document_or_404(db, user.id, document_id)
    summary = document_processing.get_summary(db, document.id)
    if summary is None:
        raise AppError("SUMMARY_NOT_FOUND", "Summary is not available yet", 404)
    return SummaryResponse.model_validate(summary)


@router.get("/{document_id}/tasks", response_model=list[TaskResponse])
def get_document_tasks(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TaskResponse]:
    tasks = task_service.list_document_tasks(db, user.id, document_id)
    return [TaskResponse.model_validate(task) for task in tasks]


@router.post(
    "/{document_id}/reprocess",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=DocumentResponse,
)
def reprocess_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Document:
    document = document_service.get_document_or_404(db, user.id, document_id)
    if document.status not in {"completed", "failed"}:
        raise AppError("DOCUMENT_BUSY", "Document is currently processing", 409)

    document = document_processing.reset_for_reprocess(db, document)
    document = _enqueue_or_fail(db, document)

    logger.info(
        "document_reprocess_requested",
        extra={"extra_fields": {"user_id": str(user.id), "document_id": str(document.id)}},
    )
    return document


@router.get("/{document_id}/file")
def download_document_file(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    document = document_service.get_document_or_404(db, user.id, document_id)
    body = storage_service.open_pdf(document.storage_key)

    return StreamingResponse(
        body.iter_chunks(64 * 1024),
        media_type="application/pdf",
        headers={
            "Content-Disposition": _content_disposition(document.filename),
            "Cache-Control": "private, no-store",
        },
        background=BackgroundTask(body.close),
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    document = document_service.get_document_or_404(db, user.id, document_id)
    document_service.delete_document(db, document)

    logger.info(
        "document_deleted",
        extra={"extra_fields": {"user_id": str(user.id), "document_id": str(document_id)}},
    )
