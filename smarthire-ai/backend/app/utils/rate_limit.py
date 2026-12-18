"""Lightweight in-memory TTL cache and sliding-window rate limiter."""
from collections import defaultdict, deque
import time
from threading import Lock
from typing import Any, Optional


class TTLCache:
    def __init__(self, default_ttl: int = 600, max_items: int = 256):
        self.default_ttl = default_ttl
        self.max_items = max_items
        self._store: dict[str, tuple[float, Any]] = {}
        self._lock = Lock()

    def get(self, key: str) -> Optional[Any]:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if not entry:
                return None
            expires_at, value = entry
            if now > expires_at:
                del self._store[key]
                return None
            return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        now = time.monotonic()
        expires_at = now + (ttl if ttl is not None else self.default_ttl)
        with self._lock:
            if len(self._store) >= self.max_items:
                # Evict oldest item
                oldest_key = min(self._store, key=lambda k: self._store[k][0])
                del self._store[oldest_key]
            self._store[key] = (expires_at, value)


class SlidingWindowRateLimiter:
    def __init__(self, limit_per_minute: int = 120):
        self.limit = limit_per_minute
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def is_allowed(self, key: str) -> bool:
        now = time.monotonic()
        cutoff = now - 60.0
        with self._lock:
            q = self._buckets[key]
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True
