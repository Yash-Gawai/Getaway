"""Deterministic feasibility checks. No model calls here.

Each check returns a Check with status pass, fail or unknown. The search treats
unknown as fail: an uncertain fact never becomes a positive badge.
"""
from __future__ import annotations

from datetime import date, timedelta

from app.models import Check, FareOffer, HotelOffer, HotelPick, TripRequest

STALE_AFTER_DAYS = 90
VISA_BUFFER_WORKING_DAYS = 2
MIN_HOTEL_REVIEWS = 50
MIN_QUALIFYING_HOTELS = 3
PEOPLE_PER_ROOM = 2


# ---------- dates ----------

def subtract_working_days(d: date, n: int) -> date:
    """Step back n weekdays from d. Public holidays are not modelled yet (TODO per country)."""
    while n > 0:
        d -= timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def add_months(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 + months, 12)
    y += d.year
    m += 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(y, m, day)
        except ValueError:
            continue
    raise ValueError("unreachable")


def _d(value: str | None) -> date | None:
    return date.fromisoformat(value) if value else None


# ---------- entry rules ----------

def rule_in_force(rules: list[dict], passport: str, country: str, entry: date) -> dict | None:
    """The rule for this passport and country whose period covers the entry date."""
    candidates = rules.pair(passport, country) if hasattr(rules, "pair") else rules
    for r in candidates:
        if r["passport"] != passport or r["country"] != country:
            continue
        start, end = _d(r.get("valid_from")), _d(r.get("valid_until"))
        if (start is None or start <= entry) and (end is None or entry <= end):
            return r
    return None


def check_entry(rules: list[dict], passport: str, country: str, req: TripRequest, today: date) -> Check:
    r = rule_in_force(rules, passport, country, req.depart)
    if r is None:
        return Check(name="entry", status="unknown", reason=f"No entry rule on file for {passport} passports on {req.depart}.")
    verified = _d(r.get("last_verified"))
    if verified is None:
        return Check(name="entry", status="unknown", reason=f"Entry rule for {passport} passports is not verified yet.")
    if (today - verified).days > STALE_AFTER_DAYS:
        return Check(name="entry", status="unknown", reason=f"Entry rule last verified {verified}, over {STALE_AFTER_DAYS} days ago. Check before you plan.",
                     detail={"type": r["type"], "last_verified": str(verified)})
    detail = {"type": r["type"], "fee_inr": r.get("fee_inr"), "source_url": r.get("source_url"), "last_verified": str(verified),
              "valid_until": r.get("valid_until")}
    t = r["type"]
    if t == "visa_required":
        return Check(name="entry", status="fail", reason=f"{passport} passports need a visa for entry on {req.depart}.", detail=detail)
    if t == "evisa":
        days = r.get("processing_working_days_max")
        if days is None:
            return Check(name="entry", status="unknown", reason="e-Visa processing time unknown.", detail=detail)
        apply_by = subtract_working_days(req.depart, days + VISA_BUFFER_WORKING_DAYS)
        detail["apply_by"] = str(apply_by)
        if today > apply_by:
            return Check(name="entry", status="fail",
                         reason=f"e-Visa can take up to {days} working days; there isn't time before {req.depart}.", detail=detail)
        return Check(name="entry", status="pass", reason=f"e-Visa; apply by {apply_by}.", detail=detail)
    return Check(name="entry", status="pass", reason="Visa-free." if t == "free" else "Visa on arrival.", detail=detail)


def check_passport_validity(passport_rules: dict, country: str, group_expiry: date | None, req: TripRequest) -> Check:
    months = next((r["months_after_return"] for r in passport_rules.get("rules", []) if r["country"] == country),
                  passport_rules["default_months_after_return"])
    needed = add_months(req.return_date, months)
    if group_expiry is None:
        return Check(name="passport", status="unknown", reason="Passport expiry not given.", detail={"needed_until": str(needed)})
    if group_expiry < needed:
        return Check(name="passport", status="fail", reason=f"Passport must be valid until {needed}; earliest expiry is {group_expiry}.",
                     detail={"needed_until": str(needed)})
    return Check(name="passport", status="pass", reason=f"Valid until at least {needed}.", detail={"needed_until": str(needed)})


def check_reentry(req: TripRequest) -> Check:
    blocked = [g.passport for g in req.travellers if g.passport != req.origin_country and not g.can_reenter_origin]
    if blocked:
        return Check(name="reentry", status="fail",
                     reason=f"{', '.join(blocked)} passport holders may not be able to re-enter {req.origin_country} after the trip.")
    return Check(name="reentry", status="pass", reason="Everyone can return to the origin country.")


# ---------- route ----------

def check_direct_route(routes: dict, origin: str, place: dict, depart) -> tuple[Check, str | None]:
    """MVP: a place passes only if one of its airports has an active direct route from the origin
    on the departure date. Seasonal or unconfirmed routes count as unknown. Free: no search spent."""
    o = routes.get(origin)
    if not o:
        return Check(name="route", status="unknown", reason=f"No route data for {origin}."), None
    rows = [r for r in o["routes"] if r["iata"] in place["airports"]]
    if not rows:
        return Check(name="route", status="fail", reason=f"No direct flight from {o['name']}."), None
    dep = depart.isoformat()
    live = [r for r in rows if r["status"] == "active" and (not r.get("valid_from") or r["valid_from"] <= dep)]
    if live:
        r = live[0]
        return Check(name="route", status="pass", reason=f"Direct from {o['name']} ({', '.join(r['airlines'][:3])}).",
                     detail={"airport": r["iata"], "airlines": r["airlines"]}), r["iata"]
    later = [r for r in rows if r["status"] == "active" and r.get("valid_from")]
    if later:
        return Check(name="route", status="fail", reason=f"Direct flights from {o['name']} start on {later[0]['valid_from']}."), None
    return Check(name="route", status="unknown", reason=f"Direct flight from {o['name']} is {rows[0]['status']}; not verified for your dates."), None


def check_route(hubs: dict, fare: FareOffer, passports: list[str]) -> Check:
    if fare.stops == 0:
        return Check(name="route", status="pass", reason="Direct flight.")
    if not fare.single_ticket:
        return Check(name="route", status="fail", reason="Self-transfer connections are excluded in v1.")
    for hub in fare.via:
        h = hubs.get(hub)
        if not h or not h.get("last_verified"):
            return Check(name="route", status="unknown", reason=f"Transit at {hub} is not verified.")
        missing = [p for p in passports if p not in h.get("airside_transit_ok", [])]
        if missing:
            return Check(name="route", status="fail", reason=f"Transit at {hub} not verified for {', '.join(missing)} passports.")
    return Check(name="route", status="pass", reason=f"Single ticket via {', '.join(fare.via)}, transit verified.")


# ---------- season ----------

def check_season(seasons: dict, dest_id: str, req: TripRequest) -> tuple[Check, str]:
    month = seasons.get(dest_id, {}).get(str(req.depart.month))
    if not month:
        return Check(name="season", status="unknown", reason="No season data for this month."), "unknown"
    if month.get("hard_warning"):
        return Check(name="season", status="fail", reason=month["hard_warning"] + "."), month["season"]
    return Check(name="season", status="pass", reason=f"{month['season'].capitalize()} season."), month["season"]


# ---------- hotels ----------

def rooms_needed(people: int) -> int:
    return -(-people // PEOPLE_PER_ROOM)


def qualifying_hotels(offers: list[HotelOffer], req: TripRequest) -> list[HotelPick]:
    keep = [
        HotelPick(name=o.name, total=o.total_inr, rating=o.rating, reviews=o.reviews, hotel_class=o.hotel_class)
        for o in offers
        if o.total_inr and o.rating is not None and o.rating >= req.min_hotel_rating
        and (o.reviews or 0) >= MIN_HOTEL_REVIEWS
        and (req.min_hotel_class == 0 or (o.hotel_class or 0) >= req.min_hotel_class)
    ]
    return sorted(keep, key=lambda h: h.total)


def check_hotels(picks: list[HotelPick], req: TripRequest) -> Check:
    if len(picks) < MIN_QUALIFYING_HOTELS:
        cls = f", {req.min_hotel_class}★+" if req.min_hotel_class else ""
        return Check(name="hotels", status="fail",
                     reason=f"Only {len(picks)} hotel{'s' if len(picks) != 1 else ''} rated {req.min_hotel_rating:.1f}+{cls} with {MIN_HOTEL_REVIEWS}+ reviews free on these dates.")
    return Check(name="hotels", status="pass", reason=f"{len(picks)} hotels pass the quality bar.")


def hotel_share_range(picks: list[HotelPick], req: TripRequest) -> tuple[int, int]:
    rooms = rooms_needed(req.people)
    share = lambda total: round(total * rooms / req.people / 100) * 100
    return share(picks[0].total), share(picks[min(4, len(picks) - 1)].total)
