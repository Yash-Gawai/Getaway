"""Import the visa-requirements dataset as the base layer of entry rules.

Source: https://datahub.io/visa-requirements/visa-requirements-dataset
Data licence: CC BY 4.0. Base matrix from Passport Index (taken 2026-02-17), which
its maintainers describe as unverified; a few rows carry a `verified` date.

Rows land in app/data/visa_dataset.json for the passports Getaway supports. The
engine reads hand-checked rules (visa_rules.json) first, so they override this
layer. A dataset row counts as verified only if it carries a `verified` date, and
that date still has to be within 90 days of the search to pass.

    python -m scripts.import_visa_dataset path/to/visa-requirements.csv
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

PASSPORTS = ["IN", "GB", "SG"]  # v1 + v1.1; add more as users need them
SOURCE_PAGE = "https://datahub.io/visa-requirements/visa-requirements-dataset"
TYPE_MAP = {"visa_free": "free", "visa_on_arrival": "on_arrival", "evisa": "evisa", "eta": "evisa",
            "visa_required": "visa_required", "no_admission": "visa_required"}
OUT = Path(__file__).resolve().parents[1] / "app" / "data" / "visa_dataset.json"


def main(csv_path: str) -> None:
    raw = Path(csv_path).read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    rules = []
    for r in rows:
        if r["passport"] not in PASSPORTS:
            continue
        rules.append({
            "passport": r["passport"], "country": r["destination"], "type": TYPE_MAP[r["requirement"]],
            "dataset_requirement": r["requirement"],
            "max_stay_days": int(r["max_stay_days"]) if r["max_stay_days"] else None,
            "valid_from": None, "valid_until": None,
            "processing_working_days_max": 0 if r["requirement"] in ("visa_free", "visa_on_arrival") else None,
            "fee_inr": None,
            "source_url": r["source"] or SOURCE_PAGE,
            "source_type": "dataset (CC BY 4.0)",
            "last_verified": r["verified"] or None,
        })
    OUT.write_text(json.dumps({
        "_note": "Base layer from the visa-requirements dataset (CC BY 4.0). Unverified unless last_verified is set; hand-checked rules in visa_rules.json override it.",
        "source_page": SOURCE_PAGE,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "passports": PASSPORTS,
        "rules": rules,
    }, indent=1), encoding="utf-8")
    print(f"wrote {len(rules)} rules for {', '.join(PASSPORTS)} to {OUT}")


if __name__ == "__main__":
    main(sys.argv[1])
