"""SerpApi providers: Google Flights for fares, Google Hotels for hotels.

Field names follow SerpApi's documentation as of Dec 2026. The data spike
(scripts/spike.py) exists to confirm them against live responses before we rely
on them: especially round-trip pricing, layover codes, bag information and hotel class.
"""
from __future__ import annotations

import os
from datetime import date, datetime, timezone

import httpx

from app.cache import FileCache
from app.models import FareOffer, HotelOffer

ENDPOINT = "https://serpapi.com/search.json"
RATING_FILTER = {4.0: 8, 4.5: 9}  # SerpApi google_hotels: 7 = 3.5+, 8 = 4.0+, 9 = 4.5+


class SerpApiClient:
    def __init__(self, api_key: str | None = None, cache: FileCache | None = None, timeout: float = 30.0):
        self.api_key = api_key or os.environ.get("SERPAPI_API_KEY")
        if not self.api_key:
            raise RuntimeError("Set SERPAPI_API_KEY (see .env.example).")
        self.cache = cache or FileCache()
        self.http = httpx.Client(timeout=timeout)

    def get(self, params: dict) -> dict:
        def fetch() -> dict:
            r = self.http.get(ENDPOINT, params={**params, "api_key": self.api_key})
            r.raise_for_status()
            body = r.json()
            body["_fetched_at"] = datetime.now(timezone.utc).isoformat()
            return body
        return self.cache.get_or_set(params, fetch)  # the key never includes the API key


class SerpApiFares:
    def __init__(self, client: SerpApiClient):
        self.client = client

    def search(self, origin: str, destination: str, depart: date, return_date: date, adults: int) -> list[FareOffer]:
        body = self.client.get({
            "engine": "google_flights", "departure_id": origin, "arrival_id": destination,
            "outbound_date": str(depart), "return_date": str(return_date), "type": 1,
            "adults": 1, "currency": "INR", "gl": "in", "hl": "en",  # priced per person
        })
        seen = datetime.fromisoformat(body["_fetched_at"])
        offers = []
        for option in body.get("best_flights", []) + body.get("other_flights", []):
            if "price" not in option:
                continue
            legs = option.get("flights", [])
            offers.append(FareOffer(
                price_inr=int(option["price"]),
                stops=max(len(legs) - 1, 0),
                via=[l.get("id") for l in option.get("layovers", []) if l.get("id")],
                single_ticket=True,  # Google Flights lists single-ticket itineraries; self-transfer flagged in spike if seen
                duration_min=option.get("total_duration"),
                airline=legs[0].get("airline") if legs else None,
                seen_at=seen,
            ))
        return offers


class SerpApiHotels:
    def __init__(self, client: SerpApiClient):
        self.client = client

    def search(self, query: str, check_in: date, check_out: date, adults: int, rooms: int, min_rating: float) -> list[HotelOffer]:
        # Price one room for 2 adults; the engine multiplies by rooms needed.
        params = {
            "engine": "google_hotels", "q": query, "check_in_date": str(check_in), "check_out_date": str(check_out),
            "adults": 2, "currency": "INR", "gl": "in", "hl": "en", "sort_by": 3,  # 3 = lowest price
        }
        if min_rating in RATING_FILTER:
            params["rating"] = RATING_FILTER[min_rating]
        body = self.client.get(params)
        seen = datetime.fromisoformat(body["_fetched_at"])
        offers = []
        for p in body.get("properties", []):
            total = (p.get("total_rate") or {}).get("extracted_lowest")
            if total is None:
                continue  # no price for these dates = not available
            offers.append(HotelOffer(
                name=p.get("name", "?"), total_inr=int(total), rating=p.get("overall_rating"), reviews=p.get("reviews"),
                hotel_class=p.get("extracted_hotel_class"), link=p.get("link"), seen_at=seen,
            ))
        return offers
