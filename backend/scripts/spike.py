"""Data spike: call SerpApi live for each destination and record what the data
actually contains, before the engine relies on it.

    SERPAPI_API_KEY=... python -m scripts.spike --depart 2027-03-06 --return 2027-03-11

Uses 2 searches per destination (one flights, one hotels); results are cached
for 6 hours, so re-runs within that window are free. Writes raw responses and a
summary to spike_out/.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from app import data_loader
from app.cache import FileCache
from app.providers.serpapi import SerpApiClient

QUESTIONS = [
    "Does each flight option carry a round-trip price, or only the outbound?",
    "Are layover airport codes present (layovers[].id)?",
    "Is there any bag information on fares?",
    "Is any option a self-transfer, and how is it marked?",
    "Do hotels have total_rate.extracted_lowest, overall_rating, reviews and extracted_hotel_class?",
    "How many hotels come back rated 4.0+ with 50+ reviews?",
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--origin", default="HYD", choices=["BLR", "BOM", "HYD", "DEL"])
    ap.add_argument("--depart", type=date.fromisoformat, required=True)
    ap.add_argument("--return", dest="ret", type=date.fromisoformat, required=True)
    ap.add_argument("--only", nargs="*", help="place ids, e.g. phuket-th bali-id. Default: places with sample cost data")
    args = ap.parse_args()

    out = Path("spike_out")
    out.mkdir(exist_ok=True)
    client = SerpApiClient(cache=FileCache(".cache"))
    summary = {"questions": QUESTIONS, "destinations": {}}

    data = data_loader.load()
    wanted = set(args.only or data.local_costs["costs"])  # never loop over the whole catalog: each place costs 2 searches
    from app.engine.checks import check_direct_route
    for d in data.destinations:
        if d["id"] not in wanted:
            continue
        route, airport = check_direct_route(data.routes, args.origin, d, args.depart)
        if route.status != "pass":
            print(d["id"], "skipped:", route.reason)
            continue
        d = {**d, "airport": airport}
        flights = client.get({"engine": "google_flights", "departure_id": args.origin, "arrival_id": d["airport"],
                              "outbound_date": str(args.depart), "return_date": str(args.ret), "type": 1, "adults": 1,
                              "currency": "INR", "gl": "in", "hl": "en"})
        hotels = client.get({"engine": "google_hotels", "q": d["hotel_query"], "check_in_date": str(args.depart),
                             "check_out_date": str(args.ret), "adults": 2, "currency": "INR", "gl": "in", "hl": "en", "sort_by": 3})
        (out / f"{d['id']}_flights.json").write_text(json.dumps(flights, indent=2))
        (out / f"{d['id']}_hotels.json").write_text(json.dumps(hotels, indent=2))

        options = flights.get("best_flights", []) + flights.get("other_flights", [])
        props = hotels.get("properties", [])
        good = [p for p in props if (p.get("overall_rating") or 0) >= 4.0 and (p.get("reviews") or 0) >= 50
                and (p.get("total_rate") or {}).get("extracted_lowest")]
        summary["destinations"][d["id"]] = {
            "flight_options": len(options),
            "cheapest_fare": min((o["price"] for o in options if "price" in o), default=None),
            "options_with_layover_ids": sum(1 for o in options if any(l.get("id") for l in o.get("layovers", []))),
            "fare_keys_seen": sorted({k for o in options for k in o}),
            "hotels_returned": len(props),
            "hotels_4plus_50reviews_priced": len(good),
            "hotel_keys_seen": sorted({k for p in props for k in p}),
        }
        print(d["id"], summary["destinations"][d["id"]]["cheapest_fare"], len(good), "qualifying hotels")

    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    print("Wrote spike_out/summary.json. Answer the questions in it before building on the data.")


if __name__ == "__main__":
    main()
