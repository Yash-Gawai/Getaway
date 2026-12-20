"""Request, provider and response models.

Every traveller group carries its own passport (and later its own origin and
budget), so mixed-passport groups (v1.1) and multi-origin meet-ups (v2) need no
rewrite. v1 accepts one origin and Indian passports only; see config.V1_PASSPORTS.
"""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, model_validator

VisaType = Literal["free", "on_arrival", "evisa", "visa_required"]
SeasonMode = Literal["best", "shoulder", "cheap_quiet"]
CheckStatus = Literal["pass", "fail", "unknown"]
Currency = Literal["INR", "USD"]


MAX_GROUP = 5
# MVP origins. Direct flights only from these airports.
Origin = Literal["BLR", "BOM", "HYD", "DEL"]
ORIGINS: dict[str, str] = {"BLR": "Bengaluru", "BOM": "Mumbai", "HYD": "Hyderabad", "DEL": "Delhi"}


class TravellerGroup(BaseModel):
    """Travellers who share a passport and its details. Send count=1 per person when details differ."""
    passport: str = Field(pattern=r"^[A-Z]{2}$", description="ISO 3166-1 alpha-2 code of the passport, e.g. IN, GB, US")
    count: int = Field(ge=1, le=MAX_GROUP)
    passport_expiry: date | None = Field(
        default=None, description="Earliest expiry in this group. Month-only input is sent as the 1st."
    )
    can_reenter_origin: bool = Field(
        default=True, description="For passports not of the origin country: multiple-entry visa, OCI or residence."
    )


class TripRequest(BaseModel):
    origin_airport: Origin = "HYD"
    origin_country: str = "IN"
    depart: date
    return_date: date
    budget: float = Field(gt=0, description="In `currency`")
    currency: Currency = "INR"
    budget_basis: Literal["each", "total"] = "each"
    travellers: list[TravellerGroup]
    mood: str = "any"
    season_mode: SeasonMode = "shoulder"
    checked_bag: bool = True
    min_hotel_rating: float = Field(default=4.0, ge=4.0, le=5.0)
    min_hotel_class: int = Field(default=0, ge=0, le=5)
    # Places the user never wants suggested again (kept on their device; sent with every search).
    been_to: list[str] = Field(default_factory=list, max_length=600, description="Place ids marked 'been there'.")
    not_interested: list[str] = Field(default_factory=list, max_length=600, description="Place ids marked 'not for me'.")
    # Results come 3 at a time; "show more" asks for the next page with offset 3, 6, ...
    offset: int = Field(default=0, ge=0, le=300)
    limit: int = Field(default=3, ge=1, le=3)
    today: date | None = Field(default=None, description="Override for tests; defaults to the server's date.")

    @model_validator(mode="after")
    def _check(self) -> "TripRequest":
        if self.return_date <= self.depart:
            raise ValueError("return_date must be after depart")
        if not self.travellers:
            raise ValueError("at least one traveller group is required")
        if self.people > MAX_GROUP:
            raise ValueError(f"groups are limited to {MAX_GROUP} travellers")
        return self

    @property
    def people(self) -> int:
        return sum(g.count for g in self.travellers)

    @property
    def nights(self) -> int:
        return (self.return_date - self.depart).days

    def budget_each_inr(self, usd_inr: float) -> float:
        amount = self.budget * (usd_inr if self.currency == "USD" else 1)
        return amount if self.budget_basis == "each" else amount / self.people


# ---------- provider results ----------

class FareOffer(BaseModel):
    price_inr: int = Field(description="Return fare per person")
    stops: int
    via: list[str] = Field(default_factory=list, description="Layover airport codes")
    single_ticket: bool = True
    duration_min: int | None = None
    airline: str | None = None
    bag_included: bool | None = None
    bag_fee_inr: int | None = Field(default=None, description="Verified 15 kg bag charge per person, return")
    seen_at: datetime
    link: str | None = None


class HotelOffer(BaseModel):
    name: str
    total_inr: int = Field(description="Total for the stay, one room")
    rating: float | None = None
    reviews: int | None = None
    hotel_class: int | None = None
    link: str | None = None
    seen_at: datetime


# ---------- response ----------

class Check(BaseModel):
    name: str
    status: CheckStatus
    reason: str
    detail: dict = Field(default_factory=dict)


class CostLine(BaseModel):
    label: str
    low: float
    high: float
    source: str


class HotelPick(BaseModel):
    name: str
    total: float = Field(description="One room for the stay, in the response currency")
    rating: float
    reviews: int
    hotel_class: int | None


class Trip(BaseModel):
    destination_id: str
    name: str
    country: str
    airport: str = ""
    visa_badge: str
    season: str
    reason: str
    fare: FareOffer = Field(description="Provider record, always INR")
    fare_price: float = Field(description="Return fare per person, in the response currency")
    cost_each_low: float
    cost_each_high: float
    budget_status: Literal["within", "close"]
    cost_lines: list[CostLine]
    hotels: list[HotelPick]
    checks: list[Check]


class Exclusion(BaseModel):
    destination_id: str
    name: str
    check: str
    reason: str


class Fx(BaseModel):
    usd_inr: float
    as_of: date
    source: str


class SearchResponse(BaseModel):
    currency: Currency = "INR"
    fx: Fx | None = None
    trips: list[Trip]
    exclusions: list[Exclusion]
    checked_at: datetime
    notes: list[str] = Field(default_factory=list)
    total_fits: int = 0
    has_more: bool = False
    next_offset: int | None = None
    # Search budgeting (P0-1). Places are priced a batch at a time in pre-rank order, so
    # total_fits counts the trips found so far; it can grow as "show more" prices more places.
    searches_spent: int = Field(default=0, description="Paid searches this request made; cache hits are free")
    unpriced: int = Field(default=0, description="Places that passed the free checks but aren't priced yet")
    stopped_by: Literal["request_cap", "monthly_cap"] | None = Field(
        default=None, description="Set when a search limit stopped pricing before enough trips were found")
