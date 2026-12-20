# Ocean Explorer prototype (v7): the design reference

`Getaway_Ocean_v7.html` is a single self-contained page. Open it in a browser; at desktop width a screen picker sits beside the phone. It's Yash's Ocean Explorer design (exported from an outside design tool), with bug fixes and a few additions from 20 Dec 2026. Use it as the reference for how every screen looks, reads and moves. Light and dark are both in scope.

It runs on **sample data**. The six trips, their prices and the "missed" counts are illustrative. Don't copy those numbers into the backend. The real catalog, routes and rules are in `backend/app/data/`, and the v5 logic prototype (`../Prototype.dc.html`) shows the full behaviour.

## Screens

| Screen | Notes for the Android build |
| --- | --- |
| Home | Shadow-DOM component `LegacyHome` in the file. Ticket animation, free-text "Fill" parser, Dates / Budget / Travellers / From cards that open an inline editor, travel preferences, "Have leave days?", Find my trips, Surprise me. |
| Travellers editor (on Home) | Counter defaults to **2**. "Same passport for all" (one nationality + the earliest expiry) or "Different passports" (per traveller, up to 5). Non-Indian passports must answer the India re-entry question. Saved profiles are only imported when the user taps "Use profiles from passport wallet". |
| Trip review | A summary with Edit links. Blocks the search until passport details are complete. |
| Checking | Five-step animation (sample timing). |
| Trip results | Header from the request. Best fit / Lowest cost, Unlock timeline, "Plan around my days off", Ready / Just out of reach tabs. A **card stack** with the dotted flight rail and plane animation on swipe, **Show 3 more**, Trip reality check, and the places that didn't clear the checks. |
| Trip details | Price and breakdown against the group cap, flight, reality check, entry and safety checks, Recheck price (marked as paid searches), Save, **Been there / Not for me** (both hide the place, with Undo), free adjustment (only the hotel class is free; nights and bag need a fare recheck). |
| Saved, My trips | Saved comparison; a plan status timeline; remove with confirmation. |
| Profile | Passport profiles, per-person caps (the tightest one controls), spending profile, daily spend, room setup, **Hidden places** with "Show again". |
| Passport wallet, Add / Review passport, Readiness | Wallet list, a 3-step add flow, per-trip readiness. |
| Trip essentials, Leave optimizer | P2 features. Keep the screens; the logic is not in the backend. |

## State and storage in the file

- `S` is the app state. `LegacyHome.state` is Home's, synced into `S` by `sync()`.
- `localStorage` key `getaway-flowstep-ocean-android-v1` stores wallet, saved, plans, checklists, holidays, preferences and `hidden` (city → `been` | `notfor`).
- Request helpers: `tripDates()`, `ppl()`, `capPP()` (per-person cap, USD at the sample 92.86), `room()` (under/over the group cap).
- Results: `pool()` (not hidden, within cap, sorted), `sorted()` (paged by `S.shown`), `stack()`, `move()`.

## Known gaps (don't copy into the app)

- Photos are hot-linked from Unsplash, with tiny embedded fallbacks for two cities. The app needs bundled, licensed images.
- Fonts load from Google Fonts. Bundle them in the app.
- Sample prices ignore the departure airport, and trips have a single cost instead of a low–high range.
- Add passport asks for date of birth, issue date and passport number, and offers Scan. The engine uses none of these; **ask Yash** before building them (privacy cost).
- The theme toggle cycles System → Light → Dark.
