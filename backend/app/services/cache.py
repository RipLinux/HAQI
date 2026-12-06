"""Bounded thread-safe in-process caches for query embeddings, hybrid retrieval, and public answers."""

from __future__ import annotations

import threading
import time
from collections import OrderedDict
from typing import Any


class BoundedTTLCache:
    """Simple thread-safe LRU + TTL cache with hit/miss telemetry."""

    def __init__(self, maxsize: int = 256, ttl_seconds: float = 600.0) -> None:
        self._maxsize = max(1, int(maxsize))
        self._ttl = float(ttl_seconds)
        self._store: OrderedDict[str, tuple[float, Any]] = OrderedDict()
        self._lock = threading.Lock()
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Any | None:
        now = time.monotonic()
        with self._lock:
            entry = self._store.get(key)
            if entry is None:
                self.misses += 1
                return None
            expires_at, value = entry
            if now > expires_at:
                del self._store[key]
                self.misses += 1
                return None
            self._store.move_to_end(key)
            self.hits += 1
            return value

    def set(self, key: str, value: Any) -> None:
        expires_at = time.monotonic() + self._ttl
        with self._lock:
            self._store[key] = (expires_at, value)
            self._store.move_to_end(key)
            while len(self._store) > self._maxsize:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    def stats(self) -> dict[str, Any]:
        with self._lock:
            total = self.hits + self.misses
            return {
                "size": len(self._store),
                "hits": self.hits,
                "misses": self.misses,
                "hit_rate": round(self.hits / total, 4) if total else 0.0,
            }


# Shared bounded caches (public non-personalized data only!)
query_embedding_cache = BoundedTTLCache(maxsize=512, ttl_seconds=1800.0)
retrieval_cache = BoundedTTLCache(maxsize=256, ttl_seconds=300.0)
public_answer_cache = BoundedTTLCache(maxsize=256, ttl_seconds=600.0)
