"""The search: hard filters, then cost, then ranking. Deterministic end to end.

Checks run cheapest first so paid searches are spent only on destinations still in:
re-entry, direct route, entry rules, passport validity, season (tables) -> fares (search) -> hotels (search) -> budget.
MVP: direct flights only, from BLR, BOM, HYD or DEL. Connections are out until transit rules are verified.
Each excluded destination gets one primary reason: the first check it failed.
"""
from __future__ import annotations

from datetime import date, datetime, timezone

from app.data_loader import Data
from app.engine import checks as C
from app.models import Check, CostLine, Exclusion, Fx, SearchResponse, Trip, TripRequest
from app.providers.base import FareProvider, HotelProvider

SEASON_ORDER = {
    "best": {"peak": 0, "shoulder": 1, "low": 2},
    "shoulder": {"shoulder": 0, "peak": 1, "low": 2},
    "cheap_quiet": {"low": 0, "shoulder": 1, "peak": 2},
}
VISA_RANK = {"free": 0, "on_arrival": 1, "evisa": 2}
VISA_WORD = {"free": "Visa-free", "on_arrival": "Visa on arrival", "evisa": "e-Visa"}


def _visa_badge(entry: list[tuple[int, Check]], people: int) -> tuple[str, int, int]:
    """Group badge = worst case across passports. Returns badge, min fee, max fee."""
    worst = max((c.detail["type"] for _, c in entry), key=lambda t: VISA_RANK[t])
    n = sum(count for count, c in entry if c.detail["type"] == worst)
    fees = [c.detail.get("fee_inr") or 0 for _, c in entry]
    if worst == "free":
        badge = "Visa-free" if len(entry) == 1 else "Visa-free for all"
    else:
        badge = VISA_WORD[worst] + (" for all" if n == people else f" for {n} of {people}")
        if worst == "evisa":
            apply_by = min(c.detail["apply_by"] for _, c in entry if c.detail["type"] == "evisa")
            ab = date.fromisoformat(apply_by)
            badge += f" · apply by {ab.day} {ab:%b}"
    return badge, min(fees), max(fees)


def _one_per_country(trips: list[Trip], data: Data) -> list[Trip]:
    """Three cards should be three real choices: one place per country first, repeats only fill empty slots."""
    country = {d["id"]: d["country"] for d in data.destinations}
    seen: set[str] = set()
    first, rest = [], []
    for t in trips:
        c = country.get(t.destination_id, t.destination_id)
        (rest if c in seen else first).append(t)
        seen.add(c)
    return first + rest


def search(req: TripRequest, data: Data, fares: FareProvider, hotels: HotelProvider, now: datetime | None = None) -> SearchResponse:
    now = now or datetime.now(timezone.utc)
    today = req.today or now.date()
    trips: list[tuple[tuple, Trip]] = []
    out: list[Exclusion] = []
    notes: list[str] = []

    rate = float(data.fx["usd_inr"])
    budget = req.budget_each_inr(rate)
    fx = Fx(usd_inr=rate, as_of=data.fx["as_of"], source=data.fx["source"])

    def show(inr: float) -> float:
        """INR internally; the response uses the request's currency."""
        return round(inr) if req.currency == "INR" else round(inr / rate)

    def money(inr: float) -> str:
        return f"₹{show(inr):,.0f}" if req.currency == "INR" else f"${show(inr):,.0f}"

    reentry = C.check_reentry(req)
    if reentry.status != "pass":
        return SearchResponse(currency=req.currency, fx=fx, trips=[], exclusions=[], checked_at=now, notes=[reentry.reason])


    been, skip = set(req.been_to), set(req.not_interested)
    for d in data.destinations:
        if req.mood != "any" and req.mood not in d["moods"]:
            continue

        def exclude(check: Check) -> None:
            out.append(Exclusion(destination_id=d["id"], name=d["name"], check=check.name, reason=check.reason))

        # 0. hidden by the user: skipped before any check, so no search is ever spent on it
        if d["id"] in been or d["id"] in skip:
            exclude(Check(name="hidden", status="fail",
                          reason="You marked this as been there." if d["id"] in been else "You asked us not to suggest this."))
            continue

        # 1. direct route from the origin (table, free; the most common reason a place drops out)
        route, airport = C.check_direct_route(data.routes, req.origin_airport, d, req.depart)
        if route.status != "pass":
            exclude(route)
            continue
        # 2. entry rule per passport group
        entry = [(g.count, C.check_entry(data.visa_rules, g.passport, d["country"], req, today)) for g in req.travellers]
        bad = next((c for _, c in entry if c.status != "pass"), None)
        if bad:
            exclude(bad)
            continue
        # 3. passport validity per group
        pp = [C.check_passport_validity(data.passport_rules, d["country"], g.passport_expiry, req) for g in req.travellers]
        bad = next((c for c in pp if c.status != "pass"), None)
        if bad:
            exclude(bad)
            continue
        # 4. season
        season_check, season = C.check_season(data.seasons, d["id"], req)
        if season_check.status != "pass":
            exclude(season_check)
            continue
        lc = data.local_costs["costs"].get(d["id"])
        if lc is None:
            exclude(Check(name="costs", status="unknown", reason="No local cost data yet."))
            continue
        # 5. fares (search): nonstop only in the MVP
        offers = sorted((f for f in fares.search(req.origin_airport, airport, req.depart, req.return_date, req.people) if f.stops == 0),
                        key=lambda f: f.price_inr)
        if not offers:
            exclude(Check(name="fares", status="fail", reason="No nonstop fares found for these dates."))
            continue
        fare = offers[0]
        # 6. hotels (search)
        rooms = C.rooms_needed(req.people)
        picks = C.qualifying_hotels(hotels.search(d["hotel_query"], req.depart, req.return_date, adults=req.people, rooms=rooms,
                                                  min_rating=req.min_hotel_rating), req)
        hotel_check = C.check_hotels(picks, req)
        if hotel_check.status != "pass":
            exclude(hotel_check)
            continue
        # 7. cost and budget
        badge, fee_lo, fee_hi = _visa_badge(entry, req.people)
        stay_lo, stay_hi = C.hotel_share_range(picks, req)
        if not req.checked_bag or fare.bag_included:
            bag, bag_src = 0, "included" if req.checked_bag else "not added"
        elif fare.bag_fee_inr is not None:
            bag, bag_src = fare.bag_fee_inr, "airline"
        else:
            bag, bag_src = lc["bag_estimate_inr"], "estimate"
        daily = lc["daily_inr"] * req.nights
        forex_hi = round(daily * data.local_costs["forex_markup_max"] / 100) * 100
        lines = [
            CostLine(label="Return flight", low=fare.price_inr, high=fare.price_inr, source=f"cached fare, seen {fare.seen_at:%Y-%m-%d %H:%M} UTC"),
            CostLine(label="Checked bag, 15 kg", low=bag, high=bag, source=bag_src),
            CostLine(label=f"Hotel share, {req.nights} nights", low=stay_lo, high=stay_hi, source=f"{len(picks)} qualifying hotels, {rooms} room(s)"),
            CostLine(label="Daily spend", low=daily, high=daily, source="estimate"),
            CostLine(label="Visa fee", low=fee_lo, high=fee_hi, source="official fee" if fee_hi else "none"),
            CostLine(label="Airport transfers", low=lc["transfers_inr"], high=lc["transfers_inr"], source="estimate"),
            CostLine(label="Travel insurance", low=lc["insurance_inr"], high=lc["insurance_inr"], source="optional, estimate"),
            CostLine(label="Card forex markup", low=0, high=forex_hi, source="depends on card"),
        ]
        lo, hi = sum(l.low for l in lines), sum(l.high for l in lines)
        if hi <= budget:
            status = "within"
        elif (lo + hi) / 2 <= budget:
            status = "close"
        else:
            exclude(Check(name="budget", status="fail", reason=f"Up to {money(hi)} each, over the {money(budget)} budget."))
            continue

        reason = f"{season.capitalize()} season; {badge[0].lower() + badge[1:]}."
        shown_lines = [CostLine(label=l.label, low=show(l.low), high=show(l.high), source=l.source) for l in lines]
        shown_hotels = [h.model_copy(update={"total": show(h.total)}) for h in picks[:5]]
        trip = Trip(destination_id=d["id"], name=d["name"], country=d["country_name"], visa_badge=badge, season=season, reason=reason,
                    fare=fare, fare_price=show(fare.price_inr), cost_each_low=show(lo), cost_each_high=show(hi), budget_status=status,
                    cost_lines=shown_lines, hotels=shown_hotels,
                    checks=[c for _, c in entry] + pp + [reentry, season_check, route, hotel_check])
        key = (0 if status == "within" else 1, SEASON_ORDER[req.season_mode].get(season, 3), hi)  # ranks on INR
        trips.append((key, trip))

    trips.sort(key=lambda kt: kt[0])
    within = _one_per_country([t for _, t in trips if t.budget_status == "within"], data)
    # Everything that passes, best first: within budget (one per country before repeats), then close to budget.
    ranked = within + [t for _, t in trips if t.budget_status == "close"]
    chosen = ranked[req.offset:req.offset + req.limit]
    nxt = req.offset + len(chosen)
    if req.offset == 0 and len(chosen) < 3:
        notes.append(f"{len(chosen)} trip{'s' if len(chosen) != 1 else ''} passed every check. We don't fill empty slots.")
    return SearchResponse(currency=req.currency, fx=fx, trips=chosen, exclusions=out, checked_at=now, notes=notes,
                          total_fits=len(ranked), has_more=nxt < len(ranked), next_offset=nxt if nxt < len(ranked) else None)
