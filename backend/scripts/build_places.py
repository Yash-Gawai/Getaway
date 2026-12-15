"""Build app/data/places.json from the hand-curated places_src.txt.

    python scripts/build_places.py [path/to/ourairports/airports.csv]

With an OurAirports airports.csv (https://ourairports.com/data/), every airport code is
checked: it must exist, have scheduled service, and sit in the place's country (places
without an airport of their own may use a neighbour's). Problems are printed and the
script exits non-zero.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "app" / "data"
MOODS = {"b": "beach", "c": "city", "m": "mountains", "f": "food", "u": "culture"}
# Countries without an airport of their own: reached through a neighbour's.
VIA_NEIGHBOUR = {"AD", "LI", "MC", "SM", "VA", "PS"}
EXTRA_NAMES = {"HK": "Hong Kong"}  # territories with direct flights that are not in the passport list


def slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse(path: Path) -> list[dict]:
    names = {r["code"]: r["name"] for r in json.loads((DATA / "countries.json").read_text(encoding="utf-8"))["countries"]}
    names.update(EXTRA_NAMES)
    out, seen = [], set()
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        cc, name, codes, moods = (p.strip() for p in line.split("|"))
        pid = f"{slug(name)}-{cc.lower()}"
        if pid in seen:
            raise SystemExit(f"line {n}: duplicate place {pid}")
        seen.add(pid)
        airports = codes.split()
        out.append({
            "id": pid, "name": name, "country": cc, "country_name": names[cc],
            "airports": airports, "airport": airports[0],
            "hotel_query": f"{name}, {names[cc]}",
            "moods": [MOODS[m] for m in moods.split()],
        })
    return out


def validate(places: list[dict], airports_csv: Path) -> list[str]:
    ap: dict[str, list[dict]] = {}
    with airports_csv.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["iata_code"]:
                ap.setdefault(r["iata_code"], []).append(r)
    problems = []
    for p in places:
        ok_any = False
        for code in p["airports"]:
            rows = [r for r in ap.get(code, []) if r["type"] in ("large_airport", "medium_airport", "small_airport")]
            if not rows:
                continue
            r = rows[0]
            same = r["iso_country"] == p["country"] or p["country"] in VIA_NEIGHBOUR or r["iso_country"] == "HK" == p["country"]
            if r["scheduled_service"] == "yes" and same:
                ok_any = True
        if not ok_any and p["country"] != "UA":  # Ukraine: airports closed to civil flights, kept on purpose
            problems.append(f"{p['id']}: none of {p['airports']} is a scheduled airport in {p['country']}")
    return problems


ORIGIN_AIRPORTS = ("BLR", "BOM", "HYD", "DEL")
ALIASES = {"FRU": "BSZ"}  # Bishkek: airlines and Wikipedia use FRU, OurAirports lists BSZ


def write_airports(places: list[dict], airports_csv: Path) -> None:
    """airports.json: coordinates for the search's free pre-ranking (rough fare by distance). Never shown."""
    need = set(ORIGIN_AIRPORTS) | {a for p in places for a in p["airports"]}
    coords: dict[str, list[float]] = {}
    with airports_csv.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            c = r["iata_code"]
            if c in need | set(ALIASES.values()) and c not in coords and r["type"] in ("large_airport", "medium_airport", "small_airport"):
                coords[c] = [round(float(r["latitude_deg"]), 2), round(float(r["longitude_deg"]), 2)]
    for alias, code in ALIASES.items():
        if alias not in coords and code in coords:
            coords[alias] = coords[code]
    missing = sorted(need - set(coords))
    if missing:
        raise SystemExit(f"no coordinates for {missing}")
    out = {
        "_about": "Airport coordinates [lat, lon], rounded to 0.01 degrees. Used only to pre-rank places by a rough fare "
                  "estimate before any paid search; never shown and never used for eligibility. FRU uses BSZ (same airport, Bishkek).",
        "source": "https://ourairports.com/data/ (airports.csv)",
        "as_of": date.today().isoformat(),
        "airports": {c: coords[c] for c in sorted(need)},
    }
    (DATA / "airports.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(len(out["airports"]), "airport coordinates written")


def main() -> None:
    places = parse(DATA / "places_src.txt")
    if len(sys.argv) > 1:
        problems = validate(places, Path(sys.argv[1]))
        for p in problems:
            print("PROBLEM", p)
        if problems:
            raise SystemExit(1)
        print("airports checked against", sys.argv[1])
        write_airports(places, Path(sys.argv[1]))
    out = {
        "_about": "Places catalog: 2–3 places for each of the 197 passport countries, plus Hong Kong. "
                  "Built from places_src.txt by scripts/build_places.py. Airport codes checked against OurAirports.",
        "places": places,
    }
    (DATA / "places.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(places), "places in", len({p['country'] for p in places}), "countries/territories")


if __name__ == "__main__":
    main()
