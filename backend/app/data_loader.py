"""Loads the prepared tables. Every file under app/data is versioned in git so a
rule change is reviewable and testable."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"


@dataclass
class Data:
    destinations: list[dict]
    visa_rules: list[dict]
    passport_rules: dict
    seasons: dict
    hubs: dict
    local_costs: dict


def _read(name: str, base: Path) -> dict:
    return json.loads((base / name).read_text(encoding="utf-8"))


def load(base: Path = DATA_DIR) -> Data:
    return Data(
        destinations=_read("destinations.json", base)["destinations"],
        # Hand-checked rules first: rule_in_force returns the first row covering the entry date.
        visa_rules=_read("visa_rules.json", base)["rules"] + _read("visa_dataset.json", base)["rules"],
        passport_rules=_read("passport_rules.json", base),
        seasons=_read("seasons.json", base)["seasons"],
        hubs=_read("hubs.json", base)["hubs"],
        local_costs=_read("local_costs.json", base),
    )
