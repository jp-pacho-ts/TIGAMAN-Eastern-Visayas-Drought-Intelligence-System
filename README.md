# TIGAMAN — Eastern Visayas Drought Intelligence System

*Recognizing the signs before drought strikes.*

This is the prototype for the research project "Development of an ENSO-Based Meteorological Drought Prediction and Monitoring System for Selected Areas of Eastern Visayas". It is an academic decision-support tool, not an official forecast. Data in the prototype is **synthetic demonstration data** unless it is labelled otherwise.

## Requirements

- Node 20+ and pnpm (`npm i -g pnpm`)
- Python 3.12 through [uv](https://docs.astral.sh/uv/)
- PostgreSQL 18 running locally

## Local setup

Use PowerShell and native PostgreSQL 18 on Windows. Start at the repository root.

1. Run [the database bootstrap](infra/db/README.md) using `infra/db/create_database.sql`.
2. Run `cp .env.example .env` and fill in the database URLs and a fresh random `JWT_SECRET`. Use the `tigaman` role password in both URLs and percent-encode any URL-reserved characters in it. Keep `DATABASE_URL` on `tigaman` and `TEST_DATABASE_URL` on `tigaman_test`. Keep the local `.env` out of Git.
3. Install the API dependencies, migrate the application database, and load the demonstration data.

   ```powershell
   cd services/api
   uv sync
   uv run python -m alembic upgrade head
   uv run python -m app.seed
   ```

4. Create the local administrator and enter the password twice when prompted.

   ```powershell
   uv run python -m app.create_admin --email admin@example.test --display-name "Local administrator"
   ```

5. Start the API from `services/api`.

   ```powershell
   uv run python -m uvicorn app.main:app --reload --port 8000
   ```

6. In a separate PowerShell window at the repository root, start the web app.

   ```powershell
   pnpm install
   pnpm dev:web
   ```

Windows Application Control can block Python console-script launchers.
Use the `python -m` commands above. Keep the `LIBPQ_DIR` value quoted in
`.env`, for example `LIBPQ_DIR="C:/Program Files/PostgreSQL/18/bin"`. The
API uses the native PostgreSQL `libpq.dll` from that directory.

The backend bootstrap was checked against a temporary local PostgreSQL 18
instance. The interactive administrator password prompt is unverified.

For a production build, run `pnpm --filter web build` and then
`pnpm --filter web start`. Both were checked in INT-01.

## End-to-end tests

Run `pnpm exec playwright install chromium` once. Then run `pnpm test:e2e` from the repository root.
The suite builds the web app and starts it on port 3100. It starts the API on
port 8100 against `TEST_DATABASE_URL` only. It migrates and seeds `tigaman_test`
before the run, and it empties that database again afterwards, because the API
pytest suite expects it empty.

Docs: `docs/IMPLEMENTATION_PLAN.md`, `docs/TASKS.md`, `docs/PROGRESS.md`.
