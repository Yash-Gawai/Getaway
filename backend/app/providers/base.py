"""Provider interfaces. The search depends on these, never on a vendor directly,
so SerpApi, Travelpayouts or a test double can be swapped in.

`meter` counts paid searches for the request. A provider charges it once per real
fetch (not for cache hits) and lets QuotaExhausted propagate to the engine."""
from __future__ import annotations

from datetime import date
from typing import Protocol

from app.budget import SearchMeter
from app.models import FareOffer, HotelOffer


class FareProvider(Protocol):
    def search(self, origin: str, destination: str, depart: date, return_date: date, adults: int,
               meter: SearchMeter | None = None) -> list[FareOffer]: ...


class HotelProvider(Protocol):
    def search(self, query: str, check_in: date, check_out: date, adults: int, rooms: int, min_rating: float,
               meter: SearchMeter | None = None) -> list[HotelOffer]: ...
