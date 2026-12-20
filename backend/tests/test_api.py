from fastapi.testclient import TestClient

import app.main as main
from tests.test_regressions import Fares, Hotels, make_data


def test_search_endpoint(monkeypatch):
    monkeypatch.setattr(main, "_deps", lambda: (make_data(), Fares(), Hotels()))
    client = TestClient(main.app)
    body = {"depart": "2027-03-06", "return_date": "2027-03-11", "budget": 50000, "today": "2026-12-14",
            "travellers": [{"passport": "IN", "count": 4, "passport_expiry": "2029-03-14"}]}
    r = client.post("/v1/search", json=body)
    assert r.status_code == 200
    trips = r.json()["trips"]
    assert 1 <= len(trips) <= 3 and all(t["cost_each_high"] <= 50000 for t in trips if t["budget_status"] == "within")


def test_rejects_bad_dates():
    client = TestClient(main.app)
    r = client.post("/v1/search", json={"depart": "2027-03-11", "return_date": "2027-03-06", "budget": 50000,
                                        "travellers": [{"passport": "IN", "count": 1}]})
    assert r.status_code == 422


def test_cors_allows_the_apk_webview_only():
    client = TestClient(main.app)
    pre = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "content-type"}
    ok = client.options("/v1/search", headers={"Origin": "http://appassets.androidplatform.net", **pre})
    other = client.options("/v1/search", headers={"Origin": "https://example.com", **pre})
    assert ok.headers.get("access-control-allow-origin") == "http://appassets.androidplatform.net"
    assert "access-control-allow-origin" not in other.headers
