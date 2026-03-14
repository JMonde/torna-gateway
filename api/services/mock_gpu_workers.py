"""Mock GPU worker service for local development."""

import asyncio
import random
from datetime import datetime, timezone
from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class GPUWorker:
    """GPU worker status."""

    worker_id: str
    status: str = "idle"  # idle, busy, error
    model_loaded: Optional[str] = None
    gpu_memory_used: int = 0
    gpu_memory_total: int = 24 * 1024  # 24GB default
    queue_size: int = 0
    last_heartbeat: datetime = None

    def __post_init__(self):
        if self.last_heartbeat is None:
            self.last_heartbeat = datetime.now(timezone.utc)


class MockGPUWorkerService:
    """Mock GPU worker service for local development."""

    def __init__(self):
        self._workers: Dict[str, GPUWorker] = {
            "gpu-worker-1": GPUWorker(
                worker_id="gpu-worker-1",
                model_loaded="mistral-7b",
                gpu_memory_used=8 * 1024,
            ),
            "gpu-worker-2": GPUWorker(
                worker_id="gpu-worker-2",
                model_loaded="llama-13b",
                gpu_memory_used=12 * 1024,
            ),
            "gpu-worker-3": GPUWorker(
                worker_id="gpu-worker-3",
                model_loaded="mixtral-8x7b",
                gpu_memory_used=16 * 1024,
            ),
        }
        self._running = False

    async def start(self):
        """Start the GPU worker simulator."""
        self._running = True
        asyncio.create_task(self._simulate_worker_updates())

    async def stop(self):
        """Stop the GPU worker simulator."""
        self._running = False

    async def _simulate_worker_updates(self):
        """Simulate worker status updates."""
        while self._running:
            for worker in self._workers.values():
                # Randomly update status
                if random.random() < 0.1:
                    worker.status = random.choice(["idle", "idle", "idle", "busy"])
                
                # Update memory usage
                if worker.model_loaded:
                    base_memory = {
                        "mistral-7b": 8 * 1024,
                        "llama-13b": 12 * 1024,
                        "mixtral-8x7b": 16 * 1024,
                    }.get(worker.model_loaded, 10 * 1024)
                    
                    worker.gpu_memory_used = base_memory + random.randint(-500, 500)
                
                # Update queue size
                worker.queue_size = random.randint(0, 5) if worker.status == "busy" else 0
                
                # Update heartbeat
                worker.last_heartbeat = datetime.now(timezone.utc)
            
            await asyncio.sleep(5)

    def get_worker_status(self, worker_id: str) -> Optional[GPUWorker]:
        """Get status of a specific worker."""
        return self._workers.get(worker_id)

    def get_all_workers(self) -> List[GPUWorker]:
        """Get status of all workers."""
        return list(self._workers.values())

    def get_available_models(self) -> List[str]:
        """Get list of available models."""
        return list(set(
            w.model_loaded for w in self._workers.values()
            if w.model_loaded
        ))

    def get_stats(self) -> Dict:
        """Get GPU worker statistics."""
        workers = list(self._workers.values())
        total_memory = sum(w.gpu_memory_total for w in workers)
        used_memory = sum(w.gpu_memory_used for w in workers)
        
        return {
            "total_workers": len(workers),
            "idle_workers": sum(1 for w in workers if w.status == "idle"),
            "busy_workers": sum(1 for w in workers if w.status == "busy"),
            "error_workers": sum(1 for w in workers if w.status == "error"),
            "total_memory_mb": total_memory,
            "used_memory_mb": used_memory,
            "available_models": self.get_available_models(),
        }


# Global mock GPU worker service instance
mock_gpu_worker_service = MockGPUWorkerService()
