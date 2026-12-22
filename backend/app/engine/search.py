"""The search: hard filters, then cost, then ranking. Deterministic end to end.

Checks run cheapest first so paid searches are spent only on destinations still in:
re-entry, direct route, entry rules, passport validity, season (tables) -> fares (search) -> hotels (search) -> budget.
MVP: direct flights only, from BLR, BOM, HYD or DEL. Connections are out until transit rules are verified.
Each excluded destination gets one primary reason: the first check it failed.

Search budgeting (P0-1). Places that pass the free checks are pre-ranked on static data
(season, local costs, a rough fare by distance) and priced PRICE_BATCH at a time, in that
order, only until the requested page is filled. Each batch is ranked on its real prices and
appended after the batches before it, so a later page never reorders an earlier one, and a
"show more" request re-prices earlier batches from the cache for free. A batch cut short by
a search limit is not shown at all: no partial passes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timezone

from app.budget import PRICE_BATCH, ProviderError, QuotaExhausted, SearchMeter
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

# Rough return fare per person by great-circle distance. Used ONLY to choose which places to
# price first; never shown, never used for eligibility or the budget check. Deliberately static
# (not the cached fare), so every page of the same search prices the same batches in the same order.
EST_FARE_BASE_INR = 4000
EST_FARE_PER_KM_INR = 4.5  # each way


@dataclass
class Candidate:
    """A place that passed every free check and is waiting to be priced."""
    d: dict
    airport: str
    route: Check
    entry: list[tuple[int, Check]]
    pp: list[Check]
    season_check: Check
    season: str
    lc: dict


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


def _one_per_country(trips: list[Trip], data: Data, seen: set[str] | None = None) -> list[Trip]:
    """Three cards should be three real choices: one place per country first, repeats only fill empty slots.

    `seen` carries the countries already placed by earlier batches (and is updated), so a batch's
    repeats of those countries go after its new countries."""
    country = {d["id"]: d["country"] for d in data.destinations}
    seen = set() if seen is None else seen
    first, rest = [], []
    for t in trips:
        c = country.get(t.destination_id, t.destination_id)
        (rest if c in seen else first).append(t)
        seen.add(c)
    return first + rest


def _km(a: list[float], b: list[float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def estimate_fare_inr(data: Data, origin: str, airport: str) -> float | None:
    """Rough return fare for pre-ranking, or None when either airport has no coordinates."""
    a, b = data.airports.get(origin), data.airports.get(airport)
    if not a or not b:
        return None
    return EST_FARE_BASE_INR + 2 * EST_FARE_PER_KM_INR * _km(a, b)


def pre_rank(cands: list[Candidate], req: TripRequest, data: Data, budget: float) -> list[Candidate]:
    """Order candidates by what the final ranking is likely to say, using free, static data only:
    estimated within budget first, then season fit, then estimated upper cost. Places without
    coordinates go last. Ties break on the place id, so the order is deterministic."""
    def key(c: Candidate) -> tuple:
        season_rank = SEASON_ORDER[req.season_mode].get(c.season, 3)
        fare = estimate_fare_inr(data, req.origin_airport, c.airport)
        if fare is None:
            return (2, season_rank, 0.0, c.d["id"])
        local = c.lc["daily_inr"] * req.nights + c.lc["transfers_inr"] + c.lc["insurance_inr"]
        local += c.lc["bag_estimate_inr"] if req.checked_bag else 0
        hi = fare + local  # hotels unknown until searched; left out rather than guessed
        return (0 if hi <= budget else 1, season_rank, hi, c.d["id"])
    return sorted(cands, key=key)


def search(req: TripRequest, data: Data, fares: FareProvider, hotels: HotelProvider, now: datetime | None = None,
           meter: SearchMeter | None = None) -> SearchResponse:
    now = now or datetime.now(timezone.utc)
    today = req.today or now.date()
    meter = meter or SearchMeter()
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

    def exclude(d: dict, check: Check) -> None:
        out.append(Exclusion(destination_id=d["id"], name=d["name"], check=check.name, reason=check.reason))

    reentry = C.check_reentry(req)
    if reentry.status != "pass":
        return SearchResponse(currency=req.currency, fx=fx, trips=[], exclusions=[], checked_at=now, notes=[reentry.reason])

    # ---------- free checks (tables): no search is spent here ----------
    cands: list[Candidate] = []
    been, skip = set(req.been_to), set(req.not_interested)
    for d in data.destinations:
        if req.mood != "any" and req.mood not in d["moods"]:
            continue
        # 0. hidden by the user: skipped before any check, so no search is ever spent on it
        if d["id"] in been or d["id"] in skip:
            exclude(d, Check(name="hidden", status="fail",
                             reason="You marked this as been there." if d["id"] in been else "You asked us not to suggest this."))
            continue
        # 1. direct route from the origin (table, free; the most common reason a place drops out)
        route, airport = C.check_direct_route(data.routes, req.origin_airport, d, req.depart)
        if route.status != "pass":
            exclude(d, route)
            continue
        # 2. entry rule per passport group
        entry = [(g.count, C.check_entry(data.visa_rules, g.passport, d["country"], req, today)) for g in req.travellers]
        bad = next((c for _, c in entry if c.status != "pass"), None)
        if bad:
            exclude(d, bad)
            continue
        # 3. passport validity per group
        pp = [C.check_passport_validity(data.passport_rules, d["country"], g.passport_expiry, req) for g in req.travellers]
        bad = next((c for c in pp if c.status != "pass"), None)
        if bad:
            exclude(d, bad)
            continue
        # 4. season
        season_check, season = C.check_season(data.seasons, d["id"], req)
        if season_check.status != "pass":
            exclude(d, season_check)
            continue
        lc = data.local_costs["costs"].get(d["id"])
        if lc is None:
            exclude(d, Check(name="costs", status="unknown", reason="No local cost data yet."))
            continue
        cands.append(Candidate(d, airport, route, entry, pp, season_check, season, lc))

    # ---------- paid checks, a batch at a time ----------
    def price(c: Candidate) -> tuple[tuple, Trip] | Check:
        """Fares, hotels and budget for one place: a ranked trip, or the check it failed.
        Raises QuotaExhausted (from a provider) when a search limit is reached."""
        d = c.d
        # 5. fares (search): nonstop only in the MVP (asked of the provider, and checked again here)
        offers = sorted((f for f in fares.search(req.origin_airport, c.airport, req.depart, req.return_date, req.people, meter=meter)
                         if f.stops == 0), key=lambda f: f.price_inr)
        if not offers:
            return Check(name="fares", status="fail", reason="No nonstop fares found for these dates.")
        fare = offers[0]
        # 6. hotels (search)
        rooms = C.rooms_needed(req.people)
        picks = C.qualifying_hotels(hotels.search(d["hotel_query"], req.depart, req.return_date, adults=req.people, rooms=rooms,
                                                  min_rating=req.min_hotel_rating, meter=meter), req)
        hotel_check = C.check_hotels(picks, req)
        if hotel_check.status != "pass":
            return hotel_check
        # 7. cost and budget
        lc = c.lc
        badge, fee_lo, fee_hi = _visa_badge(c.entry, req.people)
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
            return Check(name="budget", status="fail", reason=f"Up to {money(hi)} each, over the {money(budget)} budget.")

        reason = f"{c.season.capitalize()} season; {badge[0].lower() + badge[1:]}."
        shown_lines = [CostLine(label=l.label, low=show(l.low), high=show(l.high), source=l.source) for l in lines]
        shown_hotels = [h.model_copy(update={"total": show(h.total)}) for h in picks[:5]]
        trip = Trip(destination_id=d["id"], name=d["name"], country=d["country_name"], airport=d.get("airport", ""), visa_badge=badge, season=c.season, reason=reason,
                    fare=fare, fare_price=show(fare.price_inr), cost_each_low=show(lo), cost_each_high=show(hi), budget_status=status,
                    cost_lines=shown_lines, hotels=shown_hotels,
                    checks=[ch for _, ch in c.entry] + c.pp + [reentry, c.season_check, c.route, hotel_check])
        key = (0 if status == "within" else 1, SEASON_ORDER[req.season_mode].get(c.season, 3), hi, d["id"])  # ranks on INR
        return key, trip

    ordered = pre_rank(cands, req, data, budget)
    batches = [ordered[i:i + PRICE_BATCH] for i in range(0, len(ordered), PRICE_BATCH)]
    need = req.offset + req.limit
    within: list[Trip] = []
    close: list[tuple[tuple, Trip]] = []
    countries: set[str] = set()
    committed = settled = 0
    stopped: str | None = None
    for batch in batches:
        if len(within) >= need:
            break  # enough for this page: leave the rest unpriced (and unspent)
        results: list[tuple[tuple, Trip]] = []
        try:
            for c in batch:
                try:
                    r = price(c)
                except ProviderError:  # unknown counts as fail, but one dropped search mustn't sink the rest
                    r = Check(name="fares", status="unknown", reason="The price search failed. Try again in a minute.")
                if isinstance(r, Check):
                    exclude(c.d, r)  # a real failure on real data: reported even if the batch is cut short
                    settled += 1
                else:
                    results.append(r)
        except QuotaExhausted as q:
            stopped = "request_cap" if q.scope == "request" else "monthly_cap"
            break  # this batch's passing places are withheld: never a partial pass
        committed += 1
        settled += len(results)
        results.sort(key=lambda kt: kt[0])
        within += _one_per_country([t for k, t in results if t.budget_status == "within"], data, countries)
        close += [(k, t) for k, t in results if t.budget_status == "close"]

    exhausted = committed == len(batches)
    # Close-to-budget trips come after every within-budget trip, so they wait until every place is priced.
    ranked = within + ([t for _, t in sorted(close, key=lambda kt: kt[0])] if exhausted else [])
    unpriced = len(cands) - settled
    chosen = ranked[req.offset:req.offset + req.limit]
    nxt = req.offset + len(chosen)
    has_more = nxt < len(ranked) or (unpriced > 0 and stopped != "monthly_cap")

    if req.offset == 0 and len(chosen) < 3:
        notes.append(f"{len(chosen)} trip{'s' if len(chosen) != 1 else ''} passed every check. We don't fill empty slots.")
    if stopped == "request_cap":
        notes.append(f"To save searches, we stopped pricing for now. {unpriced} more place{'s' if unpriced != 1 else ''} "
                     f"passed the free checks and {'aren' if unpriced != 1 else 'isn'}'t priced yet; Show 3 more prices the next ones.")
    elif stopped == "monthly_cap":
        notes.append(f"This month's search allowance is used up, so {unpriced} place{'s' if unpriced != 1 else ''} that passed "
                     f"the free checks couldn't be priced. We only show trips that passed every check.")
    return SearchResponse(currency=req.currency, fx=fx, trips=chosen, exclusions=out, checked_at=now, notes=notes,
                          total_fits=len(ranked), has_more=has_more, next_offset=nxt if has_more else None,
                          searches_spent=meter.spent, unpriced=unpriced, stopped_by=stopped)
