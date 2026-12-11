import logging
import uuid

from celery import Task

from app.core.config import settings
from app.core.errors import AppError
from app.database import SessionLocal
from app.services import (
    document_processing,
    gemini_service,
    pdf_service,
    quota_service,
    rag_service,
    storage_service,
    task_extraction,
    task_service,
)
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# Backoff for transient failures, indexed by the attempt that just failed.
RETRY_DELAYS_SECONDS = (30, 120, 300)
PERMANENT_ERROR_CODES = {"NO_TEXT_LAYER", "INVALID_PDF", "TOO_MANY_PAGES"}


@celery_app.task(bind=True, name="documents.process")
def process_document_task(self: Task, document_id: str) -> None:
    try:
        document_uuid = uuid.UUID(document_id)
    except ValueError:
        logger.error("invalid_document_id", extra={"extra_fields": {"document_id": document_id}})
        return

    if quota_service.is_paused():
        # Leave the document queued: the supervisor re-queues it tomorrow.
        logger.warning(
            "processing_paused_quota",
            extra={"extra_fields": {"document_id": document_id, "event": "paused"}},
        )
        return

    with SessionLocal() as db:
        claim = document_processing.claim_document(db, document_uuid)
        if claim is None:
            logger.info(
                "processing_skipped",
                extra={"extra_fields": {"document_id": document_id, "event": "no_op"}},
            )
            return

        try:
            pdf_bytes = storage_service.download_pdf_bytes(claim.storage_key)
            extracted = pdf_service.extract_text(pdf_bytes)
            payload = gemini_service.generate_summary(extracted.text)
            document_processing.save_summary(db, document_uuid, payload)

            extraction = task_extraction.extract_tasks(extracted.text)
            task_count = task_service.replace_draft_tasks(
                db, document_uuid, claim.user_id, extraction
            )

            chunk_count = rag_service.index_document(
                db, document_uuid, claim.user_id, extracted.pages
            )

            document_processing.mark_completed(db, document_uuid)
            logger.info(
                "document_processed",
                extra={
                    "extra_fields": {
                        "document_id": document_id,
                        "attempt": claim.attempt_count,
                        "pages": len(extracted.pages),
                        "chars": extracted.char_count,
                        "task_drafts": task_count,
                        "chunks": chunk_count,
                    }
                },
            )
        except AppError as exc:
            if exc.code == "AI_QUOTA_EXHAUSTED":
                # Not a failure: hand the document back to the queue so it can
                # run after the quota resets, without burning a retry.
                document_processing.release_for_quota(db, document_uuid)
                logger.warning(
                    "processing_paused_quota",
                    extra={
                        "extra_fields": {
                            "document_id": document_id,
                            "event": "released_to_queue",
                        }
                    },
                )
                return

            if exc.code in PERMANENT_ERROR_CODES:
                _mark_failed(db, document_uuid, exc.code, exc.message)
                logger.warning(
                    "document_failed",
                    extra={
                        "extra_fields": {
                            "document_id": document_id,
                            "error_code": exc.code,
                            "attempt": claim.attempt_count,
                        }
                    },
                )
                return
            _retry_or_fail(self, db, document_uuid, claim.attempt_count, exc.code, exc.message)
        except gemini_service.AIPermanentError as exc:
            _mark_failed(db, document_uuid, "AI_PROVIDER_ERROR", str(exc))
            logger.warning(
                "document_failed",
                extra={
                    "extra_fields": {
                        "document_id": document_id,
                        "error_code": "AI_PROVIDER_ERROR",
                        "attempt": claim.attempt_count,
                    }
                },
            )
        except gemini_service.AITransientError as exc:
            _retry_or_fail(
                self,
                db,
                document_uuid,
                claim.attempt_count,
                "AI_PROVIDER_ERROR",
                str(exc),
            )
        except Exception:
            logger.exception(
                "document_processing_error",
                extra={"extra_fields": {"document_id": document_id}},
            )
            _retry_or_fail(
                self,
                db,
                document_uuid,
                claim.attempt_count,
                "INTERNAL_ERROR",
                "Processing failed unexpectedly",
            )


def _retry_or_fail(
    task: Task,
    db,
    document_id: uuid.UUID,
    attempt: int,
    code: str,
    message: str,
) -> None:
    if attempt >= settings.MAX_JOB_ATTEMPTS:
        final_code = "STORAGE_ERROR" if code == "STORAGE_ERROR" else "AI_PROVIDER_ERROR"
        _mark_failed(db, document_id, final_code, message)
        logger.error(
            "document_failed_after_retries",
            extra={
                "extra_fields": {
                    "document_id": str(document_id),
                    "error_code": final_code,
                    "attempt": attempt,
                }
            },
        )
        return

    document_processing.release_for_retry(db, document_id)
    countdown = RETRY_DELAYS_SECONDS[min(attempt - 1, len(RETRY_DELAYS_SECONDS) - 1)]
    logger.warning(
        "document_retry_scheduled",
        extra={
            "extra_fields": {
                "document_id": str(document_id),
                "attempt": attempt,
                "countdown": countdown,
                "error_code": code,
            }
        },
    )
    raise task.retry(countdown=countdown)


def _mark_failed(db, document_id: uuid.UUID, code: str, message: str) -> None:
    document_processing.mark_failed(db, document_id, code, message)
