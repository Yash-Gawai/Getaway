"""A small file cache with a time-to-live, keyed by the request parameters.

Protects the SerpApi quota: the same destination and dates are searched once per TTL.
Swap for Redis or Postgres when the backend runs on more than one instance.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable


class FileCache:
    def __init__(self, directory: str | Path = ".cache", ttl_seconds: int = 6 * 3600):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl_seconds

    def _path(self, key: dict) -> Path:
        digest = hashlib.sha256(json.dumps(key, sort_keys=True, default=str).encode()).hexdigest()[:32]
        return self.dir / f"{digest}.json"

    def peek(self, key: dict) -> Any | None:
        """The cached value if it is still fresh, else None. Never produces."""
        path = self._path(key)
        if path.exists() and time.time() - path.stat().st_mtime < self.ttl:
            return json.loads(path.read_text(encoding="utf-8"))
        return None

    def get_or_set(self, key: dict, produce: Callable[[], Any]) -> Any:
        path = self._path(key)
        cached = self.peek(key)
        if cached is not None:
            return cached
        value = produce()
        path.write_text(json.dumps(value, default=str), encoding="utf-8")
        return value
