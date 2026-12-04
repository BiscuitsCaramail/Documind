from redis import Redis
from sqlalchemy import text

from app.core.config import settings
from app.database import engine
from app.services.storage_service import build_s3_client


def check_database() -> None:
    """Raise if PostgreSQL cannot serve a trivial query."""
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))


def check_redis() -> None:
    """Raise if Redis cannot answer PING."""
    client = Redis.from_url(
        settings.REDIS_URL,
        socket_connect_timeout=2,
        socket_timeout=2,
        decode_responses=True,
    )
    try:
        client.ping()
    finally:
        client.close()


def check_storage() -> None:
    """Raise if the configured bucket cannot be reached."""
    client = build_s3_client()
    client.head_bucket(Bucket=settings.S3_BUCKET)
