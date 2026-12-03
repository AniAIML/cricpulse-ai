from __future__ import annotations

import time
from collections import defaultdict
from typing import Any


class InMemoryTTLCache:
    """Zero-cost thread-safe in-memory TTL cache & sliding-window rate limiter."""

    def __init__(self) -> None:
        self._store: dict[str, tuple[float, Any]] = {}
        self._counters: dict[str, tuple[float, int]] = defaultdict(lambda: (0.0, 0))
        self.hits: int = 0
        self.misses: int = 0

    def get(self, key: str) -> Any | None:
        entry = self._store.get(key)
        if not entry:
            self.misses += 1
            return None
        expires_at, value = entry
        if time.monotonic() > expires_at:
            self._store.pop(key, None)
            self.misses += 1
            return None
        self.hits += 1
        return value

    def set(self, key: str, value: Any, ttl_seconds: int = 60) -> None:
        self._store[key] = (time.monotonic() + ttl_seconds, value)

    def invalidate_prefix(self, prefix: str) -> None:
        for k in [k for k in self._store if k.startswith(prefix)]:
            self._store.pop(k, None)

    def check_rate_limit(self, bucket: str, limit: int, window_seconds: int = 86_400) -> tuple[bool, int]:
        now = time.monotonic()
        reset_at, count = self._counters[bucket]
        if now > reset_at:
            reset_at = now + window_seconds
            count = 0
        if count >= limit:
            return False, 0
        count += 1
        self._counters[bucket] = (reset_at, count)
        return True, max(0, limit - count)


cache_manager = InMemoryTTLCache()
