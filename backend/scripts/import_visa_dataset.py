"""Import the visa-requirements dataset as the base layer of entry rules.

Source: https://datahub.io/visa-requirements/visa-requirements-dataset
Data licence: CC BY 4.0. Base matrix from Passport Index (taken 2026-02-17), which
its maintainers describe as unverified; a few rows carry a `verified` date.

Copies every passport x destination row to app/data/visa_dataset.csv and records
its checksum in visa_dataset_meta.json. The loader turns rows into engine rules;
hand-checked rules (visa_rules.json) override them. A dataset row counts as
verified only if it carries a `verified` date within 90 days of the search.

    python -m scripts.import_visa_dataset path/to/visa-requirements.csv
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

SOURCE_PAGE = "https://datahub.io/visa-requirements/visa-requirements-dataset"
COLUMNS = ["passport", "destination", "requirement", "max_stay_days", "verified", "source"]
DATA = Path(__file__).resolve().parents[1] / "app" / "data"


def main(csv_path: str) -> None:
    raw = Path(csv_path).read_bytes()
    rows = list(csv.DictReader(raw.decode("utf-8").splitlines()))
    if not rows or list(rows[0].keys()) != COLUMNS:
        raise SystemExit(f"unexpected columns: {list(rows[0].keys()) if rows else 'empty file'}")
    (DATA / "visa_dataset.csv").write_bytes(raw)
    (DATA / "visa_dataset_meta.json").write_text(json.dumps({
        "source_page": SOURCE_PAGE, "licence": "CC BY 4.0", "sha256": hashlib.sha256(raw).hexdigest(),
        "rows": len(rows), "passports": len({r["passport"] for r in rows}),
    }, indent=2), encoding="utf-8")
    print(f"copied {len(rows)} rows for {len({r['passport'] for r in rows})} passports")


if __name__ == "__main__":
    main(sys.argv[1])
