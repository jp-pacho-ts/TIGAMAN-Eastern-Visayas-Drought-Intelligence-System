# TIGAMAN — Eastern Visayas Drought Intelligence System

*Recognizing the signs before drought strikes.*

This is the prototype for the research project "Development of an ENSO-Based Meteorological Drought Prediction and Monitoring System for Selected Areas of Eastern Visayas". It is an academic decision-support tool, not an official forecast. Data in the prototype is **synthetic demonstration data** unless it is labelled otherwise.

## Requirements

- Node 20+ and pnpm (`npm i -g pnpm`)
- Python 3.12 through [uv](https://docs.astral.sh/uv/)
- PostgreSQL 18 running locally

## Setup

Setup steps are completed in task BE-10. See `AGENTS.md` → Commands.

1. `cp .env.example .env` and fill in the values.
2. Create the role and databases `tigaman` and `tigaman_test` in your local Postgres.
3. Start the API, then the web app (see `AGENTS.md`).

Docs: `docs/IMPLEMENTATION_PLAN.md`, `docs/TASKS.md`, `docs/PROGRESS.md`.
