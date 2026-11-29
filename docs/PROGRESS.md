# PROGRESS

Each handover entry gives the task, date, agent, branch, files changed, tests run (command plus result), skills used, and blockers.

## OR-01 — 2026-11-29 — Orca
- Files: `.gitignore`, `.env.example`, `package.json`, `pnpm-workspace.yaml`, `AGENTS.md`, `CLAUDE.md`, `README.md`, `docs/IMPLEMENTATION_PLAN.md`, `docs/TASKS.md`, `docs/PROGRESS.md`
- Tests: none (config and docs only).
- Deferred docs: `PRD`, `ARCHITECTURE` and `TEST_PLAN` are covered by IMPLEMENTATION_PLAN §2/§4/§16, so no duplicates were made. `DESIGN_SYSTEM` (FE-01), `DATABASE_SCHEMA` (BE-02), `API_CONTRACT` (OR-02) and `ML_INTEGRATION` (BE-12) get written by their tasks.
- Blockers: the owner must supply the Postgres role/password, used locally in `.env`, before BE-02.

## DB setup — 2026-11-29 — Orca
- Ran `infra/db/create_database.sql` as postgres on the local PG18. Created role `tigaman` and the permanent DBs `tigaman` and `tigaman_test`, with `pgcrypto` and `citext` enabled and `public` owned by `tigaman`.
- Verified that a login as `tigaman` works on both DBs. `.env` was written locally (gitignored) with the DB URLs and a generated `JWT_SECRET`.
