import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import APIRouter, Response

from app.core.config import settings
from app.schemas.health import (
    AIQuotaResponse,
    LivenessResponse,
    ReadinessResponse,
    ServiceHealth,
)
from app.services import health_service, quota_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["health"])


def _checks() -> dict[str, Callable[[], None]]:
    return {
        "database": health_service.check_database,
        "redis": health_service.check_redis,
        "storage": health_service.check_storage,
    }


@router.get("/health", response_model=LivenessResponse)
def liveness() -> LivenessResponse:
    """Liveness probe: the API process is up."""
    return LivenessResponse(
        status="ok",
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        timestamp=datetime.now(UTC),
    )


@router.get("/health/ai-quota", response_model=AIQuotaResponse)
def ai_quota() -> AIQuotaResponse:
    """Daily AI request budget; the worker pauses when it is spent."""
    return AIQuotaResponse(**quota_service.status())


@router.get(
    "/health/ready",
    response_model=ReadinessResponse,
    responses={503: {"description": "One or more dependencies are unavailable"}},
)
def readiness(response: Response) -> ReadinessResponse:
    """Readiness probe: PostgreSQL, Redis and object storage are reachable."""
    services: dict[str, ServiceHealth] = {}

    for name, check in _checks().items():
        started = time.perf_counter()
        try:
            check()
        except Exception as exc:
            logger.warning(
                "readiness_check_failed",
                extra={"extra_fields": {"dependency": name, "error_type": type(exc).__name__}},
            )
            services[name] = ServiceHealth(
                status="error",
                latency_ms=int((time.perf_counter() - started) * 1000),
            )
        else:
            services[name] = ServiceHealth(
                status="ok",
                latency_ms=int((time.perf_counter() - started) * 1000),
            )

    all_ready = all(service.status == "ok" for service in services.values())
    if not all_ready:
        response.status_code = 503

    return ReadinessResponse(
        status="ok" if all_ready else "degraded",
        services=services,
        version=settings.APP_VERSION,
        timestamp=datetime.now(UTC),
    )
