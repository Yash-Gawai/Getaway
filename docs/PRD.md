# Getaway — PRD v2

Dec 12, 2026 · @Yash

## Summary

Getaway is an Android app that returns up to three trips an Indian passport holder can actually take from Bengaluru, Mumbai, Hyderabad or Delhi: a fare and total cost inside budget, entry rules that fit the travel dates, and a season worth going in. Google Flights tells you where you can fly cheaply; Getaway tells you where you can realistically go.

v2 changes the product's level of certainty, not its shape, and makes v1 an Android app instead of mobile web. The three-card answer, Surprise me and the warm visual design stay.

| Area | v1 | v2 |
| --- | --- | --- |
| Results | Three trips every time | Up to three; never pad a slot to fill the layout |
| Visa | Static badge per country | Rule with effective dates, checked against the entry date |
| Visa timing | Single processing figure | Conservative range plus holidays and a buffer |
| Transit | Warning on the card | Only direct flights from the four MVP origins can appear |
| Trip length | "5 days" | Nights, plus usable days from flight times |
| Cost | One estimated total | Range with sources; budget checked against the upper end |
| Inputs | Everything on Home | Four core inputs; the rest under Travel preferences |
| Coverage | 40–60 destinations | 10–15 destinations with verifiable data |
| Metric | Booking-link taps | Qualified trip selection rate, guarded by an eligibility error rate |

## Product principle

> Getaway never prioritises an attractive recommendation over a trustworthy one. When eligibility, price or route feasibility cannot be verified, the product says so instead of hiding it.

What this means in practice:

- An uncertain eligibility result never becomes a positive badge. It becomes "Check first" or the trip is excluded.
- Fewer than three results is a valid answer. Relaxing a hard filter is something the user chooses, never something the system does quietly.
- Every visa fact and price carries its source and how old it is.
- The model explains and parses. Rules, budget maths and ranking are deterministic code.

## Problem, users and goals

Finding a cheap fare is solved; finding one you can actually take is not. An Indian passport holder still checks, destination by destination: visa type, whether the visa can be issued before departure, transit rules on the layover, passport validity, season, and the real total once bags, stay and local costs are added.

**Primary user:** a working professional in Bengaluru, Mumbai, Hyderabad or Delhi with 3–7 free days at short notice, alone or with a small group, who wants options in under a minute.

**Secondary user:** the same person wanting to be surprised, within budget and visa limits.

**Goals**

1. Up to three trips per request, each passing budget, dates, entry rules, passport validity and route checks.
2. Every visa fact and price shown with its source and age.
3. A Surprise me mode that is fun but never suggests a trip the user cannot take.

**Non-goals for v1:** booking or payments (links out only); hotel listings or comparison; full itineraries; nearby-city or multi-city routing; food, souvenir and etiquette guides; community feedback; group voting; price tracking; accounts; passports other than Indian; origins other than the home airport.

## Core flow and screens

The product is one request and one answer, in four stages.

1. **Tell Getaway your constraints.** Four core inputs: dates or trip length, budget (each or total, in ₹ INR or $ USD), travellers, home airport (from settings). Mood, season, hotel rating and class, checked bag and daily spend sit under **Travel preferences**. Free text such as "4 of us, 20–25 Jan, ₹50k each" is parsed into those fields and shown as editable chips before searching.
2. **Find feasible trips.** A progress line names each check: fares, entry rules, seasons. Target under 20 seconds.
3. **Compare up to three.** Each card answers can I go, can I afford it, is it worth going then. Order on the card: destination, estimated total (upper end), eligibility, flight, season, one-line reason.
4. **Verify and continue.** Trip detail in four sections: Overview, Can I go?, What will it cost?, What can I do? A sticky bar shows the estimate and **Check live flight price**, with a note that this does not confirm stay availability or entry. After returning, a one-tap prompt asks whether the live price was close.

| Screen | States to design |
| --- | --- |
| Home | Empty; parsed request to confirm; invalid (past dates, budget too low) |
| Thinking | Normal; slow (over 20 s); failed with retry |
| Results | Three; fewer than three with the reason; none with relaxations worked out from real candidates; stale prices |
| Trip card | Visa-free; on arrival; e-visa with conservative range; check first; season peak, shoulder, low |
| Trip detail | Price over 24 h old; visa rule over 90 days since verified; rule changing before travel |
| Settings | Asked only when a search needs it: home airport, passport expiry (full date), currency |
| Surprise me | Mood reveal; reroll with the same filters |

## Feasibility engine

A trip can appear only if every check below passes for the actual entry date. Each check returns pass, fail or unknown; unknown is treated as fail for ranking and shown as "Check first" only when the user asks to see near misses.

**Visa rules have effective dates.** Each rule stores passport, destination, type, valid from, valid until, processing range, fee, source URL and last verified date. The engine picks the rule in force on the entry date, not today's rule.

| Destination | Rule | Travel dates | Result |
| --- | --- | --- | --- |
| Malaysia | Visa-free until 31 Dec 2026 | 20–25 Dec 2026 | Visa-free |
| Malaysia | Visa required from 1 Jan 2027 | 20–25 Jan 2027 | Visa needed; excluded unless it can be issued in time |
| Vietnam | e-visa, processing range | 20–25 Jan 2027 | Pass only if the upper processing bound plus buffer fits |

Malaysia's exemption for Indian passports ends on 31 December 2026 ([Business Standard, 19 Nov 2026](https://www.business-standard.com/immigration/malaysia-s-visa-free-facility-for-indians-tourists-to-end-on-dec-31-126111900259_1.html)). This is the first regression test.

**Processing time is conservative.** Use the slowest official figure, add destination public holidays and a buffer of 2 working days. Vietnam's immigration department quotes 3 working days, but its New Delhi embassy says 5–30 working days ([Zurich Kotak summary](https://www.zurichkotak.com/knowledge-center/travel-insurance/vietnam-visa-processing-time)); v1 uses the embassy figure until real-world data says otherwise.

**Passport validity.** Each destination stores its validity rule (for example 6 months beyond entry). The user's expiry date is a full date; month-only input is treated as the first of that month. Groups use the earliest expiry, and all travellers are assumed to hold Indian passports.

**Routes.** the MVP shows direct (nonstop) flights only, from four origins: Bengaluru (BLR), Mumbai (BOM), Hyderabad (HYD) and Delhi (DEL). A place passes only if one of its airports has a listed, active direct route from the chosen origin on the departure date. Seasonal or unsourced routes count as unknown, and routes that start later are left out until they start. This is a free table lookup, so it runs before any paid search. Connections come back after the MVP, through hubs whose transit rules are verified. Two feasible trips beat three where one could be refused boarding.

**Arrival requirements.** Mandatory pre-arrival forms (such as a digital arrival card) are stored per destination and shown as a step, not a blocker.

## Trip length and cost confidence

**Trip length.** Dates are shown as nights plus usable days: "20–25 Jan 2027 · 5 nights · \~4 days". Usable days come from flight times: a day counts if the traveller lands before 12:00 or leaves after 18:00. Stay cost uses nights; the sketch uses usable days.

**Cost is a range.** Each line has its own confidence; the range is the sum of each line's low and high, never a flat percentage.

| Line | Source | Shown as |
| --- | --- | --- |
| Flight | Cached fare | Single figure with "seen X h ago" |
| Checked bag | Airline charge if known, else route estimate | Figure, marked estimate when not verified |
| Stay | Live hotel prices for the exact dates, hotels that pass the quality bar | Range: cheapest to 5th-cheapest qualifying hotel, split by rooms |
| Daily spend | User's limit or destination estimate | Single figure |
| Visa | Official fee converted to INR | Single figure |
| Transfers | Destination estimate | Single figure |
| Insurance | Typical premium | Single figure, marked optional |
| Forex markup | Depends on card | Range: zero to \~4% of spend |

**Budget check uses the upper end.**

- **Within budget:** upper estimate fits. Shown normally.
- **Close to budget:** midpoint fits but the upper end does not. Shown only if fewer than three trips are within budget, labelled "Close to budget".
- **Over budget:** excluded.

**Currency.** The budget can be entered in Indian rupees or US dollars. The engine works in rupees, since fares and hotels come back in rupees; results are shown in the currency the person chose, with the rate and its date on screen. In v1 the rate comes from a dated file that must be refreshed daily before launch; a stale rate counts the same as any stale data. A dollar budget is converted at the stated rate; card markup stays in the forgotten-costs line as forex.

Cards show "Up to ₹X each"; trip detail shows the full range and each line. Group totals use lakh formatting (₹1,84,800).

## Stays: hotels only in v1

v1 prices and checks real hotels for the exact dates. Homes, villas and hostels come later, once hotel data is proven.

**A hotel qualifies only if it:**

- has a price for the exact check-in and check-out dates (treated as available, with "checked X h ago");
- has a Google guest rating of 4.0 or higher out of 5;
- has at least 50 reviews;
- meets the user's hotel class filter, if set.

**User filters:** guest rating 4.0+ (default) or 4.5+; hotel class any (default), 3★+ or 4★+. Guest rating and hotel class are separate filters.

**Rooms and cost:** 2 people per room; rooms = travellers ÷ 2, rounded up. Each person's stay share = hotel total for the dates × rooms ÷ travellers. The stay range runs from the cheapest qualifying hotel to the 5th-cheapest.

**Hard filter:** a destination needs at least 3 qualifying hotels free on the dates. Otherwise it is excluded, with the reason shown ("Only 1 hotel rated 4.0+ is free on these dates").

**When to search:** only for the 3–5 destinations that already pass entry, passport, route and season checks, to protect the search quota. Results are cached per destination and dates.

**Outbound link:** "Find hotels" opens Google Hotels for the destination and dates, with the same rating and class filters applied.

## Recommendation logic

Hard filters decide what can appear; scoring and randomness only decide the order.

1. **Filter:** entry rule passes for the entry date, passport validity passes, route is direct or verified single-ticket, upper cost estimate fits budget, trip fits the dates, no hard season warning (typhoon, peak monsoon, closures), at least 3 qualifying hotels free on the dates.
2. **Score the rest:** total cost against budget, season fit for the chosen mode, mood match, flight time and stops.
3. **Return up to three.** If fewer pass, say which check removed the next-best candidate and offer relaxations computed by re-running the search with that one constraint changed.
4. **Reason line:** one line built from facts already checked, such as "Shoulder season, e-visa fits with 9 days to spare". No fare-versus-typical claims until there is at least 90 days of price history per route.

**Season modes:** Best time (peak or shoulder with good weather), Shoulder (default), Cheap & quiet (low season, hard-warning destinations still removed).

**Group stay:** hotels only, 2 people per room; see Stays above for the quality bar and cost rule.

**Exclusion counts:** each excluded destination gets one primary reason, in this order: direct route, entry rule, passport, season, fares, hotels, budget (cheapest checks first, so paid searches run only for destinations still in). Counts on the no-results screen are then mutually exclusive.

**Variety:** the three cards come from three different countries where possible. A second place in the same country only fills a slot nothing else can.

**Three at a time, more on request:** results come in pages of three. "Show 3 more" brings the next three that pass every check, in rank order, until none are left. A short last page stays short; we never pad.

**Been there / Not for me:** every card and trip detail has both actions. Either one hides the place from all future searches, with Undo right away and a Hidden places list to bring it back. Hidden places are skipped before any check, so they never cost a search. In v1 the list lives on the device (no account) and is sent with each search. Marking is per place: hiding Singapore doesn't hide Sentosa. "Been there" is kept separate from "Not for me" because it can later feed taste and "places you've been".

**Add a city in the same country:** offered on trip detail when the trip is long enough, at a minimum of 3 nights per city. That means two cities from 6 nights and three from 9; a move between cities costs about half a day, so shorter splits leave too little time. Short trips get a hint instead ("Stay 6+ nights to add a second city"). Every option shows:

- **How you get there:** by road or rail under 350 km or from the same airport, otherwise a domestic flight with its own bag allowance.
- **How you get home:** if the last city also has a direct flight to the origin, fly in to the first city and home from the last, with no backtracking. If not, the plan says you return to the first city, and that leg is priced in.
- **What it adds per person,** and whether the trip still fits the budget. An over-budget choice stays available, clearly marked, because the user asked for it.

One country means one entry, so the visa check doesn't change. Each added city still needs 3 hotels that pass the filters, or it shows as not available. Nights are split evenly. The result is a route timeline, a combined cost breakdown and a day plan in which travel days are marked.

Backend (later): domestic legs need a domestic route table and fare searches per leg, so this stays a prototype feature until search budgeting is in place.

**Surprise me:** pick at random, weighted by score, from the trips that pass every filter (up to 10); choose and name a mood if none is given; don't repeat the last 6 picks; reroll keeps the same filters.

## Data sources and trust rules

Prices are cached and visa rules change, so every fact carries its age and where to confirm it.

| Data | v1 source | UI must show |
| --- | --- | --- |
| Fares | Google Travel Explore via SerpApi (free tier 250 searches a month); Travelpayouts cached prices as fallback | "Price seen X h ago"; Check live price before booking |
| Bag charges | Airline fare rules where available; route estimate otherwise | Verified or estimate |
| Visa rules | Prepared table with effective dates, checked against official government sites | Type, processing range, valid until, last verified, official link |
| Passport validity | Prepared table per destination | Rule and pass or fail for the user's date |
| Routes | Direct routes per origin, from each airport's airline table, re-checked against airline schedules. Transit rules come later with connections. | Only listed, active direct routes appear |
| Seasons | Prepared monthly table | Season badge; hard warnings in detail |
| Stay prices | Google Hotels via SerpApi, for the exact dates and group size; cached per destination and dates | Range from real hotels, rating, "checked X h ago" |
| Daily, transfer, insurance costs | Prepared table per destination | Marked estimate |
| Reasons and sketch | Claude, using only the data above | Sketch marked as a suggestion |

**Rules**

- A fare older than 24 hours is marked stale.
- A visa rule not verified in 90 days shows "Check before you plan" and cannot earn a positive badge.
- A rule with a known end date inside the next 60 days shows that date on the card.
- The app never states a visa fact or price without its source.

**Before building:** test whether SerpApi and Travelpayouts each return the specific dates, itinerary and stops, bag conditions and a usable outbound link. They are not interchangeable until that is proven.

## Architecture

*Diagram: Rules and maths are code; the model only parses and explains (v1 architecture · request to three cards)*

Only the parser and the explanation layer use the model. Eligibility, budget maths and ranking are code, so every regression case can run as a test.

## V1 scope

| Feature | V1 | Note |
| --- | --- | --- |
| Home airport, Indian passport | Yes | Defines search and eligibility |
| Exact dates or trip length | Yes | Flexible dates limited to ±2 days |
| Budget each or total in INR or USD, travellers | Yes | Changes every total |
| Hotel rating and class filters, daily spend | Yes | Hotels only; homes, villas and hostels later |
| Checked bag | Yes | Verified charge or marked estimate |
| Date-aware visa rules and processing | Yes | Core differentiator |
| Passport validity | Yes | Core differentiator |
| Routes | Limited | Direct flights only, from BLR, BOM, HYD or DEL |
| Season suitability | Yes | Prepared table |
| Up to three recommendations | Yes | Never padded |
| Surprise me | Yes | Same filters as search |
| Arrival forms for the chosen trip | Yes | One line per destination, official link |
| Critical local laws and banned items | Limited | Only verified, high-impact items |
| Detailed itineraries, nearby cities | No | Later: country-aware expansion |
| Food, souvenirs, etiquette | No | Not core to feasibility |
| Community feedback, group voting | No | Needs accounts and moderation |
| Price tracking | No | Needs monitoring |
| Booking and payment | No | Outbound links only |

**Coverage:** a catalog of 527 places, 2–3 for each of the 197 passport countries plus Hong Kong (one each for Nauru and Tuvalu). Airport codes are checked against OurAirports. About 114 places have a direct flight from at least one of the four origins (Delhi about 98, Mumbai 75, Bengaluru 47, Hyderabad 35). The rest stay in the catalog for when connections arrive. A reachable place still needs a verified entry rule, season data and local costs before it can show.

## Metrics

**North star: qualified trip selection rate.** The share of completed searches where the user opens a trip that passed every required check and taps through to its live price. Validate it against the post-visit feedback prompt.

**Guardrail: incorrect eligibility rate.** Trips shown as feasible that were not, found by regression tests and user reports. Target zero; never traded for click-through.

| Metric | What it measures |
| --- | --- |
| Searches with at least one feasible trip | Coverage |
| Time to first result | Speed (target under 20 s) |
| Trip detail open rate | Relevance |
| Live price click-through | Booking intent |
| Estimated vs live price error | Budget reliability |
| No-result recovery | Searches that succeed after a suggested relaxation |
| Surprise me rerolls per selection | Engagement, read with selection rate |
| "Was this price close?" yes rate | Perceived accuracy |

## Validation and phases

Run two cheap tests in parallel before building the full UI: a concierge test (is feasibility the real pain?) and a data spike (can the sources deliver it?).

**Concierge test.** 10–15 Indian travellers who booked or are weighing an international trip send dates, budget, origin and group size. Build Getaway-style answers by hand from verifiable data, then compare with how they would search on Google Flights, Skyscanner and visa sites.

| Hypothesis | How to test |
| --- | --- |
| Feasibility is a bigger struggle than discovery | Interviews with recent international travellers |
| Three options are enough | Watch whether people ask for more |
| Transparent estimates build trust | Cards with and without cost assumptions |
| Visa checks raise confidence | Behaviour around official links |
| Groups value per-person and group totals | Solo vs group sessions |
| Surprise me drives exploration | Selection rate and rerolls |

**Regression cases (must always pass)**

- Malaysia, Indian passport, entry 20 Jan 2027: not visa-free.
- Vietnam e-visa, departure in 4 working days: excluded.
- Passport expiring 4 months after return, destination needing 6: excluded.
- Cheapest fare via an unverified self-transfer: excluded.
- Trip fits on fare alone but not once bag, stay and transfers are added: excluded or "Close to budget".
- Rule ending between booking and departure: the rule in force on the entry date is used.

**Phases**

1. **Discovery:** interviews and hand-made recommendations. Done when users show they value feasibility-first answers.
2. **Data feasibility:** fare search, rule tables and cost models for the places reachable directly, starting with the most-served routes. Done when every regression case passes.
3. **Core MVP:** Home, Results, Trip detail, settings, no-result states.
4. **Personalisation:** flexible dates, group preferences, Surprise me refinements.
5. **Validation:** usability tests, regression suite in CI, estimate-vs-live price comparisons.

## Roadmap: group trips

Groups come in two modes, built in order of cost. A group is up to 5 travellers, each with their own passport. Both keep the core rule: a trip appears only if every traveller can go.

| Mode | Release | What changes | Cost |
| --- | --- | --- | --- |
| One origin, mixed passports | v1.1 | Visa checks per passport; one fare search | Verification grows with each passport × destination pair users ask for |
| Different origins and passports, meet up | v2 | Fare search per origin, budgets per sub-group, fairness ranking | Search quota × origins; more visa data |

**Data model from v1:** store passport, origin and budget per traveller from the first release, even though v1 has one origin and Indian passports only. Groups then need no rewrite.

### v1.1: one origin, mixed passports

Friends who are together in one city but hold different passports (for example Indian, Singaporean and British, all in Hyderabad) plan one trip.

- **Input:** up to 5 travellers, each picking their own passport from any of the 197 in the visa dataset.
- **Eligibility:** each destination is checked against every passport for the entry date. Any fail or unknown removes the trip.
- **Binding visa:** the slowest visa sets the group's apply-by date.
- **Return to origin:** each non-local passport must be able to re-enter the origin country. Ask once per passport ("Can you re-enter India after the trip?"); OCI cards and multiple-entry visas pass, single-entry visas fail.
- **Card:** the visa badge shows the group's worst case ("e-Visa for 2 of 4 · apply by 20 Jan").
- **Detail:** "Can I go?" lists each passport with its own rule, steps, fee and official link.
- **Cost:** visa fees differ per passport; the per-person table shows the range.
- **Passports supported:** any passport. Rules come in two layers: hand-checked rules with effective dates override the visa-requirements dataset (CC BY 4.0), whose rows count as unverified unless dated within 90 days. Every passport × destination pair that a search needs but can't verify goes into a verification queue, so the most-requested pairs get checked on official sites first.

### v2: different origins, meet up

Friends in different cities and countries (for example Hyderabad, Singapore, London) pick one place to meet.

- **Fares:** one search per origin; candidate destinations must be reachable from every origin.
- **Budgets:** each sub-group sets its own budget and currency.
- **Fairness:** rank by the highest per-person cost any sub-group pays, not the overall cheapest; show each sub-group's cost in its own currency.
- **Timing:** prefer destinations where arrivals land within a few hours of each other.
- **Limit:** up to 3 origins at launch.
- **Competition:** multi-origin meet-up search exists (Midway, Betweengs, MeetPoint); Getaway's edge is checking entry for every passport.

### Platform

v1 ships as an Android app. The feasibility engine, fare and hotel searches, caching and API keys live on a backend; the app calls it and never holds third-party keys.

## Open questions

- [ ] Which of the \~114 directly reachable places get verified entry rules, season data and local costs first?
- [ ] When do connecting flights return, which hubs go first, and who maintains the route table and transit rules?
- [ ] Does the free SerpApi tier cover fares plus 3–5 hotel searches per request, or is a paid plan needed from day one?
- [ ] Can either fare source return bag conditions, or is the bag line always an estimate?
- [ ] How often must the visa table be re-verified: monthly, or on news alerts?
- [ ] Should "Close to budget" trips show by default or only behind a toggle?

## Sources

- [Malaysia's visa-free facility for Indian tourists to end on Dec 31](https://www.business-standard.com/immigration/malaysia-s-visa-free-facility-for-indians-tourists-to-end-on-dec-31-126111900259_1.html), Business Standard, 19 Nov 2026
- [Vietnam visa processing time for Indians](https://www.zurichkotak.com/knowledge-center/travel-insurance/vietnam-visa-processing-time), Zurich Kotak, updated 17 Aug 2026
- [Google Hotels API](https://serpapi.com/google-hotels-api), SerpApi: hotel and vacation-rental results for given dates
- [Google Hotels Properties API](https://serpapi.com/google-hotels-properties), SerpApi: rate per night, total rate, rating and reviews per property
- [Demand API prerequisites](https://developers.booking.com/demand/docs/getting-started/prerequisites), Booking.com: requires a Managed Affiliate Partner contract, so not used in v1
