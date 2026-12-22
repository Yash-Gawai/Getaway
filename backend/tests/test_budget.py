"""Search budgeting (backlog P0-1). Done when: no request spends more than the cap, page 2
reuses page-1 prices, and ranking stays stable. No network: providers are test doubles, and
the SerpApi client is tested against a stub HTTP client."""
from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from app import data_loader
from app.budget import PRICE_BATCH, MonthlyCounter, ProviderError, QuotaExhausted, SearchMeter
from app.cache import FileCache
from app.engine.search import Candidate, estimate_fare_inr, pre_rank, search
from app.models import FareOffer
from app.providers.serpapi import SerpApiClient, fare_params
from tests.test_regressions import NOW, Fares, Hotels, make_data, req, rule

HYD = [17.23, 78.43]


def many(n: int, fare=lambda i: 30000 - 500 * i, coords=True):
    """n places in n countries, place i about i*111 km further from Hyderabad than place 0.
    Real fares fall with distance, so the real ranking inside a batch is the reverse of the pre-rank."""
    ids = [f"p{i:02d}" for i in range(n)]
    dests = [{"id": pid, "name": pid.upper(), "country": f"Q{chr(65 + i)}", "country_name": f"Country {i}",
              "airport": f"QQ{chr(65 + i)}", "airports": [f"QQ{chr(65 + i)}"], "hotel_query": pid, "moods": ["beach"]}
             for i, pid in enumerate(ids)]
    d = make_data(
        destinations=dests,
        visa_rules=[rule("IN", x["country"], "free") for x in dests],
        seasons={pid: {str(m): {"season": "shoulder"} for m in range(1, 13)} for pid in ids},
        local_costs={"costs": {pid: {"daily_inr": 2000, "transfers_inr": 1200, "insurance_inr": 600, "bag_estimate_inr": 3200}
                               for pid in ids}, "forex_markup_max": 0.04},
        routes={"HYD": {"name": "Hyderabad", "routes": [{"iata": x["airport"], "city": x["name"], "airlines": ["Test Air"],
                                                         "status": "active"} for x in dests]}},
        airports=({"HYD": HYD} | {x["airport"]: [HYD[0] + 1.0 * (i + 1), HYD[1]] for i, x in enumerate(dests)}) if coords else {},
    )
    fares = {x["airport"]: [FareOffer(price_inr=fare(i), stops=0, seen_at=NOW)] for i, x in enumerate(dests)}
    return d, fares


def ids(resp):
    return [t.destination_id for t in resp.trips]


BIG = 500000  # every place fits, so ordering is the only question


# ---------- top K, and the cap ----------

def test_page_one_prices_only_the_top_batch():
    d, by_dest = many(20)
    fares, hotels = Fares(by_dest), Hotels()
    resp = search(req(budget=BIG), d, fares, hotels, NOW)
    assert fares.calls == PRICE_BATCH == 6 and hotels.calls == 6
    assert {k[1] for k in fares.paid} == {f"QQ{chr(65 + i)}" for i in range(6)}  # the six nearest (cheapest estimate)
    assert resp.searches_spent == 12 and resp.unpriced == 14
    assert len(resp.trips) == 3 and resp.has_more and resp.next_offset == 3 and resp.stopped_by is None


@pytest.mark.parametrize("cap", [1, 2, 5, 11, 12, 30])
@pytest.mark.parametrize("offset", [0, 3, 6, 9, 15])
def test_no_request_spends_more_than_the_cap(cap, offset):
    d, by_dest = many(20)
    fares, hotels = Fares(by_dest), Hotels()
    meter = SearchMeter(cap)
    resp = search(req(budget=BIG, offset=offset), d, fares, hotels, NOW, meter=meter)
    assert resp.searches_spent == meter.spent == len(fares.paid) + len(hotels.paid) <= cap


def test_cap_hit_mid_batch_shows_no_partial_pass():
    d, by_dest = many(20)
    resp = search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW, meter=SearchMeter(5))
    # 5 searches price 2 places fully and a third half-way; none of the batch is shown.
    assert resp.trips == [] and resp.stopped_by == "request_cap" and resp.searches_spent == 5
    assert any("To save searches" in n for n in resp.notes)
    assert resp.has_more and resp.next_offset == 0  # asking again continues from the cache
    assert not any(e.check in ("fares", "hotels", "budget") for e in resp.exclusions)


def test_cut_batch_still_reports_real_failures():
    d, by_dest = many(20)
    by_dest["QQA"] = [FareOffer(price_inr=9000, stops=1, via=["BKK"], seen_at=NOW)]  # nearest place: no nonstop fare
    resp = search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW, meter=SearchMeter(3))
    assert resp.trips == [] and resp.stopped_by == "request_cap"
    assert [(e.destination_id, e.check) for e in resp.exclusions] == [("p00", "fares")]


def test_small_cap_still_gets_there_through_the_cache():
    d, by_dest = many(20)
    uncapped = ids(search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW))
    fares, hotels = Fares(by_dest), Hotels()
    for _ in range(4):  # 12 searches for the first batch, 5 per request
        resp = search(req(budget=BIG), d, fares, hotels, NOW, meter=SearchMeter(5))
        assert resp.searches_spent <= 5
        if resp.trips:
            break
    assert ids(resp) == uncapped and resp.stopped_by is None


def test_monthly_limit_stops_pricing_and_says_so():
    class MonthFull(Fares):
        def search(self, *a, **kw):
            raise QuotaExhausted("month")

    d, _ = many(20)
    resp = search(req(budget=BIG), d, MonthFull(), Hotels(), NOW)
    assert resp.trips == [] and resp.stopped_by == "monthly_cap" and resp.unpriced == 20
    assert not resp.has_more and resp.next_offset is None  # nothing more can be priced this month
    assert any("allowance is used up" in n for n in resp.notes)


def test_a_failed_search_excludes_only_that_place():
    d, by_dest = many(20)
    first = search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW)
    broken = first.trips[0].destination_id

    class Flaky(Hotels):
        def search(self, query, *a, **kw):
            if query == next(x["hotel_query"] for x in d.destinations if x["id"] == broken):
                raise ProviderError("RemoteProtocolError")
            return super().search(query, *a, **kw)

    resp = search(req(budget=BIG), d, Fares(by_dest), Flaky(), NOW)
    assert broken not in ids(resp) and resp.trips
    assert any(e.destination_id == broken and "failed" in e.reason for e in resp.exclusions)


# ---------- paging reuses prices; ranking is stable ----------

def test_page_two_reuses_page_one_prices():
    d, by_dest = many(20)
    fares, hotels = Fares(by_dest), Hotels()  # shared, like the 6-hour cache between requests
    p1 = search(req(budget=BIG), d, fares, hotels, NOW)
    p2 = search(req(budget=BIG, offset=3), d, fares, hotels, NOW)
    assert p1.searches_spent == 12 and p2.searches_spent == 0  # page 2 comes from batch 1, already priced
    p3 = search(req(budget=BIG, offset=6), d, fares, hotels, NOW)
    assert p3.searches_spent == 12  # batch 2 only: batch 1 is re-read from the cache for free
    assert len(fares.paid) == len(set(fares.paid)) == 12 and len(hotels.paid) == len(set(hotels.paid)) == 12


def test_ranking_stable_across_pages():
    d, by_dest = many(20)
    fares, hotels = Fares(by_dest), Hotels()
    pages = [ids(search(req(budget=BIG, offset=o), d, fares, hotels, NOW)) for o in range(0, 21, 3)]
    flat = [i for p in pages for i in p]
    # Each batch is ranked on real prices (here, the reverse of the pre-rank) and appended after the last.
    expected = [f"p{i:02d}" for b in range(0, 20, 6) for i in reversed(range(b, min(b + 6, 20)))]
    assert flat == expected and len(set(flat)) == 20
    # Pricing later batches never reorders an earlier page.
    assert ids(search(req(budget=BIG), d, fares, hotels, NOW)) == pages[0]
    assert ids(search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW)) == pages[0]


def test_close_to_budget_waits_until_every_place_is_priced():
    d, by_dest = many(8, fare=lambda i: 20000)
    t = search(req(budget=BIG), d, Fares(by_dest), Hotels(), NOW).trips[0]
    spread = t.cost_each_high - t.cost_each_low
    assert spread > 0
    by_dest["QQA"] = [FareOffer(price_inr=20000 + int(spread // 2), stops=0, seen_at=NOW)]  # p00: midpoint fits, upper doesn't
    budget = int(t.cost_each_high)
    fares, hotels = Fares(by_dest), Hotels()
    pages = [search(req(budget=budget, offset=o), d, fares, hotels, NOW) for o in (0, 3, 6)]
    assert "p00" not in ids(pages[0]) + ids(pages[1])
    assert ids(pages[2])[-1] == "p00" and pages[2].trips[-1].budget_status == "close"
    assert all(t.budget_status == "within" for p in pages for t in p.trips[:-1] if t.destination_id != "p00")
    assert not pages[2].has_more


# ---------- pre-ranking ----------

def test_pre_rank_uses_static_data_and_is_deterministic():
    d, _ = many(8)
    d.airports.pop("QQC")  # p02 has no coordinates: priced last
    cands = [Candidate(x, x["airport"], None, [], [], None, "shoulder", d.local_costs["costs"][x["id"]]) for x in reversed(d.destinations)]
    order = [c.d["id"] for c in pre_rank(cands, req(budget=BIG), d, BIG)]
    assert order == ["p00", "p01", "p03", "p04", "p05", "p06", "p07", "p02"]
    assert estimate_fare_inr(d, "HYD", "QQC") is None and estimate_fare_inr(d, "HYD", "QQA") > 4000


def test_estimate_over_budget_priced_after_estimate_within():
    d, _ = many(3)
    d.airports["QQA"] = [HYD[0] + 40, HYD[1]]  # p00 far away: estimate well over a small budget
    cands = [Candidate(x, x["airport"], None, [], [], None, "shoulder", d.local_costs["costs"][x["id"]]) for x in d.destinations]
    assert [c.d["id"] for c in pre_rank(cands, req(budget=40000), d, 40000)] == ["p01", "p02", "p00"]


# ---------- provider: nonstop, metering, monthly counter ----------

def test_fares_ask_serpapi_for_nonstop_only():
    p = fare_params("HYD", "HKT", date(2027, 3, 6), date(2027, 3, 11))
    assert p["stops"] == 1 and p["type"] == 1 and p["adults"] == 1


class StubHttp:
    def __init__(self):
        self.calls = 0

    def get(self, url, params):
        self.calls += 1
        assert params["api_key"] == "test-key"

        class R:
            def raise_for_status(self):
                pass

            def json(self):
                return {"best_flights": [{"price": 21000, "flights": [{"airline": "Test Air"}]}]}
        return R()


def client(tmp_path, limit=10):
    c = SerpApiClient(api_key="test-key", cache=FileCache(tmp_path / "cache"), monthly=MonthlyCounter(tmp_path / "usage.json", limit))
    c.http = StubHttp()
    return c


def test_client_charges_only_real_fetches(tmp_path):
    c, meter = client(tmp_path), SearchMeter(5)
    params = fare_params("HYD", "HKT", date(2027, 3, 6), date(2027, 3, 11))
    c.get(params, meter)
    c.get(params, meter)  # cache hit: free
    assert c.http.calls == 1 and meter.spent == 1 and c.monthly.used() == 1
    assert "test-key" not in (tmp_path / "usage.json").read_text() + "".join(p.read_text() for p in (tmp_path / "cache").iterdir())


def test_client_turns_a_dropped_connection_into_a_provider_error_without_the_key(tmp_path):
    import httpx
    c = client(tmp_path)

    class Dropped(StubHttp):
        def get(self, url, params):
            raise httpx.RemoteProtocolError(f"Server disconnected: {url}?api_key={params['api_key']}")
    c.http = Dropped()
    with pytest.raises(ProviderError) as e:
        c.get(fare_params("HYD", "HKT", date(2027, 3, 6), date(2027, 3, 11)))
    assert "test-key" not in str(e.value) and not list((tmp_path / "cache").glob("*.json"))  # not cached: next request retries


def test_client_refuses_before_fetching_when_request_cap_is_hit(tmp_path):
    c, meter = client(tmp_path), SearchMeter(1)
    c.get(fare_params("HYD", "HKT", date(2027, 3, 6), date(2027, 3, 11)), meter)
    with pytest.raises(QuotaExhausted) as e:
        c.get(fare_params("HYD", "DAD", date(2027, 3, 6), date(2027, 3, 11)), meter)
    assert e.value.scope == "request" and c.http.calls == 1 and c.monthly.used() == 1


def test_client_refuses_before_fetching_when_month_is_used_up(tmp_path):
    c, meter = client(tmp_path, limit=1), SearchMeter(5)
    c.get(fare_params("HYD", "HKT", date(2027, 3, 6), date(2027, 3, 11)), meter)
    with pytest.raises(QuotaExhausted) as e:
        c.get(fare_params("HYD", "DAD", date(2027, 3, 6), date(2027, 3, 11)), meter)
    assert e.value.scope == "month" and c.http.calls == 1 and meter.spent == 1


def test_monthly_counter_persists_and_resets_each_month(tmp_path):
    dec, jan = datetime(2026, 12, 30, tzinfo=timezone.utc), datetime(2027, 1, 2, tzinfo=timezone.utc)
    m = MonthlyCounter(tmp_path / "usage.json", limit=2)
    m.charge(dec)
    m.charge(dec)
    with pytest.raises(QuotaExhausted):
        m.charge(dec)
    again = MonthlyCounter(tmp_path / "usage.json", limit=2)
    assert again.used(dec) == 2 and again.used(jan) == 0
    again.charge(jan)
    assert again.used(jan) == 1


def test_monthly_limit_defaults_to_free_tier(tmp_path, monkeypatch):
    monkeypatch.delenv("SERPAPI_MONTHLY_LIMIT", raising=False)
    assert MonthlyCounter(tmp_path / "u.json").limit == 250
    monkeypatch.setenv("SERPAPI_MONTHLY_LIMIT", "100")
    assert MonthlyCounter(tmp_path / "u.json").limit == 100


# ---------- data ----------

def test_every_catalog_airport_and_origin_has_coordinates():
    data = data_loader.load()
    need = {"BLR", "BOM", "HYD", "DEL"} | {a for p in data.destinations for a in p["airports"]}
    assert need <= set(data.airports)
