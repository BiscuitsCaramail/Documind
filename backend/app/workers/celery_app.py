from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

celery_app = Celery(
    "documind",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.workers.tasks", "app.workers.notifications"],
)

# Bangkok is UTC+7 all year round, so the daily reminder time maps to a fixed
# UTC hour and Celery Beat can keep running with its UTC clock.
_notification_hour_utc = (settings.NOTIFICATION_DAILY_HOUR_BANGKOK - 7) % 24

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    # Processing must never outlive the status endpoint's 15-minute timeout.
    task_soft_time_limit=settings.PROCESSING_TIMEOUT_MINUTES * 60 - 60,
    task_time_limit=settings.PROCESSING_TIMEOUT_MINUTES * 60,
    beat_schedule={
        "due-task-notifications": {
            "task": "notifications.generate",
            "schedule": crontab(hour=_notification_hour_utc, minute=0),
        },
    },
)
