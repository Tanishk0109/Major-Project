import hashlib
import os
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Dict, Optional


TTL_MINUTES = float(os.getenv("RESUME_CACHE_TTL_MINUTES", "15"))
MAX_ENTRIES = int(os.getenv("RESUME_CACHE_MAX_ENTRIES", "100"))


@dataclass
class CacheEntry:
    value: Dict[str, Any]
    expires_at: float


class TTLCache:
    """Small in-process LRU cache with expiry. Nothing is written to disk."""

    def __init__(self, ttl_seconds: float, max_entries: int):
        self._ttl_seconds = ttl_seconds
        self._max_entries = max_entries
        self._data: OrderedDict[str, CacheEntry] = OrderedDict()
        self._lock = threading.Lock()

    def _prune_locked(self) -> None:
        now = time.monotonic()

        expired = [
            key for key, entry in self._data.items()
            if entry.expires_at <= now
        ]
        for key in expired:
            self._data.pop(key, None)

        while len(self._data) > self._max_entries:
            self._data.popitem(last=False)

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        with self._lock:
            self._prune_locked()
            entry = self._data.get(key)
            if entry is None:
                return None
            self._data.move_to_end(key)
            return entry.value

    def set(self, key: str, value: Dict[str, Any]) -> None:
        with self._lock:
            self._prune_locked()
            self._data[key] = CacheEntry(
                value=value,
                expires_at=time.monotonic() + self._ttl_seconds,
            )
            self._data.move_to_end(key)
            self._prune_locked()

    def delete(self, key: str) -> None:
        with self._lock:
            self._data.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._data.clear()

    def stats(self) -> Dict[str, int]:
        with self._lock:
            self._prune_locked()
            return {"entries": len(self._data), "max_entries": self._max_entries}


def make_cache_key(user_id: str, url: str) -> str:
    """Cache keys are scoped per user and safe to expose as preview tokens."""

    return hashlib.sha256(f"{user_id}:{url}".encode("utf-8")).hexdigest()


cache = TTLCache(ttl_seconds=TTL_MINUTES * 60, max_entries=MAX_ENTRIES)
