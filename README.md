# Getaway

Travel plan decider for weak passport users.

An Android app that returns up to three trips you can actually take from your city: a fare and total cost inside budget, entry rules that fit the travel dates for every passport in the group, and a season worth going in.

- PRD v2: https://claude.ai/artifact/TuuwRJsMuY8gNprTEh8rsN
- Designs and clickable prototype: https://claude.ai/artifact/85B1oUazv29MbTT2FqHvJh

## Product rule

Getaway never prioritises an attractive recommendation over a trustworthy one. When eligibility, price or route feasibility can't be verified, the trip is excluded or marked "check first", never shown as a pass. Fewer than three results is a valid answer.

## Layout

| Folder | What |
| --- | --- |
| `backend/` | Python (FastAPI) feasibility engine and API. Holds all third-party keys. |
| `backend/app/data/` | Prepared tables: destinations, visa rules with effective dates, passport validity, seasons, verified hubs, local costs. Versioned so every rule change is reviewed. |
| `backend/tests/` | Regression cases from the PRD. They must always pass. |
| `backend/scripts/spike.py` | Live data spike against SerpApi. |
| `android/` | Kotlin + Jetpack Compose app (next phase). |

## Where we are

Phase 2 of the PRD, **data feasibility**: the engine, tests and spike are built; the tables need real, verified data.

1. Run the spike for 2–3 date windows and answer the questions in `spike_out/summary.json`.
2. Fill `visa_rules.json` from official sources for the first 10–15 destinations, with `last_verified` dates. Rows without a date exclude the trip by design.
3. Verify transit hubs (`hubs.json`) or ship v1 with direct flights only.
4. Replace the sample `seasons.json` and `local_costs.json`.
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
