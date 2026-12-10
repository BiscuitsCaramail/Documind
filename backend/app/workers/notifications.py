import logging

from app.database import SessionLocal
from app.services import notification_service
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="notifications.generate")
def generate_due_notifications_task() -> dict:
    """Daily Celery Beat job that creates due-task reminders."""
    with SessionLocal() as db:
        stats = notification_service.generate_due_notifications(db)

    logger.info(
        "notifications_generated",
        extra={
            "extra_fields": {
                "created": stats["created"],
                "skipped": stats["skipped"],
                "date": stats["date"],
            }
        },
    )
    return stats
