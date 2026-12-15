"""Regenerate the prototype's GW data block from the backend's catalog and routes.

    python design/prototype/build_data.py path/to/ourairports/airports.csv

Reads backend/app/data/{places.json, direct_routes.json, countries.json}, adds airport
coordinates from OurAirports, and replaces the `const GW = ...;` line in Prototype.dc.html.
Cost tiers are sample values for the prototype only.
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "backend" / "app" / "data"
PROTO = Path(__file__).resolve().parent / "Prototype.dc.html"
MOOD = {"beach": "b", "city": "c", "mountains": "m", "food": "f", "culture": "u"}
T3 = set("CH NO IS DK MV SC LU LI MC IE US AU".split())
T2 = set("SG GB FR DE NL AT IT BE SE FI JP HK AE QA IL KW BH SA NZ CA ES PT GR KR CY MT MU OM".split())
T0 = set("NP BD PK LK VN KH LA MM ID IN UZ KG TJ TM AF ET EG TZ KE UG BT MN IR IQ YE DZ".split())


def main(airports_csv: str) -> None:
    places = json.loads((DATA / "places.json").read_text(encoding="utf-8"))["places"]
    routes = json.loads((DATA / "direct_routes.json").read_text(encoding="utf-8"))["origins"]
    countries = {c["code"]: c["name"] for c in json.loads((DATA / "countries.json").read_text(encoding="utf-8"))["countries"]}
    countries["HK"] = "Hong Kong"
    need = set(routes) | {r["iata"] for o in routes.values() for r in o["routes"]} | {a for p in places for a in p["airports"]}
    coords = {}
    with open(airports_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = r["iata_code"]
            if c in need and c not in coords and r["type"] in ("large_airport", "medium_airport", "small_airport"):
                coords[c] = [round(float(r["latitude_deg"]), 2), round(float(r["longitude_deg"]), 2)]
    gw = {
        "PL": [[p["id"], p["name"], p["country"], " ".join(p["airports"]), "".join(MOOD[m] for m in p["moods"])] for p in places],
        "RT": {o: {r["iata"]: [", ".join(r["airlines"][:3]), r["status"], r.get("valid_from", "")] for r in v["routes"]} for o, v in routes.items()},
        "AP": coords,
        "CN": countries,
        "TIER": {c: 3 if c in T3 else 2 if c in T2 else 0 if c in T0 else 1 for c in countries},
    }
    line = "    const GW = " + json.dumps(gw, ensure_ascii=False, separators=(",", ":")) + ";"
    html = PROTO.read_text(encoding="utf-8")
    new, n = re.subn(r"^    const GW = .*;$", lambda _: line, html, count=1, flags=re.M)
    if n != 1:
        raise SystemExit("could not find the GW line in Prototype.dc.html")
    PROTO.write_text(new, encoding="utf-8")
    print(f"GW updated: {len(places)} places, {len(coords)} airports with coordinates")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
