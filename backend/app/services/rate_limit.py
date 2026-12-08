import logging

from fastapi import Request
from redis import Redis, RedisError

from app.core.config import settings
from app.core.errors import AppError

logger = logging.getLogger(__name__)

_redis_client: Redis | None = None


def get_redis_client() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        )
    return _redis_client


def enforce_rate_limit(
    request: Request,
    *,
    bucket: str,
    limit: int,
    window_seconds: int = 60,
) -> None:
    """Fixed-window rate limit per client IP, backed by Redis.

    Fails open if Redis is unavailable so authentication stays usable during a
    cache outage; the failure is logged for operators.
    """
    client_ip = request.client.host if request.client is not None else "unknown"
    key = f"ratelimit:{bucket}:{client_ip}"

    try:
        client = get_redis_client()
        count = client.incr(key)
        if count == 1:
            client.expire(key, window_seconds)
        if count > limit:
            retry_after = client.ttl(key)
            raise AppError(
                "RATE_LIMITED",
                "Too many requests. Please try again later.",
                429,
                details={"retry_after_seconds": max(retry_after, 1)},
            )
    except AppError:
        raise
    except RedisError:
        logger.warning(
            "rate_limit_unavailable",
            extra={"extra_fields": {"bucket": bucket, "client_ip": client_ip}},
        )
