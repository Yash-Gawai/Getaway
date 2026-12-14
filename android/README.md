# Getaway Android app

Kotlin + Jetpack Compose. Starts once the backend's data spike confirms the sources (see the root README).

## Plan

- Single-activity Compose app, Material 3, light and dark themes from the design canvas tokens (warm off-white ground, deep teal accent, Bricolage Grotesque headings, Inter body).
- Screens: Home (request read back, travel preferences, passports), Thinking, Results (up to three cards), Trip detail (four sections, sticky price bar), Settings.
- Networking: Retrofit or Ktor client calling `POST /v1/search`; kotlinx.serialization models mirrored from `backend/app/models.py`.
- State: ViewModel + StateFlow per screen; no business rules in the app.
- "Check live flight price" and "Find hotels" open external links; the tap is the success event.
- Minimum SDK 26, target the latest stable SDK.

## Home screen inputs (match the prototype)

- Every field the parser fills can be edited: depart and return dates (date pickers), budget amount, each or total, and travellers.
- Budget currency: ₹ INR or $ USD. Send `budget` + `currency` to `/v1/search`; show amounts in the currency the response returns, with its `fx` rate and date.
- Passport picker per traveller: every country in the visa dataset (197), searchable. A passport with no verified rule still searches; the backend excludes trips with an honest "no verified entry rule" reason.
- Find is disabled when return isn't after departure, departure isn't after today, the trip is over 14 nights, or the budget is empty.
