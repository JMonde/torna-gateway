"""Rate limiting service using token bucket algorithm."""

from datetime import datetime, timezone, timedelta
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, insert
import asyncio

from api.core.config import settings
from api.core.exceptions import RateLimitException
from api.models.api_key import APIKey


class TokenBucket:
    """Token bucket rate limiter."""

    def __init__(self):
        # In-memory storage for rate limits (use Redis in production)
        self._buckets: Dict[str, Dict] = {}
        self._lock = asyncio.Lock()

    async def check_rate_limit(
        self,
        api_key_id: str,
        per_minute: int,
        per_day: int,
    ) -> tuple[bool, int]:
        """Check if request is within rate limits.
        
        Returns:
            Tuple of (allowed, retry_after_seconds)
        """
        async with self._lock:
            now = datetime.now(timezone.utc)
            minute_key = f"{api_key_id}:minute:{now.strftime('%Y-%m-%d-%H-%M')}"
            day_key = f"{api_key_id}:day:{now.strftime('%Y-%m-%d')}"
            
            # Initialize buckets if not exist
            if minute_key not in self._buckets:
                self._buckets[minute_key] = {
                    "count": 0,
                    "reset": (now + timedelta(minutes=1)).timestamp(),
                }
            if day_key not in self._buckets:
                self._buckets[day_key] = {
                    "count": 0,
                    "reset": (now + timedelta(days=1)).timestamp(),
                }
            
            # Check minute limit
            minute_bucket = self._buckets[minute_key]
            if minute_bucket["count"] >= per_minute:
                retry_after = int(minute_bucket["reset"] - now.timestamp())
                return False, max(1, retry_after)
            
            # Check day limit
            day_bucket = self._buckets[day_key]
            if day_bucket["count"] >= per_day:
                retry_after = int(day_bucket["reset"] - now.timestamp())
                return False, max(1, retry_after)
            
            # Increment counters
            minute_bucket["count"] += 1
            day_bucket["count"] += 1
            
            # Cleanup old buckets (simple approach - cleanup every 100 requests)
            if len(self._buckets) > 1000:
                await self._cleanup_old_buckets()
            
            return True, 0

    async def _cleanup_old_buckets(self):
        """Remove expired buckets."""
        now = datetime.now(timezone.utc).timestamp()
        expired_keys = [
            k for k, v in self._buckets.items()
            if v["reset"] < now
        ]
        for key in expired_keys:
            del self._buckets[key]


# Global rate limiter instance
rate_limiter = TokenBucket()


async def check_api_key_rate_limit(
    db: AsyncSession,
    api_key: APIKey,
) -> None:
    """Check rate limit for an API key.
    
    Raises:
        RateLimitException if limit exceeded
    """
    allowed, retry_after = await rate_limiter.check_rate_limit(
        str(api_key.id),
        api_key.rate_limit_per_minute or settings.RATE_LIMIT_PER_MINUTE,
        api_key.rate_limit_per_day or settings.RATE_LIMIT_PER_DAY,
    )
    
    if not allowed:
        raise RateLimitException(
            message="Rate limit exceeded. Please try again later.",
            retry_after=retry_after,
        )
