import logging
import re
import tempfile
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from pathlib import PurePath
from typing import BinaryIO

import pymupdf
from fastapi import UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.models import Document, Task, User
from app.services import quota_service, storage_service

logger = logging.getLogger(__name__)

CHUNK_SIZE = 1024 * 1024
BANGKOK_TZ = timezone(timedelta(hours=7), "Asia/Bangkok")
PDF_MAGIC_BYTES = b"%PDF-"
MAX_FILENAME_LENGTH = 255


@dataclass
class PreparedUpload:
    """Validated upload held in a temporary, rewindable stream."""

    file: BinaryIO
    filename: str
    file_size: int
    page_count: int


def today_start_utc() -> datetime:
    """Return midnight today in Asia/Bangkok, converted to UTC."""
    now = datetime.now(BANGKOK_TZ)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(UTC)


def sanitize_filename(filename: str) -> str:
    """Keep only the base name and strip characters that are unsafe to display."""
    base = PurePath(filename.replace("\\", "/")).name
    base = re.sub(r"[\x00-\x1f\x7f]", "", base).strip()
    base = base[:MAX_FILENAME_LENGTH]
    if not base or base in {".", ".."}:
        base = "document.pdf"
    if not base.lower().endswith(".pdf"):
        base = f"{base}.pdf"
    return base


def prepare_upload(upload: UploadFile) -> PreparedUpload:
    """Stream the upload to a temp file while enforcing size and PDF limits."""
    filename = sanitize_filename(upload.filename or "document.pdf")
    max_bytes = max(settings.MAX_UPLOAD_SIZE_MB, 0) * 1024 * 1024
    # The caller owns the stream and closes it after the upload is persisted.
    buffer = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")  # noqa: SIM115

    try:
        total = 0
        while chunk := upload.file.read(CHUNK_SIZE):
            total += len(chunk)
            if total > max_bytes:
                raise AppError(
                    "FILE_TOO_LARGE",
                    f"File exceeds the {settings.MAX_UPLOAD_SIZE_MB} MB limit",
                    413,
                )
            buffer.write(chunk)

        if total == 0:
            raise AppError("INVALID_FILE_TYPE", "Uploaded file is empty", 415)

        buffer.seek(0)
        if buffer.read(len(PDF_MAGIC_BYTES)) != PDF_MAGIC_BYTES:
            raise AppError("INVALID_FILE_TYPE", "Uploaded file is not a PDF", 415)

        buffer.seek(0)
        page_count = _read_page_count(buffer.read())

        buffer.seek(0)
        return PreparedUpload(
            file=buffer,
            filename=filename,
            file_size=total,
            page_count=page_count,
        )
    except Exception:
        buffer.close()
        raise


def _read_page_count(data: bytes) -> int:
    try:
        with pymupdf.open(stream=data, filetype="pdf") as pdf:
            if pdf.needs_pass:
                raise AppError("INVALID_PDF", "Password-protected PDFs are not supported", 422)
            page_count = pdf.page_count
    except AppError:
        raise
    except Exception as exc:
        raise AppError("INVALID_PDF", "The file is not a readable PDF", 422) from exc

    if page_count < 1:
        raise AppError("INVALID_PDF", "The PDF has no pages", 422)
    if page_count > settings.MAX_PDF_PAGES:
        raise AppError(
            "TOO_MANY_PAGES",
            f"PDF exceeds the {settings.MAX_PDF_PAGES} page limit",
            422,
        )
    return page_count


def ensure_within_quota(db: Session, user_id: uuid.UUID, page_count: int) -> None:
    """Reject the upload when daily per-user or global limits would be exceeded."""
    day_start = today_start_utc()
    user_filter = (Document.user_id == user_id, Document.created_at >= day_start)

    files_today = db.scalar(select(func.count()).select_from(Document).where(*user_filter)) or 0
    if files_today >= settings.DAILY_FILE_QUOTA:
        raise AppError(
            "DAILY_FILE_QUOTA_EXCEEDED",
            f"Daily limit of {settings.DAILY_FILE_QUOTA} files reached",
            429,
        )

    pages_today = (
        db.scalar(select(func.coalesce(func.sum(Document.page_count), 0)).where(*user_filter)) or 0
    )
    if pages_today + page_count > settings.DAILY_PAGE_QUOTA:
        raise AppError(
            "DAILY_PAGE_QUOTA_EXCEEDED",
            f"Daily limit of {settings.DAILY_PAGE_QUOTA} pages reached",
            429,
        )

    global_today = (
        db.scalar(
            select(func.count()).select_from(Document).where(Document.created_at >= day_start)
        )
        or 0
    )
    if global_today >= settings.GLOBAL_DAILY_FILE_QUOTA:
        raise AppError(
            "GLOBAL_QUOTA_EXCEEDED",
            "The daily upload limit for the whole service has been reached",
            429,
        )


def create_document(db: Session, user: User, prepared: PreparedUpload) -> Document:
    ensure_within_quota(db, user.id, prepared.page_count)

    document_id = uuid.uuid4()
    storage_key = f"documents/{user.id}/{document_id}.pdf"

    storage_service.upload_pdf(prepared.file, storage_key)

    document = Document(
        id=document_id,
        user_id=user.id,
        filename=prepared.filename,
        storage_key=storage_key,
        status="queued",
        page_count=prepared.page_count,
        file_size=prepared.file_size,
        mime_type="application/pdf",
    )
    db.add(document)
    try:
        db.commit()
    except Exception:
        db.rollback()
        _try_delete_object(storage_key)
        raise

    db.refresh(document)
    return document


def get_document_or_404(db: Session, user_id: uuid.UUID, document_id: uuid.UUID) -> Document:
    document = db.scalar(
        select(Document).where(Document.id == document_id, Document.user_id == user_id)
    )
    if document is None:
        # 404 rather than 403 so other users' document IDs are not confirmed.
        raise AppError("DOCUMENT_NOT_FOUND", "Document not found", 404)
    return document


def list_documents(
    db: Session,
    user_id: uuid.UUID,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
) -> tuple[list[Document], int]:
    conditions = [Document.user_id == user_id]
    if status is not None:
        conditions.append(Document.status == status)

    total = db.scalar(select(func.count()).select_from(Document).where(*conditions)) or 0
    items = db.scalars(
        select(Document)
        .where(*conditions)
        .order_by(Document.created_at.desc(), Document.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return list(items), total


def delete_document(db: Session, document: Document) -> None:
    """Delete drafts, then the record, then the object; log orphans instead of failing."""
    storage_key = document.storage_key
    # Drafts belong to the AI output; confirmed/pending tasks survive with document_id = NULL
    # through the FK's ON DELETE SET NULL.
    db.execute(delete(Task).where(Task.document_id == document.id, Task.status == "draft"))
    db.delete(document)
    db.commit()

    try:
        storage_service.delete_pdf(storage_key)
    except Exception:
        logger.error(
            "orphan_object",
            extra={"extra_fields": {"storage_key": storage_key, "event": "orphan_object"}},
        )


def apply_stale_transitions(db: Session, document: Document) -> Document:
    """Lazily fail documents stuck in queued/processing past their deadlines."""
    now = datetime.now(UTC)
    if (
        document.status == "processing"
        and document.processing_started_at is not None
        and document.processing_started_at + timedelta(minutes=settings.PROCESSING_TIMEOUT_MINUTES)
        <= now
    ):
        document.status = "failed"
        document.error_code = "PROCESSING_TIMEOUT"
        document.error_message = "Processing took too long. Please try again."
    elif (
        document.status == "queued"
        # While the AI is paused the queue is expected to be idle, so waiting
        # documents are not punished; they are re-queued when the day resets.
        and not quota_service.is_paused()
        and document.updated_at + timedelta(minutes=settings.QUEUE_TIMEOUT_MINUTES) <= now
    ):
        document.status = "failed"
        document.error_code = "QUEUE_TIMEOUT"
        document.error_message = "The document waited too long in the queue. Please try again."
    else:
        return document

    db.commit()
    db.refresh(document)
    return document


def _try_delete_object(storage_key: str) -> None:
    try:
        storage_service.delete_pdf(storage_key)
    except Exception:
        logger.error(
            "orphan_object",
            extra={"extra_fields": {"storage_key": storage_key, "event": "orphan_object"}},
        )
