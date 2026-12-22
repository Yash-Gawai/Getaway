"""Search budgeting: how many paid searches one request, and one month, may spend.

The SerpApi free tier is 250 searches a month and each place priced costs 2 (fares, hotels).
Only real fetches count; a cache hit is free. Both limits are checked *before* a fetch, so
a request can never spend past them. Hitting a limit raises QuotaExhausted; the engine then
stops pricing and says so in a note. It never turns a half-priced place into a pass.
"""
from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

PRICE_BATCH = 6                 # places priced together, in pre-rank order ("top K")
MAX_SEARCHES_PER_REQUEST = 12   # one fresh batch: 6 places x (fares + hotels)
MONTHLY_LIMIT = 250             # SerpApi free tier; override with SERPAPI_MONTHLY_LIMIT

Scope = Literal["request", "month"]


class ProviderError(Exception):
    """A paid search failed (network, SerpApi error). Only that place goes unchecked."""


class QuotaExhausted(Exception):
    def __init__(self, scope: Scope):
        super().__init__(f"search {scope} limit reached")
        self.scope: Scope = scope


class SearchMeter:
    """Counts paid searches for one request."""

    def __init__(self, cap: int = MAX_SEARCHES_PER_REQUEST):
        self.cap = cap
        self.spent = 0

    @property
    def remaining(self) -> int:
        return max(self.cap - self.spent, 0)

    def ensure(self) -> None:
        if self.spent >= self.cap:
            raise QuotaExhausted("request")

    def charge(self) -> None:
        self.ensure()
        self.spent += 1


class MonthlyCounter:
    """Paid searches per calendar month (UTC), kept in a small JSON file next to the cache.

    One process at a time (like FileCache). Swap for Redis or Postgres with the cache.
    """

    def __init__(self, path: str | Path = ".cache/usage.json", limit: int | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.limit = limit if limit is not None else int(os.environ.get("SERPAPI_MONTHLY_LIMIT", MONTHLY_LIMIT))
        self._lock = threading.Lock()

    @staticmethod
    def _month(now: datetime | None) -> str:
        return (now or datetime.now(timezone.utc)).strftime("%Y-%m")

    def _read(self) -> dict[str, int]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def used(self, now: datetime | None = None) -> int:
        return self._read().get(self._month(now), 0)

    def ensure(self, now: datetime | None = None) -> None:
        if self.used(now) >= self.limit:
            raise QuotaExhausted("month")

    def charge(self, now: datetime | None = None) -> None:
        with self._lock:
            counts = self._read()
            month = self._month(now)
            if counts.get(month, 0) >= self.limit:
                raise QuotaExhausted("month")
            counts[month] = counts.get(month, 0) + 1
            self.path.write_text(json.dumps(counts, indent=1, sort_keys=True), encoding="utf-8")
