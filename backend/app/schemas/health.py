from datetime import datetime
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
