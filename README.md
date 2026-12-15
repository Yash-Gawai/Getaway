# Getaway

Travel plan decider for weak passport users.

An Android app that returns up to three trips you can actually take from your city: a fare and total cost inside budget, entry rules that fit the travel dates for every passport in the group, and a season worth going in.

- PRD v2: https://claude.ai/artifact/TuuwRJsMuY8gNprTEh8rsN
- Designs and clickable prototype: https://claude.ai/artifact/85B1oUazv29MbTT2FqHvJh (copy in `design/prototype/`)
- Handoff, state and backlog: `docs/HANDOFF.md`; working rules: `CLAUDE.md`

## Product rule

Getaway never prioritises an attractive recommendation over a trustworthy one. When eligibility, price or route feasibility can't be verified, the trip is excluded or marked "check first", never shown as a pass. Fewer than three results is a valid answer.

## Layout

| Folder | What |
| --- | --- |
| `backend/` | Python (FastAPI) feasibility engine and API. Holds all third-party keys. |
| `backend/app/data/` | Prepared tables: the places catalog (527 places, 2–3 per country for all 197 passport countries plus Hong Kong), direct routes from BLR/BOM/HYD/DEL, hand-checked visa rules with effective dates, the visa dataset for every passport, passport validity, seasons, local costs. Versioned so every change is reviewed. |
| `backend/tests/` | Regression cases from the PRD. They must always pass. |
| `backend/scripts/spike.py` | Live data spike against SerpApi. |
| `android/` | Kotlin + Jetpack Compose app, running on sample data. See `android/README.md`. |

## Try the app

Download [getaway-sample.apk](https://github.com/Yash-Gawai/Getaway/releases/download/sample-latest/getaway-sample.apk) on an Android 8+ phone. It runs on sample data and is older than the prototype (see `docs/HANDOFF.md`). New APKs are built only when the `Android APK` workflow is run by hand.

## Where we are

Phase 2 of the PRD, **data feasibility**: the engine, tests and spike are built; the tables need real, verified data.

1. Run the spike for 2–3 date windows and answer the questions in `spike_out/summary.json`.
2. Verify entry rules on official sites for the first 10–15 destinations and add them to `visa_rules.json` with a `last_verified` date. The dataset layer (`visa_dataset.csv`) supplies the starting point but is mostly unverified, so on its own it excludes trips by design.
3. MVP ships with direct flights only, from Bengaluru, Mumbai, Hyderabad or Delhi. `direct_routes.json` comes from each airport's Wikipedia airline table (read 7–14 Dec 2026): about 114 of the 527 places have a direct flight from at least one origin. Re-check it against airline schedules before launch; seasonal and unsourced rows already count as unknown. The catalog is edited in `places_src.txt` and rebuilt with `python scripts/build_places.py airports.csv` (OurAirports), which checks every airport code.
4. Replace the sample `seasons.json` and `local_costs.json`, and feed `fx.json` from a daily USD/INR rate (budgets can be in INR or USD; the engine works in INR).
5. Then start the Android app against `POST /v1/search`.

## Run the backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                      # regression suite, no API key needed
cp .env.example .env        # add SERPAPI_API_KEY
export $(cat .env | xargs)
uvicorn app.main:app --reload
python -m scripts.spike --depart 2027-03-06 --return 2027-03-11
```

Each spike run uses 2 SerpApi searches per destination (cached for 6 hours). The free tier is 250 searches a month.

## Data credits

Base entry-rule layer: [visa-requirements dataset](https://datahub.io/visa-requirements/visa-requirements-dataset), CC BY 4.0, built on Passport Index data. Refresh with `python -m scripts.import_visa_dataset <csv>`.
