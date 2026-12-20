# Getaway — handoff (updated 20 Dec 2026)

## Links

- PRD (live doc, source of `docs/PRD.md`): https://claude.ai/artifact/TuuwRJsMuY8gNprTEh8rsN
- Design canvas and clickable prototype (press Play on "Clickable prototype"): https://claude.ai/artifact/85B1oUazv29MbTT2FqHvJh. The same file is at `design/prototype/Prototype.dc.html`.
- **Design reference (v7, Ocean Explorer):** `design/prototype/ocean/Getaway_Ocean_v7.html`. Open it in a browser. Its README lists every screen and what's sample.
- Repo: https://github.com/Yash-Gawai/Getaway

## Where things stand

| Part | State |
| --- | --- |
| Product and design | PRD v2 is current. **Design moved to Ocean Explorer (v7) on 20 Dec:** 14 screens in light and dark, with the card-stack results, the passport editor, wallet, readiness, trip essentials and leave optimizer. It runs on 6 sample trips and replaces the 17 Dec v5 look (five-step home, carousel). The logic prototype is still v5: 527 places, 4 origins, direct only, INR/USD, groups up to 5 with any passport, hide places, show 3 more, add a second or third city in the same country. |
| Backend | The engine and API are built; 96 tests pass (P0-1 search budgeting included). It covers 4 origins, direct-only route check, catalog, hidden places, paging (offset/limit ≤3, has_more), INR/USD and groups. Multi-city is **not** in the backend. **Live data has never run:** the spike was blocked by the build sandbox's network, so SerpApi responses are untested. |
| Data | Catalog: 527 places, airport codes checked against OurAirports. Direct routes: from Wikipedia airline tables (read 7–14 Dec 2026), about 114 places reachable. Hand-verified visa rules for Indian passports: 11 rows (Malaysia before and after 1 Jan 2027, Vietnam, and from 20 Dec 2026 Thailand, Sri Lanka, Maldives, Nepal, Hong Kong, Kazakhstan, Bhutan, Oman). Sri Lanka and Oman still fail: no official processing time. Seasons: 12-month rows for the 21 reachable places that can clear entry (21 Dec 2026), each with a source; official for Vietnam, Nepal and Hong Kong, secondary (travel guides or news citing the met service) for the rest. Local costs: sourced rows for 9 places (21 Dec 2026: Bangkok, Phuket, Hanoi, Ho Chi Minh City, Hong Kong, Lantau, Kathmandu, Colombo, Kuala Lumpur), BudgetYourTrip averages plus airport transfer fares; still missing for the Maldives (sources are resort spending), Bhutan (needs the Sustainable Development Fee), Almaty, Krabi, Galle and Kandy. FX: sample 92.86 INR per USD (4 Dec). So live searches will return almost nothing until the data work in P0-3 is done. That's by design. |
| Android | A Kotlin + Compose app on sample data with editable dates, INR/USD and 5 travellers. **Behind both prototypes:** it uses an older redesign palette (replace it with Ocean Explorer), the old 7-destination sample with HYD only, and has no origin picker, hidden places, show more or multi-city. The APK workflow is manual only. |

## Architecture (the PRD's diagram, in words)

```
Android app ──POST /v1/search──▶ FastAPI (backend holds all keys)
                                   │
                                   ├─ free table checks: hidden → direct route → entry rules → passport validity → season
                                   ├─ paid searches (SerpApi, 6 h cache): nonstop fares → hotels (≥3 qualifying)
                                   ├─ cost model (upper estimate vs budget, INR internally, fx to the request currency)
                                   └─ rank (budget use + season, one per country) → page of 3 + exclusions with reasons
LLM (later): parses free text into the request and explains results. It never decides eligibility, maths or ranking.
```

## Decisions log

- **Unknown is fail; never pad; fewer than 3 is fine.** This is the core trust principle.
- **Android first** (Kotlin + Compose), with a Python FastAPI backend that holds all API keys.
- **Hotels only in v1:** 4.0+ by default (4.5+ optional), class any/3★+/4★+, 50+ reviews, at least 3 qualifying and free on the dates. Two people per room; each person's share = total × rooms ÷ people.
- **Group of up to 5, any of the 197 passports.** Non-Indian passports confirm they can re-enter India, or every trip is blocked with an explanation.
- **Budget in INR or USD,** per person or total. The engine works in INR; responses carry the fx rate and its date.
- **MVP origins are BLR, BOM, HYD, DEL, MAA (Chennai) and CCU (Kolkata), with direct flights only (Yash, 20 Dec 2026: Chennai and Kolkata added to v1).** Connections come later through verified hubs (the hub logic is still in `checks.py` but unused). The v7 prototype has all six; the backend route table, `build_places.py` and the live PRD still list four, so MAA and CCU routes need collecting with sources and dates.
- **The direct-route check runs first,** because it's free and it's the most common reason a place drops out.
- **Ranking is by best use of the budget** (upper estimate ÷ budget) plus a season penalty, with one place per country before repeats. The open question is whether to lead with the cheapest instead; it's a one-line change.
- **Been there / Not for me.** Hiding is per place, not per country, and stored on the device in v1 (no accounts). The ids are sent with each search and skipped before any check.
- **3 at a time, Show 3 more.**
- **Multi-city in one country:** at least 3 nights per city (two cities from 6 nights, three from 9). Fly in to the first city and home from the last if it has a direct flight home, otherwise return to the first, priced in. Road or rail under 350 km or from the same airport, otherwise a domestic flight. Nights are split evenly. An over-budget choice is allowed but labelled. **Prototype only for now.**
- **Malaysia:** visa-free for Indian passports until 31 Dec 2026; a visa is required from 1 Jan 2027 (hand-verified rule).
- **Vietnam e-visa:** we allow the embassy's upper figure, 30 working days plus a 2-day buffer.
- **Passport validity:** 6 months after the return date by default.
- **Design direction: Ocean Explorer (Yash, 20 Dec).** Keep v7's Home page as it is, including the ticket animation and the inline editors. Keep the results card stack and its flight animation. The teal/paper palette and v5's five-step home are retired.
- **Travellers on Home:** the counter defaults to 2 and passports are entered inline (same for all, or per traveller). Saved profiles are imported only when the user taps "Use profiles from passport wallet".
- **Free adjustments:** only the hotel class is free, because it reuses cached hotel results. Fewer nights or no checked bag change the fare and need a recheck.
- **Local tips and etiquette move into v1 (Yash, 20 Dec 2026).** The PRD listed food, souvenirs and etiquette as a non-goal; Trip details and Trip essentials now end with a short tips card per place. Prototype copy is sample and unverified; the real feature needs sourced, dated tips like any other data. Update the live PRD.
- **Add passport:** the US, UK, Japan and Schengen visa records apply to Indian passports only. Other passports see a "Returning to India" confirmation instead, matching the re-entry rule.
- **Domestic India trips:** the places (Goa, Leh, Port Blair) are in the catalog, but no domestic routes were collected, so they never show. Ask Yash whether the MVP should include them.

## Backlog, in priority order

### P0-1 Search budgeting (before any live run): implemented 16 Dec 2026, tests in `backend/tests/test_budget.py`

What was built:

- **Pre-rank, then batches of 6.** Places that pass the free checks are ordered by estimated within-budget first, then season fit, then estimated upper cost. The estimate is a rough fare by great-circle distance (`backend/app/data/airports.json`, from OurAirports) plus local costs. Hotels aren't estimated. The estimate never reaches a user or a check. They're priced 6 at a time (`PRICE_BATCH`), only until the page is filled.
- **Why not the cached fare:** the pre-rank deliberately uses static data only. If it used the cache, page 1 would change the order page 2 sees, and the pages would no longer line up.
- **Stable paging.** Each batch is ranked on real prices and appended after the earlier batches (one place per country carries across batches). So a later page never reorders an earlier one. A "show more" request re-prices the earlier batches from the 6-hour cache for free.
- **Close-to-budget trips wait** until every candidate is priced, to keep the rule that they come after every within-budget trip.
- **Nonstop at the source.** `fare_params` sends `stops=1`, which is nonstop only per SerpApi's google_flights docs, read 16 Dec 2026. The engine still keeps only `stops == 0`.
- **Caps.** `SearchMeter`: 12 paid searches per request, which is one fresh batch. `MonthlyCounter`: 250 a month in `.cache/usage.json`, or `SERPAPI_MONTHLY_LIMIT`; the spike counts against it too. Both are checked before each fetch, and cache hits are free. When a limit stops pricing, the batch it cut short isn't shown (no partial pass), and a note says so.
- **New response fields:** `searches_spent`, `unpriced` and `stopped_by` (`request_cap` | `monthly_cap`). `total_fits` now means the trips found so far. `has_more` is also true while places remain unpriced, so a "show more" page can come back short or empty. That's honest; it never pads.
- **Open:** the ₹4,000 + ₹4.5/km fare rule is a placeholder for ordering only. Revisit it with real fares after P0-2.

Original brief: today `search.py` prices every place that passes the table checks: up to about 100 places at 2 searches each per request. That would burn the 250-searches-a-month quota within a few runs.

- Pre-rank candidates on free data (sample fare estimate by distance or the cached fare, local costs, season), and price only the top *K* (start with 6) per request. Price more only when "show more" needs them.
- Ask SerpApi for nonstop flights directly (google_flights `stops` parameter; check the docs for the exact value) instead of filtering afterwards.
- Add a per-request cap and a monthly counter on the cache. Return a clear note when the cap is hit; never a partial "pass".
- **Done when:** tests show that no request spends more than the cap, page 2 reuses page-1 prices, and ranking stays stable.

### P0-2 First live spike (ask Yash before spending searches)

- Run `scripts/spike.py` for 2–3 date windows from HYD and DEL, on the 5 places that have sample season and cost data.
- Check the real SerpApi response shapes against `providers/serpapi.py` (fare fields, nonstop flag, hotel rating, reviews, class, total price), then fix the parsers and add fixture tests from saved responses.
- **Done when:** `spike_out/summary.json` answers the PRD's validation questions, and the parsers have tests built from real responses with the keys removed.
- Remind Yash to rotate the SerpApi key afterwards; it was shared in a chat.

### P0-3 Data for the ~114 reachable places (start with places served from DEL and BOM)

- **Entry rules (in progress, 20 Dec 2026):** batch 1 done, official pages only. Next: confirm Thailand's 30-day start date (Royal Gazette); find official ETA and Oman e-visa processing times; then Singapore, Japan, UAE, Qatar, Bahrain, Saudi Arabia, Indonesia, Mauritius, Philippines, Seychelles (official pages didn't confirm them). Conditional visa-on-arrival rules (for holders of US, UK or Schengen visas) need the engine to read the traveller's visas first. Season data followed on 21 Dec 2026; local costs followed the same day. Next blockers: the missing local costs above, the checked-bag estimate (flat INR 7,000 return from IndiGo's Lite-fare add-on, to replace with per-airline data) and the sample FX rate.
- **Entry rules:** verify on official sites for Indian passports first, then the common group passports, adding each to `visa_rules.json` with its source, `last_verified` date and validity dates. Build the verification queue: pairs that were asked for but unknown go to the top.
- **Seasons and local costs:** replace the samples; every row needs a source.
- **Direct routes:** re-check against airline schedules; give seasonal routes their date ranges instead of the "seasonal" status.
- **FX:** a daily USD/INR feed into `fx.json` with source and date; treat it as stale after 2 days.
- **Done when:** a live search from DEL for the default group returns real, verified trips, or excludes each place with a true reason.

### P1-4 Android matches v7 (design) and v5 (logic)

- **Theme:** Ocean Explorer tokens for light and dark (CLAUDE.md lists them), Fraunces for headings, DM Sans for body text. Bundle the fonts.
- **Screens, matching v7 one for one:** Home (with the ticket animation, the Fill parser and the inline editors for dates, budget, travellers and airport), Trip review, Checking, Results (card stack with the rail and plane animation, Show 3 more, Unlock timeline, Ready / Just out of reach, places that didn't clear), Trip details, Saved, My trips, Profile (with Hidden places), Passport wallet, Add passport, Readiness. Trip essentials and Leave optimizer can ship as screens with sample content.
- **Behaviour:** Been there / Not for me with Undo, stored in DataStore and sent as `been_to` and `not_interested`. Show 3 more (`offset` = `next_offset` while `has_more`; a page may come back short now that P0-1 prices in batches). Per-person caps where the tightest decides. India re-entry required for non-Indian passports. Origin picker. Respect reduced motion.
- **Data:** switch from `SampleData` to `POST /v1/search`, keeping a sample-data mode for demos. Show `stopped_by` notes when a search cap cuts pricing short. Close-to-budget trips go after the within-budget ones (a section in the stack or after it; ask Yash which).
- **Ask Yash before building:** the Add passport fields the engine doesn't use (date of birth, issue date, passport number, Scan).
- **Done when:** the app matches v7 screen for screen in light and dark, unit tests pass, and Yash approves an APK build.

### P1-5 Multi-city in the backend (after P0-1)

- Add a domestic route table per country (data with a source), per-leg fare search (counted against the search cap), extra hotel checks per city, and a response shape for a chain of cities, the legs and how you get home.
- **Done when:** the backend reproduces the prototype's options for Bangkok (Phuket, then Chiang Mai and Krabi) with real legs, and tests cover the open-jaw and return-to-first-city cases.

### P2 Later (from the PRD roadmap)

- Accounts and sync for hidden places
- Connections through verified hubs
- v1.1 mixed passports from one origin (mostly done), and v2 meet-ups from several origins
- Domestic India trips, if Yash wants them
- The LLM parser and explanations

## Known gaps and risks

- Wikipedia route tables can lag airline schedules. Sydney (DEL) and Namangan (DEL) are marked unconfirmed.
- Bishkek appears as BSZ in OurAirports, but airlines and Wikipedia use FRU; both are kept. Phnom Penh moved to KTI; PNH is kept as an alias. Ukraine's airports are closed, so its places always fail the route check.
- Nauru and Tuvalu have one place each.
- The prototype's fares, hotels and internal travel are sample estimates: fares by distance, hotels by country cost tier. Only 11 places have hand-written detail.
- v7's photos are hot-linked from Unsplash and its prices ignore the departure airport. Treat both as placeholders.
- Android debug builds are signed with a fresh key each time, so an install needs the old version removed first.

## Checking prototype behaviour

`node design/prototype/check_logic.js` runs the prototype's logic without a browser and prints results across:

- origins and budgets
- hiding and Undo
- show more
- multi-city
- the free-text parser

Use it to confirm the backend or Android matches. After changing `places_src.txt` or `direct_routes.json`, regenerate the prototype's data block with `python design/prototype/build_data.py path/to/airports.csv`.
