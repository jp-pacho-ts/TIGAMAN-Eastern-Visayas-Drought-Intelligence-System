# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

The primary users are farmers and the general public in Eastern Visayas: Biliran, Eastern Samar, Leyte, Northern Samar, Samar and Southern Leyte. Their job is to find out whether their province is in drought now and whether drought is likely next month, in plain language. Secondary users are the master's thesis panel and the researchers, who need to see the method, the data provenance and the model status. Administrators are the research team, and they manage datasets and demonstration predictions.

## Product Purpose

TIGAMAN means "sign" or "indicator" in Waray, and its tagline is "Recognizing the signs before drought strikes." It shows monthly rainfall, SPI-3 drought severity and the ENSO (ONI) state for each province. It also shows an experimental one-month-ahead drought prediction from two models: a Decision Tree classifier and a KNN regressor. It succeeds when a non-expert can read their province's drought status and outlook correctly, and when the panel can trace every number to its source.

## Positioning

TIGAMAN is a localized, ENSO-informed drought outlook for Eastern Visayas at province level, built as academic research. It is not an official forecast, and it does not replace PAGASA or emergency advisories.

## Operating Context

During the prototype phase it is mostly shown on a laptop, and often projected during the thesis defence. Phone layouts must still work, because public users are on phones. It is an installable PWA with basic offline support. It runs fully locally: local PostgreSQL, a FastAPI backend and a Next.js frontend.

## Capabilities and Constraints

- Pages: Dashboard, Monitoring map, Predictions, Analytics, Evaluation, Methodology, Reports, plus an Admin area (datasets/CSV import, predictions, models, activity).
- Drought classes are defined by SPI-3: 0 No drought (> -1.0), 1 Moderate (-1.5, -1.0], 2 Severe (-2.0, -1.5], 3 Extreme (≤ -2.0). Missing data is its own state and is never shown as "no drought".
- All data in the prototype is synthetic demonstration data, and it must be labelled that way. Predictions come from a deterministic mock provider until the real models are trained.
- Model agreement is not a confidence score. Evaluation metrics stay "awaiting evaluation" until real results exist.

## Brand Commitments

- The name is TIGAMAN and the tagline is "Recognizing the signs before drought strikes." Do not use the old "Amihan" branding.
- Tone: institutional, credible, regional. The UI copy uses plain language for the public, with scientific terms (SPI-3, ONI) explained rather than hidden.
- The logo is an original, simple mark that works in monochrome and at favicon size.
- Visual direction (owner choice, 2026-11-29, after an alternatives round): the brief's forest-green GIS dashboard, done straight. Primary #17382E, secondary #426B57, background #F5F6F2, surface #FFFFFF, text #202923 / #66736B, border #DDE3DD, Geist type. No gradients, glass, glow or hero sections; the app opens straight into the dashboard.
- Quality bar (owner-named): PAGASA / Climate.gov, US Drought Monitor, Windy / Ventusky, Linear / Vercel dashboard.

## Evidence on Hand

- Real province boundaries: `data/boundaries/eastern-visayas.geojson` (geoBoundaries, CC BY 3.0 IGO, attribution required).
- No real observations, model outputs or metrics yet. None may be fabricated.

## Product Principles

1. The answer first: "Is my province in drought, and what about next month?" comes before charts.
2. Every number shows where it came from, and whether it is observed, predicted, synthetic, stale or missing.
3. Plain words alongside the scientific ones; severity is always shown as text plus colour, never colour alone.
4. Be honest about uncertainty: an experimental prediction is labelled as experimental.

## Accessibility & Inclusion

WCAG 2.2 AA. It must stay legible when projected, which means high contrast and no hairline-only cues. It must be colour-blind safe, with severity carrying a label as well as a colour. Keep the English plain.
