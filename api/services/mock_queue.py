"""Mock queue service for local development."""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional, Callable, List
from dataclasses import dataclass, field


@dataclass
class Job:
    """Queue job."""

    id: str
    job_type: str
    payload: Dict[str, Any]
    status: str = "pending"
    priority: int = 0
    retries: int = 0
    max_retries: int = 3
    result: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class MockQueueService:
    """Mock queue service for local development."""

    def __init__(self):
        self._queues: Dict[str, List[Job]] = {
            "default": [],
            "high_priority": [],
            "low_priority": [],
        }
        self._handlers: Dict[str, Callable] = {}
        self._workers: List[asyncio.Task] = []
        self._running = False
        self._lock = asyncio.Lock()

    async def start(self):
        """Start the queue processor."""
        self._running = True
        self._workers = [
            asyncio.create_task(self._process_queue("high_priority")),
            asyncio.create_task(self._process_queue("default")),
            asyncio.create_task(self._process_queue("low_priority")),
        ]

    async def stop(self):
        """Stop the queue processor."""
        self._running = False
        for worker in self._workers:
            worker.cancel()
        await asyncio.gather(*self._workers, return_exceptions=True)

    def register_handler(self, job_type: str, handler: Callable):
        """Register a handler for a job type."""
        self._handlers[job_type] = handler

    async def enqueue(
        self,
        job_type: str,
        payload: Dict[str, Any],
        priority: str = "default",
    ) -> Job:
        """Add a job to the queue."""
        job = Job(
            id=str(uuid.uuid4()),
            job_type=job_type,
            payload=payload,
            priority={"high_priority": 2, "default": 1, "low_priority": 0}.get(priority, 1),
        )
        
        async with self._lock:
            if priority not in self._queues:
                priority = "default"
            self._queues[priority].append(job)
        
        return job

    async def _process_queue(self, queue_name: str):
        """Process jobs from a queue."""
        while self._running:
            job = None
            
            async with self._lock:
                if self._queues[queue_name]:
                    job = self._queues[queue_name].pop(0)
            
            if job:
                await self._process_job(job)
            else:
                await asyncio.sleep(0.1)

    async def _process_job(self, job: Job):
        """Process a single job."""
        job.status = "processing"
        job.started_at = datetime.now(timezone.utc)
        
        handler = self._handlers.get(job.job_type)
        
        if not handler:
            job.status = "failed"
            job.error_message = f"No handler registered for job type: {job.job_type}"
            job.completed_at = datetime.now(timezone.utc)
            return
        
        try:
            result = await handler(job.payload)
            job.status = "completed"
            job.result = result
        except Exception as e:
            job.retries += 1
            if job.retries >= job.max_retries:
                job.status = "failed"
                job.error_message = str(e)
            else:
                job.status = "pending"
                async with self._lock:
                    self._queues["default"].insert(0, job)
        finally:
            if job.status in ("completed", "failed"):
                job.completed_at = datetime.now(timezone.utc)

    async def get_job_status(self, job_id: str) -> Optional[Job]:
        """Get job status by ID."""
        async with self._lock:
            for queue in self._queues.values():
                for job in queue:
                    if job.id == job_id:
                        return job
        return None

    def get_queue_stats(self) -> Dict[str, int]:
        """Get queue statistics."""
        return {
            queue_name: len(jobs)
            for queue_name, jobs in self._queues.items()
        }


# Global mock queue service instance
mock_queue_service = MockQueueService()
