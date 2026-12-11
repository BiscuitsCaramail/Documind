from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel

ServiceState = Literal["ok", "error"]


class ServiceHealth(BaseModel):
    status: ServiceState
    latency_ms: int


class LivenessResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    timestamp: datetime


class ReadinessResponse(BaseModel):
    status: Literal["ok", "degraded"]
    services: dict[str, ServiceHealth]
    version: str
    timestamp: datetime


class QuotaBucket(BaseModel):
    used: int
    limit: int
    remaining: int


class AIQuotaResponse(BaseModel):
    """Daily AI budget shared by the API and the background worker."""

    date: date
    paused: bool
    paused_reason: str | None = None
    resume_at: datetime
    generation: QuotaBucket
    embedding: QuotaBucket
