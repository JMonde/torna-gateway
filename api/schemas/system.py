"""System and health check schemas."""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    version: str
    timestamp: datetime


class ServiceStatus(BaseModel):
    """Service status schema."""

    status: str
    latency_ms: Optional[int] = None
    last_check: datetime


class GPUWorkerStatus(BaseModel):
    """GPU worker status schema."""

    worker_id: str
    status: str
    model_loaded: Optional[str]
    gpu_memory_used: int
    gpu_memory_total: int
    queue_size: int


class SystemStatus(BaseModel):
    """System status schema."""

    status: str
    api_service: ServiceStatus
    queue: ServiceStatus
    inference: ServiceStatus
    vector_db: ServiceStatus
    gpu_workers: List[GPUWorkerStatus]
