"""Health check and metrics routes."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Response
from sqlalchemy.ext.asyncio import AsyncSession
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
import time

from api.core.database import get_db
from api.core.config import settings
from api.schemas.system import (
    HealthResponse,
    SystemStatus,
    ServiceStatus,
    GPUWorkerStatus,
)
from api.services.mock_gpu_workers import mock_gpu_worker_service
from api.services.mock_vector_db import mock_vector_db_service

router = APIRouter(tags=["Health & Metrics"])


@router.get("/health", response_model=HealthResponse)
async def health_check(
    db: AsyncSession = Depends(get_db),
):
    """Health check endpoint."""
    # Check database connectivity
    try:
        await db.execute("SELECT 1")
        db_status = "healthy"
    except Exception:
        db_status = "unhealthy"
    
    overall_status = "healthy" if db_status == "healthy" else "degraded"
    
    return HealthResponse(
        status=overall_status,
        version="0.1.0",
        timestamp=datetime.now(timezone.utc),
    )


@router.get("/api/v1/system/status", response_model=SystemStatus)
async def system_status(
    db: AsyncSession = Depends(get_db),
):
    """Get detailed system status."""
    start_time = time.time()
    
    # Check API service
    api_latency = int((time.time() - start_time) * 1000)
    api_status = ServiceStatus(
        status="up",
        latency_ms=api_latency,
        last_check=datetime.now(timezone.utc),
    )
    
    # Check queue (mock)
    queue_status = ServiceStatus(
        status="up",
        latency_ms=5,
        last_check=datetime.now(timezone.utc),
    )
    
    # Check inference (mock)
    inference_status = ServiceStatus(
        status="up",
        latency_ms=50,
        last_check=datetime.now(timezone.utc),
    )
    
    # Check vector DB
    vector_doc_count = await mock_vector_db_service.get_document_count()
    vector_status = ServiceStatus(
        status="up" if vector_doc_count >= 0 else "down",
        latency_ms=10,
        last_check=datetime.now(timezone.utc),
    )
    
    # Get GPU workers
    gpu_workers = mock_gpu_worker_service.get_all_workers()
    gpu_worker_status = [
        GPUWorkerStatus(
            worker_id=w.worker_id,
            status=w.status,
            model_loaded=w.model_loaded,
            gpu_memory_used=w.gpu_memory_used,
            gpu_memory_total=w.gpu_memory_total,
            queue_size=w.queue_size,
        )
        for w in gpu_workers
    ]
    
    # Determine overall status
    all_healthy = (
        api_status.status == "up" and
        queue_status.status == "up" and
        inference_status.status == "up" and
        vector_status.status == "up"
    )
    
    overall_status = "healthy" if all_healthy else "degraded"
    
    return SystemStatus(
        status=overall_status,
        api_service=api_status,
        queue=queue_status,
        inference=inference_status,
        vector_db=vector_status,
        gpu_workers=gpu_worker_status,
    )


@router.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
