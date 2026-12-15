"""Loads the prepared tables. Every file under app/data is versioned in git so a
rule change is reviewable and testable."""
from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
DATASET_PAGE = "https://datahub.io/visa-requirements/visa-requirements-dataset"
TYPE_MAP = {"visa_free": "free", "visa_on_arrival": "on_arrival", "evisa": "evisa", "eta": "evisa",
            "visa_required": "visa_required", "no_admission": "visa_required"}


class RuleIndex(list):
    """A list of rules, also indexed by (passport, country). Hand-checked rules come first."""

    def __init__(self, rules: list[dict]):
        super().__init__(rules)
        self._by_pair: dict[tuple[str, str], list[dict]] = {}
        for r in rules:
            self._by_pair.setdefault((r["passport"], r["country"]), []).append(r)

    def pair(self, passport: str, country: str) -> list[dict]:
        return self._by_pair.get((passport, country), [])


@dataclass
class Data:
    destinations: list[dict]
    visa_rules: list[dict]
    passport_rules: dict
    seasons: dict
    hubs: dict
    local_costs: dict
    fx: dict
    routes: dict = field(default_factory=dict)
    airports: dict = field(default_factory=dict)  # IATA -> [lat, lon]; pre-ranking only

    @property
    def known_passports(self) -> set[str]:
        return {r["passport"] for r in self.visa_rules}


def _read(name: str, base: Path) -> dict:
    return json.loads((base / name).read_text(encoding="utf-8"))


def dataset_rules(base: Path = DATA_DIR) -> list[dict]:
    path = base / "visa_dataset.csv"
    if not path.exists():
        return []
    rules = []
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            req = r["requirement"]
            rules.append({
                "passport": r["passport"], "country": r["destination"], "type": TYPE_MAP[req], "dataset_requirement": req,
                "max_stay_days": int(r["max_stay_days"]) if r["max_stay_days"] else None,
                "valid_from": None, "valid_until": None,
                "processing_working_days_max": 0 if req in ("visa_free", "visa_on_arrival") else None,
                "fee_inr": None, "source_url": r["source"] or DATASET_PAGE, "source_type": "dataset (CC BY 4.0)",
                "last_verified": r["verified"] or None,
            })
    return rules


def load(base: Path = DATA_DIR) -> Data:
    return Data(
        destinations=_read("places.json", base)["places"],
        visa_rules=RuleIndex(_read("visa_rules.json", base)["rules"] + dataset_rules(base)),
        passport_rules=_read("passport_rules.json", base),
        seasons=_read("seasons.json", base)["seasons"],
        hubs=_read("hubs.json", base)["hubs"],
        local_costs=_read("local_costs.json", base),
        fx=_read("fx.json", base),
        routes=_read("direct_routes.json", base)["origins"],
        airports=_read("airports.json", base)["airports"] if (base / "airports.json").exists() else {},
    )
