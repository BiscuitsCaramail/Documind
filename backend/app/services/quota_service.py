"""Daily AI request budget, shared by the API and the background worker.

Gemini free tiers cap requests per day and the provider does not expose how
many are left, so the app keeps its own conservative budget in Redis:

* every generation (summary / tasks / chat) and embedding call is counted,
* when a bucket passes its limit the AI is *paused* for the rest of the
  Bangkok day (a provider 429 trips it too),
* the supervisor stops the Celery worker while paused and resumes it on the
  next Bangkok day.
"""

from __future__ import annotations

import logging
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from redis import RedisError

from app.core.config import settings
from app.core.errors import AppError
from app.services.rate_limit import get_redis_client

logger = logging.getLogger(__name__)

BANGKOK = ZoneInfo("Asia/Bangkok")
GENERATION = "generation"
EMBEDDING = "embedding"
PAUSE_MARKER_KEY = "ai:quota:pause-marker"


def _now() -> datetime:
    return datetime.now(BANGKOK)


def _today(now: datetime | None = None) -> date:
    current = now or _now()
    if current.tzinfo is None:
        current = current.replace(tzinfo=BANGKOK)
    return current.astimezone(BANGKOK).date()


def _reset_at(now: datetime | None = None) -> datetime:
    """Next Bangkok midnight, when the daily budget starts again."""
    return datetime.combine(_today(now) + timedelta(days=1), time.min, tzinfo=BANGKOK)


def _limit(kind: str) -> int:
    if kind == EMBEDDING:
        return max(0, settings.AI_DAILY_EMBEDDING_LIMIT)
    return max(0, settings.AI_DAILY_GENERATION_LIMIT)


def _usage_key(kind: str, day: date | None = None) -> str:
    return f"ai:quota:{day or _today()}:{kind}"


def _paused_key(day: date | None = None) -> str:
    return f"ai:quota:{day or _today()}:paused"


def _seconds_until_reset(now: datetime | None = None) -> int:
    current = now or _now()
    return max(1, int((_reset_at(current) - current).total_seconds()))


def used(kind: str, day: date | None = None) -> int:
    """Requests already spent in this bucket today (0 when Redis is down)."""
    try:
        value = get_redis_client().get(_usage_key(kind, day))
    except RedisError:
        logger.warning(
            "quota_counter_unavailable",
            extra={"extra_fields": {"bucket": kind}},
        )
        return 0
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def remaining(kind: str) -> int:
    return max(0, _limit(kind) - used(kind))


def paused_reason(day: date | None = None) -> str | None:
    try:
        return get_redis_client().get(_paused_key(day))
    except RedisError:
        return None


def is_paused() -> bool:
    return paused_reason() is not None


def exhausted_error(reason: str = "daily_budget") -> AppError:
    return AppError(
        "AI_QUOTA_EXHAUSTED",
        "The daily AI quota is nearly used up. Processing resumes after midnight (Bangkok).",
        503,
        details={"paused_reason": reason, "resume_at": _reset_at().isoformat()},
    )


def raise_if_paused() -> None:
    reason = paused_reason()
    if reason is not None:
        raise exhausted_error(reason)


def consume(kind: str, amount: int = 1) -> None:
    """Count AI requests before they are sent, or raise AI_QUOTA_EXHAUSTED.

    Fails open when Redis is unavailable so a cache outage cannot take the
    whole product down (the same trade-off as the API rate limiter).
    """
    reason = paused_reason()
    if reason is not None:
        raise exhausted_error(reason)

    now = _now()
    key = _usage_key(kind)
    try:
        client = get_redis_client()
        count = client.incrby(key, amount)
        if count == amount:
            client.expireat(key, int(_reset_at(now).timestamp()))
    except RedisError:
        logger.warning(
            "quota_guard_unavailable",
            extra={"extra_fields": {"bucket": kind}},
        )
        return

    if count > _limit(kind):
        trip("daily_budget")
        raise exhausted_error("daily_budget")


def trip(reason: str) -> None:
    """Pause all AI work until the next Bangkok midnight."""
    now = _now()
    ttl = _seconds_until_reset(now)
    try:
        client = get_redis_client()
        client.set(_paused_key(), reason, ex=ttl)
        # The marker survives the day rollover so the supervisor knows it has
        # documents to re-queue once the pause expires by itself.
        client.set(PAUSE_MARKER_KEY, _today(now).isoformat(), ex=ttl + 86400)
    except RedisError:
        logger.warning(
            "quota_pause_unavailable",
            extra={"extra_fields": {"reason": reason}},
        )
        return
    logger.warning(
        "quota_paused",
        extra={"extra_fields": {"reason": reason, "resume_at": _reset_at(now).isoformat()}},
    )


def paused_day() -> str | None:
    """Date of the last pause, kept for the supervisor's resume step."""
    try:
        return get_redis_client().get(PAUSE_MARKER_KEY)
    except RedisError:
        return None


def clear_pause() -> None:
    """Drop the pause and its marker (used after resuming, and by tests)."""
    try:
        client = get_redis_client()
        client.delete(_paused_key(), PAUSE_MARKER_KEY)
    except RedisError:
        logger.warning("quota_clear_unavailable")


def status() -> dict:
    reason = paused_reason()
    return {
        "date": _today().isoformat(),
        "paused": reason is not None,
        "paused_reason": reason,
        "resume_at": _reset_at().astimezone(UTC),
        "generation": {
            "used": used(GENERATION),
            "limit": _limit(GENERATION),
            "remaining": remaining(GENERATION),
        },
        "embedding": {
            "used": used(EMBEDDING),
            "limit": _limit(EMBEDDING),
            "remaining": remaining(EMBEDDING),
        },
    }
