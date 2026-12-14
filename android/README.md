# Getaway Android app

Kotlin + Jetpack Compose. Starts once the backend's data spike confirms the sources (see the root README).

## Plan

- Single-activity Compose app, Material 3, light and dark themes from the design canvas tokens (warm off-white ground, deep teal accent, Bricolage Grotesque headings, Inter body).
- Screens: Home (request read back, travel preferences, passports), Thinking, Results (up to three cards), Trip detail (four sections, sticky price bar), Settings.
- Networking: Retrofit or Ktor client calling `POST /v1/search`; kotlinx.serialization models mirrored from `backend/app/models.py`.
- State: ViewModel + StateFlow per screen; no business rules in the app.
- "Check live flight price" and "Find hotels" open external links; the tap is the success event.
- Minimum SDK 26, target the latest stable SDK.
