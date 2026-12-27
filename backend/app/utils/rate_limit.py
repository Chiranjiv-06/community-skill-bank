"""
app/utils/rate_limit.py

Thread-safe in-memory sliding-window rate limiter for sensitive authentication
and recovery endpoints.
"""

import os
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import HTTPException, Request, status


class SlidingWindowRateLimiter:
    """Thread-safe sliding-window rate limiter keyed by (scope, client_ip)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def reset(self) -> None:
        """Clear all tracked rate-limit buckets (used by isolated test fixtures)."""
        with self._lock:
            self._buckets.clear()

    def check_and_record(self, key: str, max_requests: int, window_seconds: int) -> None:
        if os.getenv("DISABLE_RATE_LIMIT", "").lower() == "true":
            return

        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= max_requests:
                retry_after = max(1, int(bucket[0] + window_seconds - now) + 1)
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many requests. Please wait before retrying.",
                    headers={"Retry-After": str(retry_after)},
                )

            bucket.append(now)


rate_limiter = SlidingWindowRateLimiter()


def rate_limit(scope: str, max_requests: int, window_seconds: int):
    """FastAPI dependency factory enforcing per-IP sliding-window limits."""
    def _dependency(request: Request) -> None:
        client_ip = "unknown"
        if request.client and request.client.host:
            client_ip = request.client.host
        key = f"{scope}:{client_ip}"
        rate_limiter.check_and_record(key, max_requests=max_requests, window_seconds=window_seconds)

    return _dependency
