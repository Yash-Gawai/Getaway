# Getaway — Android app (sample data)

A working Kotlin + Jetpack Compose app that runs the trip checks on sample data, so you can use the flow end to end before the backend is live.

## Get the app

- **Phone:** open the repo's Releases page and download `getaway-sample.apk` from **Getaway sample app (latest build)**. Allow installs from your browser when Android asks. Needs Android 8 or newer.
- Builds run only when the `Android APK` workflow (`.github/workflows/android.yml`) is started by hand. Each build is signed with a fresh debug key, so uninstall the old one before installing a new build.
- **Android Studio:** open the `android/` folder and run `app`. From a terminal: `./gradlew assembleDebug` (JDK 17).

## What works

- Dates with date pickers. Trips run 1–14 nights and must leave after today.
- Budget in ₹ INR or $ USD, per person or total. Every amount follows the chosen currency, using a sample dated rate.
- Up to 5 travellers, each with their own passport (all 197 in the visa dataset, searchable). Non-Indian passports confirm they can re-enter India.
- Hotel rating 4.0+/4.5+, hotel class, and checked bag, under Travel preferences.
- Results: up to 3 trips, never padded. Each card shows cost range, visa badge for the whole group, season and why it fits. Fewer than 3 come with the reason; none comes with one change to try.
- Surprise me, trip detail (entry rules per passport, passport validity, route, season, cost breakdown, hotels, day sketch), and a link to Google Flights.
- Light and dark theme, following the phone.

## Rules it keeps

Same as the backend: an unknown entry rule means the trip is left out. That covers any passport without a sample rule (only India, UK and Singapore have them) and an e-visa that can't arrive before departure. Costs use the upper estimate against the budget.

## Design

The look follows the premium redesign from Dec 2026: serif headings, warm canvas, teal and mint, small destination illustrations. It shows the essential inputs first, with preferences tucked away, and leads with cost on cards. We didn't take its single passport, INR-only budget, hostel/villa stays, flat ±% cost range, or "verify" badges on unverified trips, because they conflict with the product rules above.

## Layout

```
app/src/main/java/com/getaway/app/
  engine/Engine.kt        trip checks: entry, re-entry, dates, hotels, budget, ranking
  data/SampleData.kt      7 destinations, sample visa rules, sample fx rate
  data/Countries.kt       197 passports
  ui/                     Home, Thinking, Results, Detail, theme, components
app/src/test/.../EngineTest.kt   regression cases (run in CI)
```

## Next

Swap `SampleData` for calls to `POST /v1/search` on the backend: same request fields (`origin_airport` BLR/BOM/HYD/DEL, `budget`, `currency`, `travellers[]`, dates, hotel filters, `checked_bag`). Then show the response's `fx` and `checked_at`.

To match the prototype (not built into the APK yet):
- **Been there / Not for me** on each card and on trip detail. Keep the ids on the device (DataStore) and send them as `been_to` and `not_interested` with every search. A "Hidden places" screen lists them with Unhide. Show Undo right after hiding.
- **Show 3 more**: call again with `offset` = `next_offset` while `has_more` is true. Never pad a page.
- Origin picker (4 airports) and direct-only results.
