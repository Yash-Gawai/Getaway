"""Regression cases from PRD v2. These must always pass: a failure means the app
could show a trip someone can't take."""
from __future__ import annotations

from datetime import date, datetime, timezone

from app import data_loader
from app.data_loader import Data
from app.engine import checks as C
from app.engine.search import search
from app.models import FareOffer, HotelOffer, TravellerGroup, TripRequest

NOW = datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc)
TODAY = NOW.date()
VERIFIED = "2026-12-01"


def rule(passport, country, type_, **kw):
    return {"passport": passport, "country": country, "type": type_, "valid_from": kw.get("valid_from"), "valid_until": kw.get("valid_until"),
            "processing_working_days_max": kw.get("days", 0), "fee_inr": kw.get("fee", 0), "source_url": "https://example.gov",
            "last_verified": kw.get("verified", VERIFIED)}


def make_data(**override) -> Data:
    dests = [
        {"id": "dad", "name": "Da Nang", "country": "VN", "country_name": "Vietnam", "airport": "DAD", "airports": ["DAD"], "hotel_query": "Da Nang", "moods": ["beach"]},
        {"id": "hkt", "name": "Phuket", "country": "TH", "country_name": "Thailand", "airport": "HKT", "airports": ["HKT"], "hotel_query": "Phuket", "moods": ["beach"]},
        {"id": "lgk", "name": "Langkawi", "country": "MY", "country_name": "Malaysia", "airport": "LGK", "airports": ["LGK"], "hotel_query": "Langkawi", "moods": ["beach"]},
    ]
    rules = [
        rule("IN", "VN", "evisa", days=30, fee=2100), rule("GB", "VN", "free"), rule("SG", "VN", "free"),
        rule("IN", "TH", "free"), rule("GB", "TH", "free"), rule("SG", "TH", "free"),
        rule("IN", "MY", "free", valid_until="2026-12-31"), rule("IN", "MY", "visa_required", valid_from="2027-01-01"),
    ]
    seasons = {k: {str(m): {"season": "shoulder"} for m in range(1, 13)} for k in ("dad", "hkt", "lgk")}
    costs = {k: {"daily_inr": 2000, "transfers_inr": 1200, "insurance_inr": 600, "bag_estimate_inr": 3200} for k in ("dad", "hkt", "lgk")}
    d = Data(destinations=dests, visa_rules=rules, passport_rules={"default_months_after_return": 6, "rules": []}, seasons=seasons,
             hubs={"BKK": {"last_verified": VERIFIED, "airside_transit_ok": ["IN", "GB", "SG"]}},
             local_costs={"costs": costs, "forex_markup_max": 0.04},
             fx={"usd_inr": 90.0, "as_of": "2026-12-04", "source": "https://example.com/fx"},
             routes={"HYD": {"name": "Hyderabad", "routes": [
                 {"iata": c, "city": c, "airlines": ["Test Air"], "status": "active"} for c in ("DAD", "HKT", "LGK")]}})
    for k, v in override.items():
        setattr(d, k, v)
    return d


class Fares:
    """Test double. Behaves like a cached provider: the first call per key is a paid search
    (charged to the request's meter), repeats are free. `paid` lists every paid key."""

    def __init__(self, by_dest=None, default=None):
        self.by_dest = by_dest or {}
        self.default = default if default is not None else [FareOffer(price_inr=20000, stops=0, seen_at=NOW)]
        self.calls = 0
        self.paid: list[tuple] = []

    def search(self, origin, destination, depart, return_date, adults, meter=None):
        self.calls += 1
        key = (origin, destination, depart, return_date)
        if key not in self.paid:
            if meter is not None:
                meter.charge()
            self.paid.append(key)
        return self.by_dest.get(destination, self.default)


def hotel(total, rating=4.3, reviews=500, cls=3):
    return HotelOffer(name=f"H{total}", total_inr=total, rating=rating, reviews=reviews, hotel_class=cls, seen_at=NOW)


GOOD_HOTELS = [hotel(12000), hotel(12800), hotel(13400, 4.0, 95), hotel(15200, 4.5, 1500, 4), hotel(16000, 4.6, 2100, 4)]


class Hotels:
    def __init__(self, by_query=None, default=None):
        self.by_query = by_query or {}
        self.default = default if default is not None else GOOD_HOTELS
        self.calls = 0
        self.paid: list[tuple] = []

    def search(self, query, check_in, check_out, adults, rooms, min_rating, meter=None):
        self.calls += 1
        key = (query, check_in, check_out, min_rating)
        if key not in self.paid:
            if meter is not None:
                meter.charge()
            self.paid.append(key)
        return self.by_query.get(query, self.default)


def req(depart=date(2027, 3, 6), ret=date(2027, 3, 11), groups=None, **kw) -> TripRequest:
    groups = groups or [TravellerGroup(passport="IN", count=4, passport_expiry=date(2029, 3, 14))]
    return TripRequest(depart=depart, return_date=ret, budget=kw.pop("budget", 50000), travellers=groups, today=TODAY, **kw)


def excluded(resp, dest_id):
    return next((e for e in resp.exclusions if e.destination_id == dest_id), None)


# ---------- entry rules ----------

def test_malaysia_not_visa_free_in_january_2027():
    resp = search(req(depart=date(2027, 1, 20), ret=date(2027, 1, 25)), make_data(), Fares(), Hotels(), NOW)
    e = excluded(resp, "lgk")
    assert e and e.check == "entry" and "need a visa" in e.reason


def test_malaysia_visa_free_in_december_2026():
    resp = search(req(depart=date(2026, 12, 20), ret=date(2026, 12, 25)), make_data(), Fares(), Hotels(), NOW)
    assert excluded(resp, "lgk") is None
    assert any(t.destination_id == "lgk" and t.visa_badge == "Visa-free" for t in resp.trips)


def test_seed_data_has_the_malaysia_change():
    data = data_loader.load()
    assert C.rule_in_force(data.visa_rules, "IN", "MY", date(2027, 1, 20))["type"] == "visa_required"
    assert C.rule_in_force(data.visa_rules, "IN", "MY", date(2026, 12, 20))["type"] == "free"


def test_vietnam_evisa_too_late_for_departure_in_4_working_days():
    resp = search(req(depart=date(2026, 12, 18), ret=date(2026, 12, 23)), make_data(), Fares(), Hotels(), NOW)
    e = excluded(resp, "dad")
    assert e and e.check == "entry" and "isn't time" in e.reason


def test_vietnam_evisa_apply_by_uses_slowest_figure_plus_buffer():
    check = C.check_entry(make_data().visa_rules, "IN", "VN", req(), TODAY)
    assert check.status == "pass"
    assert date.fromisoformat(check.detail["apply_by"]) == C.subtract_working_days(date(2027, 3, 6), 32)


def test_unverified_rule_excludes_trip():
    data = make_data()
    data.visa_rules = [r if r["country"] != "TH" or r["passport"] != "IN" else {**r, "last_verified": None} for r in data.visa_rules]
    e = excluded(search(req(), data, Fares(), Hotels(), NOW), "hkt")
    assert e and e.check == "entry" and "not verified" in e.reason


def test_stale_rule_over_90_days_excludes_trip():
    data = make_data()
    data.visa_rules = [r if r["country"] != "TH" or r["passport"] != "IN" else {**r, "last_verified": "2026-08-01"} for r in data.visa_rules]
    e = excluded(search(req(), data, Fares(), Hotels(), NOW), "hkt")
    assert e and "over 90 days" in e.reason


# ---------- passport ----------

def test_passport_expiring_4_months_after_return_excluded():
    groups = [TravellerGroup(passport="IN", count=2, passport_expiry=date(2027, 7, 11))]
    resp = search(req(groups=groups), make_data(), Fares(), Hotels(), NOW)
    assert all(e.check == "passport" for e in resp.exclusions if e.destination_id in ("dad", "hkt"))
    assert not resp.trips


# ---------- route ----------

def route_data(*rows):
    return make_data(routes={"HYD": {"name": "Hyderabad", "routes": list(rows)}})


def r(iata, status="active", **kw):
    return {"iata": iata, "city": iata, "airlines": ["Test Air"], "status": status, **kw}


def test_no_direct_route_excluded_before_any_search():
    fares, hotels = Fares(), Hotels()
    resp = search(req(), route_data(r("HKT")), fares, hotels, NOW)
    e = excluded(resp, "dad")
    assert e and e.check == "route" and "No direct flight from Hyderabad" in e.reason
    assert [t.destination_id for t in resp.trips] == ["hkt"] and fares.calls == 1


def test_seasonal_route_counts_as_unknown():
    resp = search(req(), route_data(r("HKT", "seasonal")), Fares(), Hotels(), NOW)
    e = excluded(resp, "hkt")
    assert e and e.check == "route" and "not verified" in e.reason and not resp.trips


def test_route_starting_after_departure_excluded():
    resp = search(req(), route_data(r("HKT", valid_from="2027-04-01")), Fares(), Hotels(), NOW)
    e = excluded(resp, "hkt")
    assert e and "start on 2027-04-01" in e.reason


def test_route_started_before_departure_passes():
    resp = search(req(), route_data(r("HKT", valid_from="2027-03-01")), Fares(), Hotels(), NOW)
    assert [t.destination_id for t in resp.trips] == ["hkt"]


def test_connecting_fares_are_ignored_in_mvp():
    fares = Fares(default=[FareOffer(price_inr=15000, stops=1, via=["BKK"], seen_at=NOW),
                           FareOffer(price_inr=21000, stops=0, seen_at=NOW)])
    resp = search(req(), make_data(), fares, Hotels(), NOW)
    assert resp.trips and all(t.fare.price_inr == 21000 for t in resp.trips)


def test_only_connecting_fares_excluded():
    fares = Fares(default=[FareOffer(price_inr=15000, stops=1, via=["BKK"], seen_at=NOW)])
    resp = search(req(), make_data(), fares, Hotels(), NOW)
    assert not resp.trips and any(e.check == "fares" and "nonstop" in e.reason for e in resp.exclusions)


def test_origin_must_be_one_of_four():
    import pytest
    from pydantic import ValidationError
    for code in ("BLR", "BOM", "HYD", "DEL"):
        req(origin_airport=code)
    with pytest.raises(ValidationError):
        req(origin_airport="MAA")


def test_origin_without_route_data_is_unknown():
    resp = search(req(origin_airport="BLR"), make_data(), Fares(), Hotels(), NOW)
    assert not resp.trips and all(e.check in ("route", "entry") for e in resp.exclusions)


# ---------- real catalog and routes ----------

def test_catalog_covers_every_passport_country():
    data = data_loader.load()
    import json
    codes = {c["code"] for c in json.loads((data_loader.DATA_DIR / "countries.json").read_text(encoding="utf-8"))["countries"]}
    by_country = {}
    for p in data.destinations:
        by_country.setdefault(p["country"], []).append(p)
    assert codes <= set(by_country)
    tiny = {"NR", "TV"}  # one inhabited place each
    assert all(len(v) >= 2 for k, v in by_country.items() if k not in tiny)


def test_every_direct_route_lands_on_a_catalog_place():
    data = data_loader.load()
    airports = {a for p in data.destinations for a in p["airports"]}
    assert set(data.routes) == {"BLR", "BOM", "HYD", "DEL"}
    for o in data.routes.values():
        assert all(rt["iata"] in airports for rt in o["routes"])


def test_mumbai_bali_only_from_march_2027():
    data = data_loader.load()
    bali = next(p for p in data.destinations if p["id"] == "bali-id")
    before, _ = C.check_direct_route(data.routes, "BOM", bali, date(2027, 2, 20))
    after, ap = C.check_direct_route(data.routes, "BOM", bali, date(2027, 3, 6))
    assert before.status == "fail" and after.status == "pass" and ap == "DPS"


def test_hyderabad_has_no_direct_bali():
    data = data_loader.load()
    bali = next(p for p in data.destinations if p["id"] == "bali-id")
    c, _ = C.check_direct_route(data.routes, "HYD", bali, date(2027, 3, 6))
    assert c.status == "fail"


# ---------- hotels ----------

def test_needs_three_qualifying_hotels():
    few = [hotel(12000), hotel(13000), hotel(9000, 3.8), hotel(11000, 4.4, 38)]
    resp = search(req(), make_data(), Fares(), Hotels(by_query={"Da Nang": few}), NOW)
    e = excluded(resp, "dad")
    assert e and e.check == "hotels" and e.reason.startswith("Only 2 hotels")


def test_stricter_filters_drop_destination():
    resp = search(req(min_hotel_rating=4.5), make_data(), Fares(), Hotels(), NOW)
    assert excluded(resp, "dad").check == "hotels"
    resp = search(req(min_hotel_class=4), make_data(), Fares(), Hotels(), NOW)
    assert excluded(resp, "dad").check == "hotels"


def test_hotel_share_two_per_room():
    picks = C.qualifying_hotels(GOOD_HOTELS, req())
    assert C.hotel_share_range(picks, req()) == (6000, 8000)  # 4 people, 2 rooms
    three = req(groups=[TravellerGroup(passport="IN", count=3, passport_expiry=date(2029, 1, 1))])
    assert C.hotel_share_range(picks, three) == (8000, 10700)  # 3 people still need 2 rooms


# ---------- budget ----------

def test_fits_on_fare_but_not_with_bag_hotel_and_local_costs():
    resp = search(req(budget=30000), make_data(), Fares(), Hotels(), NOW)
    assert not resp.trips
    assert any(e.check == "budget" for e in resp.exclusions)


def test_close_to_budget_only_when_too_few_within():
    base = search(req(), make_data(), Fares(), Hotels(), NOW).trips[0]
    mid = (base.cost_each_low + base.cost_each_high) / 2
    resp = search(req(budget=int(mid) + 1), make_data(), Fares(), Hotels(), NOW)
    assert resp.trips and all(t.budget_status == "close" for t in resp.trips)


# ---------- groups ----------

def test_mixed_passports_badge_is_worst_case():
    groups = [TravellerGroup(passport="IN", count=2, passport_expiry=date(2029, 1, 1)),
              TravellerGroup(passport="GB", count=1, passport_expiry=date(2030, 1, 1)),
              TravellerGroup(passport="SG", count=1, passport_expiry=date(2030, 1, 1))]
    resp = search(req(groups=groups), make_data(), Fares(), Hotels(), NOW)
    dad = next(t for t in resp.trips if t.destination_id == "dad")
    assert dad.visa_badge.startswith("e-Visa for 2 of 4 · apply by")
    hkt = next(t for t in resp.trips if t.destination_id == "hkt")
    assert hkt.visa_badge == "Visa-free for all"


def test_missing_rule_for_one_passport_excludes_trip():
    groups = [TravellerGroup(passport="IN", count=2, passport_expiry=date(2029, 1, 1)),
              TravellerGroup(passport="US", count=1, passport_expiry=date(2030, 1, 1))]
    resp = search(req(groups=groups), make_data(), Fares(), Hotels(), NOW)
    assert not resp.trips and all(e.check == "entry" for e in resp.exclusions)


def test_no_reentry_blocks_everything_without_searching():
    groups = [TravellerGroup(passport="IN", count=2, passport_expiry=date(2029, 1, 1)),
              TravellerGroup(passport="GB", count=1, passport_expiry=date(2030, 1, 1), can_reenter_origin=False)]
    fares, hotels = Fares(), Hotels()
    resp = search(req(groups=groups), make_data(), fares, hotels, NOW)
    assert not resp.trips and "re-enter" in resp.notes[0]
    assert fares.calls == 0 and hotels.calls == 0


# ---------- product rules ----------

def test_never_pads_to_three():
    resp = search(req(depart=date(2027, 1, 20), ret=date(2027, 1, 25)), make_data(), Fares(), Hotels(), NOW)
    # Langkawi needs a visa from 1 Jan; Vietnam's 30-working-day e-visa no longer fits a 20 Jan departure.
    assert [t.destination_id for t in resp.trips] == ["hkt"] and "don't fill" in resp.notes[0]
    assert {e.destination_id: e.check for e in resp.exclusions} == {"dad": "entry", "lgk": "entry"}


def test_searches_spent_only_on_destinations_still_in():
    fares, hotels = Fares(), Hotels()
    search(req(depart=date(2027, 1, 20), ret=date(2027, 1, 25)), make_data(), fares, hotels, NOW)
    assert fares.calls == 1 and hotels.calls == 1  # Da Nang and Langkawi fail on entry rules before any search


def test_cost_lines_add_up():
    t = search(req(), make_data(), Fares(), Hotels(), NOW).trips[0]
    assert t.cost_each_low == sum(l.low for l in t.cost_lines)
    assert t.cost_each_high == sum(l.high for l in t.cost_lines)


# ---------- visa data layers ----------

def test_hand_checked_rule_overrides_dataset():
    data = data_loader.load()
    # The dataset says visa-free for IN->MY with no end date; the hand-checked rule ends it on 31 Dec 2026.
    assert any(r["source_type"].startswith("dataset") and r["passport"] == "IN" and r["country"] == "MY" for r in data.visa_rules)
    assert C.rule_in_force(data.visa_rules, "IN", "MY", date(2027, 1, 20))["type"] == "visa_required"


def test_unverified_dataset_rule_is_unknown():
    data = data_loader.load()
    r = C.rule_in_force(data.visa_rules, "IN", "ID", date(2027, 3, 6))
    assert r["source_type"].startswith("dataset") and r["last_verified"] is None
    assert C.check_entry(data.visa_rules, "IN", "ID", req(), TODAY).status == "unknown"


def test_dataset_covers_any_passport():
    data = data_loader.load()
    assert len(data.known_passports) >= 190
    for p in ("IN", "GB", "SG", "US", "AU", "AE", "NG"):
        assert C.rule_in_force(data.visa_rules, p, "TH", date(2027, 3, 6)) is not None


# ---------- group size and passports ----------

import pytest
from pydantic import ValidationError


def test_five_travellers_each_with_own_passport():
    groups = [TravellerGroup(passport=p, count=1, passport_expiry=date(2030, 1, 1)) for p in ("IN", "GB", "SG", "IN", "SG")]
    resp = search(req(groups=groups), make_data(), Fares(), Hotels(), NOW)
    dad = next(t for t in resp.trips if t.destination_id == "dad")
    assert dad.visa_badge.startswith("e-Visa for 2 of 5")


def test_group_over_five_rejected():
    with pytest.raises(ValidationError):
        req(groups=[TravellerGroup(passport="IN", count=3), TravellerGroup(passport="GB", count=3)])


def test_bad_passport_code_rejected():
    with pytest.raises(ValidationError):
        TravellerGroup(passport="India", count=1)


def test_passport_without_any_rule_excludes_trip():
    groups = [TravellerGroup(passport="IN", count=1, passport_expiry=date(2030, 1, 1)),
              TravellerGroup(passport="ZZ", count=1, passport_expiry=date(2030, 1, 1))]
    resp = search(req(groups=groups), make_data(), Fares(), Hotels(), NOW)
    assert not resp.trips and all("ZZ" in e.reason for e in resp.exclusions if e.destination_id != "lgk")


# ---------- currency ----------

def test_usd_budget_matches_inr_budget():
    inr = search(req(budget=50000), make_data(), Fares(), Hotels(), NOW)
    usd = search(req(budget=50000 / 90, currency="USD"), make_data(), Fares(), Hotels(), NOW)
    assert [t.destination_id for t in inr.trips] == [t.destination_id for t in usd.trips]
    assert usd.currency == "USD" and usd.fx.usd_inr == 90.0


def test_usd_response_amounts_converted():
    inr = search(req(), make_data(), Fares(), Hotels(), NOW).trips[0]
    usd = search(req(budget=600, currency="USD"), make_data(), Fares(), Hotels(), NOW).trips[0]
    assert usd.cost_each_high == round(inr.cost_each_high / 90)
    assert usd.fare_price == round(inr.fare.price_inr / 90) and usd.fare.price_inr == inr.fare.price_inr
    assert usd.hotels[0].total == round(inr.hotels[0].total / 90)


def test_usd_total_budget_split_per_person():
    r = req(budget=2000, currency="USD", budget_basis="total")
    assert r.budget_each_inr(90.0) == 2000 * 90 / 4


def test_budget_exclusion_message_uses_request_currency():
    resp = search(req(budget=300, currency="USD"), make_data(), Fares(), Hotels(), NOW)
    assert any(e.check == "budget" and e.reason.count("$") == 2 for e in resp.exclusions)


def test_one_place_per_country_before_repeats():
    dests = make_data().destinations + [
        {"id": "bkk", "name": "Bangkok", "country": "TH", "country_name": "Thailand", "airport": "BKK", "airports": ["BKK"], "hotel_query": "Bangkok", "moods": ["city"]},
        {"id": "kbv", "name": "Krabi", "country": "TH", "country_name": "Thailand", "airport": "KBV", "airports": ["KBV"], "hotel_query": "Krabi", "moods": ["beach"]},
    ]
    d = make_data(destinations=dests)
    for k in ("bkk", "kbv"):
        d.seasons[k] = d.seasons["hkt"]
        d.local_costs["costs"][k] = d.local_costs["costs"]["hkt"]
    d.routes["HYD"]["routes"] += [{"iata": c, "city": c, "airlines": ["Test Air"], "status": "active"} for c in ("BKK", "KBV")]
    resp = search(req(), d, Fares(), Hotels(), NOW)
    ids = [t.destination_id for t in resp.trips]
    assert ids[0] in ("dad", "hkt", "bkk", "kbv") and len(ids) == 3
    assert "dad" in ids  # Vietnam gets a slot ahead of a second or third Thai place


# ---------- hidden places and paging ----------

def _five_place_data():
    extra = [
        {"id": c.lower(), "name": c, "country": cc, "country_name": cc, "airport": c, "airports": [c], "hotel_query": c, "moods": ["beach"]}
        for c, cc in (("BKK", "TH"), ("KBV", "TH"))
    ]
    d = make_data(destinations=make_data().destinations + extra)
    for k in ("bkk", "kbv"):
        d.seasons[k] = d.seasons["hkt"]
        d.local_costs["costs"][k] = d.local_costs["costs"]["hkt"]
    d.routes["HYD"]["routes"] += [{"iata": c, "city": c, "airlines": ["Test Air"], "status": "active"} for c in ("BKK", "KBV")]
    return d


def test_hidden_places_skipped_before_any_search():
    fares, hotels = Fares(), Hotels()
    resp = search(req(been_to=["hkt"], not_interested=["dad"]), make_data(), fares, hotels, NOW)
    assert excluded(resp, "hkt").check == "hidden" and "been there" in excluded(resp, "hkt").reason
    assert excluded(resp, "dad").check == "hidden" and "not to suggest" in excluded(resp, "dad").reason
    assert not resp.trips and fares.calls == 0 and hotels.calls == 0


def test_paging_three_at_a_time_without_padding():
    d = _five_place_data()
    first = search(req(), d, Fares(), Hotels(), NOW)
    assert len(first.trips) == 3 and first.total_fits == 4 and first.has_more and first.next_offset == 3
    second = search(req(offset=3), d, Fares(), Hotels(), NOW)
    assert len(second.trips) == 1 and not second.has_more and second.next_offset is None
    assert {t.destination_id for t in first.trips}.isdisjoint({t.destination_id for t in second.trips})


def test_limit_capped_at_three():
    import pytest
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        req(limit=4)


def test_hiding_a_place_lets_the_next_one_in():
    d = _five_place_data()
    before = [t.destination_id for t in search(req(), d, Fares(), Hotels(), NOW).trips]
    after = [t.destination_id for t in search(req(not_interested=[before[0]]), d, Fares(), Hotels(), NOW).trips]
    assert before[0] not in after and len(after) == 3


def test_hand_checked_rules_on_real_data():
    from app import data_loader
    from app.engine.checks import check_entry
    rules, today = data_loader.load().visa_rules, date(2026, 12, 20)
    status = lambda cc: check_entry(rules, "IN", cc, req(), today).status
    assert [status(c) for c in ("TH", "MV", "NP", "HK")] == ["pass"] * 4
    assert status("LK") == "unknown"  # ETA processing time not on the official site yet
    assert status("SG") == "unknown"  # not hand-checked


def test_prepared_season_rows_are_sourced_and_complete():
    from app import data_loader
    seasons = data_loader.load().seasons
    prepared = {k: v for k, v in seasons.items() if "_source" in v}
    assert len(prepared) >= 21
    for pid, row in prepared.items():
        assert row["_checked"] and row["_source_type"], pid
        assert all(row[str(m)]["season"] in ("peak", "shoulder", "low") for m in range(1, 13)), pid


def test_prepared_local_costs_are_sourced():
    from app import data_loader
    costs = data_loader.load().local_costs["costs"]
    prepared = {k: v for k, v in costs.items() if "_source" in v}
    assert len(prepared) >= 9
    for pid, row in prepared.items():
        assert row["_checked"] and set(row["_source"]) == {"daily", "transfers", "insurance", "bag"}, pid
        assert all(row[k] > 0 for k in ("daily_inr", "transfers_inr", "insurance_inr", "bag_estimate_inr")), pid
