import uuid
from dataclasses import dataclass

from sqlalchemy import delete, func, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Document, Summary, Task
from app.schemas.summary import SummaryPayload


@dataclass(frozen=True)
class ProcessingClaim:
    document_id: uuid.UUID
    user_id: uuid.UUID
    storage_key: str
    attempt_count: int


def claim_document(db: Session, document_id: uuid.UUID) -> ProcessingClaim | None:
    """Atomically move a queued document to processing.

    Returns None when the document is missing or was already claimed, which
    makes duplicate Celery deliveries a no-op.
    """
    row = db.execute(
        update(Document)
        .where(Document.id == document_id, Document.status == "queued")
        .values(
            status="processing",
            processing_started_at=func.now(),
            attempt_count=Document.attempt_count + 1,
            updated_at=func.now(),
        )
        .returning(Document.user_id, Document.storage_key, Document.attempt_count)
    ).first()
    db.commit()

    if row is None:
        return None
    return ProcessingClaim(
        document_id=document_id,
        user_id=row.user_id,
        storage_key=row.storage_key,
        attempt_count=row.attempt_count,
    )


def mark_failed(db: Session, document_id: uuid.UUID, code: str, message: str) -> None:
    db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(
            status="failed",
            error_code=code,
            error_message=message,
            processing_started_at=None,
            updated_at=func.now(),
        )
    )
    db.commit()


def release_for_retry(db: Session, document_id: uuid.UUID) -> None:
    db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(
            status="queued",
            processing_started_at=None,
            updated_at=func.now(),
        )
    )
    db.commit()


def release_for_quota(db: Session, document_id: uuid.UUID) -> None:
    """Park a document in the queue without spending a retry attempt.

    The AI budget is per day, so a document may legitimately wait several days
    for its turn; that must not count towards MAX_JOB_ATTEMPTS.
    """
    db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(
            status="queued",
            attempt_count=0,
            error_code=None,
            error_message=None,
            processing_started_at=None,
            updated_at=func.now(),
        )
    )
    db.commit()


def save_summary(db: Session, document_id: uuid.UUID, payload: SummaryPayload) -> None:
    """Insert or update the single summary row for a document."""
    statement = (
        pg_insert(Summary)
        .values(
            document_id=document_id,
            summary=payload.summary,
            key_points=payload.key_points,
            model_name=settings.GEMINI_MODEL,
        )
        .on_conflict_do_update(
            index_elements=[Summary.document_id],
            set_={
                "summary": payload.summary,
                "key_points": payload.key_points,
                "model_name": settings.GEMINI_MODEL,
                "updated_at": func.now(),
            },
        )
    )
    db.execute(statement)
    db.commit()


def mark_completed(db: Session, document_id: uuid.UUID) -> None:
    db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(
            status="completed",
            processed_at=func.now(),
            processing_started_at=None,
            error_code=None,
            error_message=None,
            updated_at=func.now(),
        )
    )
    db.commit()


def reset_for_reprocess(db: Session, document: Document) -> Document:
    # Drafts are AI output and are regenerated; confirmed tasks are preserved.
    db.execute(delete(Task).where(Task.document_id == document.id, Task.status == "draft"))
    document.status = "queued"
    document.attempt_count = 0
    document.processing_started_at = None
    document.processed_at = None
    document.error_code = None
    document.error_message = None
    db.commit()
    db.refresh(document)
    return document


def get_summary(db: Session, document_id: uuid.UUID) -> Summary | None:
    return db.query(Summary).filter(Summary.document_id == document_id).one_or_none()
