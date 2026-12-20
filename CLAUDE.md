# Getaway — notes for Claude Code

Getaway answers one question: **where can this group actually go?** It returns up to 3 trips at a time from Bengaluru, Mumbai, Hyderabad or Delhi. Each trip has a direct flight, entry rules that fit the travel dates for every passport in the group, hotels that pass the filters, a good season and a total cost inside budget. Owner: Yash (PM). Read `docs/HANDOFF.md` before starting work; it has the current state and the prioritised backlog.

## Sources of truth, in order

1. `docs/PRD.md`: product rules and scope (exported from the live PRD doc; see HANDOFF for the link).
2. `design/prototype/ocean/Getaway_Ocean_v7.html`: the **design reference** (Ocean Explorer, chosen by Yash on 20 Dec 2026). It's the reference for screens, layout, copy, motion and light/dark theming. Open it in a browser; it runs as a plain web page.
3. `design/prototype/Prototype.dc.html`: the **logic reference** (v5): the full catalog, ranking, paging, hide places and multi-city. Its look, including the 17 Dec five-step home and carousel, is superseded by v7.
4. Code. Where the Android app and the prototypes disagree, v7 wins on design and v5 on logic. If either conflicts with the PRD's product rules, the PRD wins: flag it to Yash, don't copy it.

## Product rules (never break these)

- **Unknown counts as fail.** A trip is shown only if every check passes on verified data. Missing, stale (over 90 days since last verified), seasonal or unsourced data excludes the trip, with a reason.
- **Never pad.** Fewer than 3 results is a valid answer. "Show 3 more" pages through trips that pass every check; a short last page stays short.
- **Check order, cheapest first:** hidden by user → direct route (table) → entry rule per passport → passport validity → season → fares (paid search) → hotels (paid search) → budget. Each excluded place gets one primary reason, so the counts can be shown.
- **MVP is direct flights only,** from BLR, BOM, HYD, DEL, MAA or CCU (Chennai and Kolkata added 20 Dec 2026; their routes are not collected yet). Connections come later, through verified hubs.
- **Hotels only.** At least 3 hotels must be rated 4.0+ (or 4.5+), have 50+ reviews, meet the class filter and be free on the dates. Two people per room.
- **Budget uses the upper estimate.** "Close to budget" means the midpoint fits; those trips show only after every within-budget trip.
- **Groups of up to 5, any of the 197 passports.** Non-Indian passports must confirm they can re-enter India. Visa badges show the worst case in the group.
- **Ranking:** best use of the budget, plus a small penalty for off-peak seasons, with one place per country before any repeats.
- **The engine works in INR.** Requests can be in INR or USD, and responses come back in the request currency with the dated rate.

## Layout

| Path | What |
| --- | --- |
| `backend/app/engine/` | `checks.py` (each rule as a pure function), `search.py` (the orchestrator, check order, ranking, paging) |
| `backend/app/models.py` | Request and response models (pydantic) |
| `backend/app/data/` | Tables: `places.json` (built from `places_src.txt`), `direct_routes.json`, `visa_rules.json` (hand-checked) and `visa_dataset.csv` (unverified base layer), `seasons.json` and `local_costs.json` (SAMPLE), `fx.json` (SAMPLE), `passport_rules.json`, `countries.json`, `airports.json` (coordinates, pre-ranking only; written by `build_places.py`) |
| `backend/app/providers/serpapi.py` | Fares (google_flights, nonstop only) and hotels (google_hotels), with a 6-hour file cache |
| `backend/app/budget.py` | Search budgeting: batch size, per-request cap, monthly counter (`.cache/usage.json`) |
| `backend/tests/` | Regression suite. Every product rule has a test, and every new rule needs one. |
| `android/` | Kotlin + Compose app on sample data. It's behind the prototype; see HANDOFF. |
| `design/prototype/ocean/` | v7 design reference (Ocean Explorer) and its README |
| `design/prototype/` | v5 logic prototype, a logic-check script and data and preview generators |

## Commands

```bash
# backend
cd backend && pip install -e ".[dev]" && pytest          # all tests must pass; no API key needed
uvicorn app.main:app --reload                            # POST /v1/search, GET /health
uvicorn app.main:app --host 0.0.0.0 --env-file .env     # LIVE over Wi-Fi for the v7 APK (Profile > Live search); spends SerpApi searches
python scripts/build_places.py path/to/ourairports/airports.csv   # rebuild places.json, validating every airport code
python -m scripts.spike --origin HYD --depart 2027-03-06 --return 2027-03-11   # LIVE: spends SerpApi searches

# prototype logic (Node 18+)
node design/prototype/check_logic.js

# android (JDK 17). Do NOT build or publish APKs unless Yash asks.
cd android && ./gradlew testDebugUnitTest
```

## Guardrails

- **Secrets.** The SerpApi key lives only in `backend/.env` (git-ignored). Never commit it, print it or paste it into logs, tests or docs.
- **Paid searches.** The SerpApi free tier is 250 searches a month, and each place priced costs 2. Ask Yash before running the spike or any live search, and never loop a live search over the whole catalog.
- **APKs.** The `Android APK` workflow runs only when started by hand. Don't run it or re-enable it on push unless Yash asks.
- **Data provenance.** Every route, visa rule or season row needs a source and a date. Edit the catalog in `places_src.txt` and rebuild; don't hand-edit `places.json`.
- **Design.** Use the Ocean Explorer theme from v7, light and dark. Light: background `#F8F9F6`, text `#102E42`, card `#FFFFFF`, primary `#0A5F76`, secondary `#E9F3F5`, muted `#F1F7F7`, muted text `#536977`, accent `#E89A70`, border `#D6E4E4`, destructive `#A13F40`. Dark: background `#091B24`, text `#F5F7F4`, card `#142D39`, primary `#84D2C5`, secondary `#203D49`, muted `#193744`, muted text `#C4D2D8`, accent `#FFAD7B`, border `#355260`. Headings use Fraunces, body text uses DM Sans. The exact tokens are in the last `<style>` block of the v7 file. The old teal/paper palette (`#0E5A57`, Bricolage + Inter) is retired.
- **Copy.** Plain and honest. Amounts are per person unless labelled. Rupees use Indian grouping (₹1,23,456). Never present sample data as live.
- **Git.** Small, focused commits pushed to `main` (the practice so far). Ask before force-pushing or rewriting history.
