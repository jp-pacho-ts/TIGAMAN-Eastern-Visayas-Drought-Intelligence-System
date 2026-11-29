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

## BE-01 — 2026-11-29 — Codex — `be/BE-01`

- Added the Python 3.12 pin, `pyproject.toml`, and `uv.lock` under `services/api`. Added the FastAPI entry point, versioned health route, settings, response models, exception handlers, SQLAlchemy connection probe, and API tests.
- Settings read the worktree-root `.env` when present. `CORS_ORIGINS` accepts comma-separated origins. The health payload uses `data.version` and `data.database`, and missing database configuration reports `unavailable` with HTTP 200. OR-02 can use this payload when drafting the shared contract.
- From `services/api`, `uv run pytest` reported 9 passed, `uv run ruff check` reported all checks passed, and `uv lock --check` exited 0. Database tests used a mock engine and a missing URL.
- Skills used include Superpowers writing-plans, executing-plans, test-driven-development, systematic-debugging, and verification-before-completion. The approved implementation plan supplied the design, and T3 had already provisioned the isolated worktree. Consulted official FastAPI and Pydantic Settings documentation.
- Blockers. None for BE-01. The live database was outside this worktree's verification. Run the scaffold with `uv run uvicorn app.main:app --reload` from `services/api`.

## BE-03 — 2026-11-29 — Codex — `be/BE-03`

- Added `packages/climate/.python-version`, `pyproject.toml`, `uv.lock`, `README.md`, `src/tigaman_climate/__init__.py`, and `tests/test_climate.py`. Updated the BE-03 task row to REVIEW.
- The package reads the shared drought contract directly from the checkout. The README documents the editable uv path dependency for a future API consumer.
- From `packages/climate`, `uv run python -m pytest` reported 31 passed, `uv run ruff check` reported all checks passed, and `uv lock --check` exited 0. A separate Python 3.12 uv project imported the editable path dependency and read the contract while running outside the checkout.
- Skills used include Superpowers writing-plans, executing-plans, test-driven-development, systematic-debugging, and verification-before-completion. The supplied specification defined the design, and T3 provided the isolated worktree. Cross-agent review is pending.
- Blocker. Windows Application Control blocked the generated launcher used by `uv run pytest` (OS error 4551). Running pytest as a Python module verified the suite.
## BE-02 — 2026-11-29 — Codex — `be/BE-02`

- Added the eight typed models in `services/api/app/db/models.py`, the Alembic configuration and initial revision under `services/api`, PostgreSQL tests in `services/api/tests/test_schema.py`, the pytest marker in `services/api/pyproject.toml`, and the reference in `docs/DATABASE_SCHEMA.md`. Reviewed the generated revision against §7, including the named checks, index expressions, and downgrade order.
- `uv run pytest` reported 33 passed, including 24 database tests with zero skips. The suite ran upgrade, downgrade, upgrade, and Alembic's metadata check inside a rollback-only transaction on local `tigaman_test`. `uv run ruff check` passed.
- Used Superpowers writing-plans, test-driven-development, systematic-debugging, and verification-before-completion, plus the official SQLAlchemy and Alembic documentation. The existing T3 worktree and approved schema brief supplied the isolated workspace and design.
- No remaining blockers. Windows Application Control blocked the new worktree virtual environment launcher, so verification used the owner checkout's existing Python 3.12 environment with uv sync disabled. Loaded only test connection settings into the test process. Prediction columns follow the §8 payload, with a date-valued data cutoff and nullable `created_by`, `updated_by`, and `updated_at` audit fields.


## BE-04 — 2026-11-29 — Codex — `be/BE-04`

- Added the deterministic seed in `services/api/app/seed.py`, wired the console script and editable climate dependency in `services/api/pyproject.toml` and `uv.lock`, and checked in the generated CSVs, LF attributes, and README under `data/demo`. The seed adds six ISO-coded provinces and two unavailable model placeholders, replaces synthetic climate and ENSO observations in one transaction, and leaves prediction rows untouched. The placeholders use the version string `unavailable` because the schema requires a version.
- Added `services/api/tests/conftest.py` to load the checkout-root dotenv without overriding environment variables, moved the existing rollback-only migration fixture there from `test_schema.py`, and added `test_seed.py`. Set the BE-04 task row to REVIEW.
- `uv run python -m pytest` reported 35 passed, with no skips. `uv run --no-sync pytest -m db` reported 25 passed using the owner checkout's existing virtual environment. The seed test exercised the CLI main function twice through a real rollback-only transaction on local `tigaman_test`. Without a test URL, all 25 database tests skipped. `uv run ruff check`, `uv lock --check --offline`, and `uv run tigaman-seed --help` passed.
- Used Superpowers writing-plans, executing-plans, test-driven-development, systematic-debugging, using-git-worktrees, and verification-before-completion. The supplied brief defined the design and T3 supplied the isolated worktree. Cross-agent review is pending.
- Windows Application Control blocked the worktree pytest launcher with OS error 4551. The module invocation ran in the worktree environment. The launcher also worked with the existing owner virtual environment, uv sync disabled, and the worktree climate package on the import path. Only the test database URL was loaded from the owner dotenv for the verification commands. The API packaging configuration is required to install the seed entry point and is the only pyproject change beyond the climate dependency.
## BE-07 — 2026-11-29 — Codex — `be/BE-07`

- Added session and authorization logic in `services/api/app/core/auth.py`, auth and admin routes in `app/api/v1/auth.py` and `app/api/v1/admin.py`, and registration and error handling in `app/main.py` and `app/core/errors.py`. The protected router checks the current database role. The login limiter tracks failures per email and client IP in a single process. Logout clears the cookie even if the session is absent or expired, and records logout for authenticated users.
- Added `app/create_admin.py`, its entry point and dependencies in `pyproject.toml`, and updated `uv.lock`. Added migration `alembic/versions/0002_auth_audit_nullable_user.py` and adjusted `app/db/models.py` so unknown-email failures can be logged with a null user ID. Failure metadata contains the submitted email. A downgrade to revision 0001 requires resolving any audit rows with a null user ID first. The schema reference and shared OpenAPI should reflect these changes in their owner tasks.
- Added `tests/test_auth.py` and `postman/auth-smoke.postman_collection.json`. From `services/api`, `uv run python -m pytest` reported 42 passed, including 31 tests against local `tigaman_test` with zero skips. `uv run ruff check`, `uv lock --check`, and the CLI module help passed. The local Postman run passed 6 assertions across 3 requests with reporting disabled.
- Used Superpowers brainstorming, writing-plans, executing-plans, test-driven-development, systematic-debugging, and verification-before-completion, plus the Postman API testing skill and official FastAPI, PyJWT, and argon2-cffi references. T3 supplied the isolated worktree. The branch is ready for the orchestrator's security review.
- Windows Application Control blocked the generated pytest and admin CLI executables with OS error 4551. Use `uv run python -m pytest` and `uv run python -m app.create_admin --email ... --display-name ...` on this machine. The pytest run had one Starlette TestClient deprecation warning about its httpx backend.

## BE-05 — 2026-11-29 — Codex — `be/BE-05`

- Added the six typed public endpoints in `services/api/app/api/v1/public.py` and registered the router in `services/api/app/main.py`. Climate and ENSO list requests include both real and synthetic rows. The dashboard defaults to the latest climate month across the region, prefers real rows when a month has both sources for the same province or ENSO entry, and includes the regional count contributors in its provenance. Its missing count includes absent province rows and null SPI-3 readings. Predictions and evaluation metrics remain null.
- Added `services/api/app/export_openapi.py` and generated `packages/contracts/openapi.json`. From `services/api`, run `uv run python -m app.export_openapi` to regenerate. Two consecutive exports produced identical bytes. Cross-agent contract review is pending before integration. Regenerate the contract after integrating additional routes.
- Added `services/api/tests/test_public_reads.py` and `services/api/postman/public-read-smoke.postman_collection.json`. `uv run python -m pytest` passed all 59 tests with zero skips, including 15 new tests on local `tigaman_test`. Pytest emitted the existing Starlette TestClient httpx deprecation warning. `uv run ruff check` passed. Postman CLI passed 16 assertions across eight requests with reporting disabled. Both runs used rollback-only transactions with the BE-04 seed and used only the test database.
- Used Superpowers brainstorming, writing-plans, using-git-worktrees, test-driven-development, systematic-debugging, and verification-before-completion, plus the Postman API testing skill and official FastAPI response model and additional response documentation. The brief supplied the design and the existing T3 worktree supplied isolation.
## BE-08 — 2026-11-29 — Codex — `be/BE-08`

- Added admin CSV validation, transactional import, and paginated dataset and ingestion-run lists in `services/api/app/api/v1/admin_datasets.py`. Mounted the routes under the existing admin router. Added CSV parsing and row validation in `app/core/dataset_csv.py`, the multipart dependency, PostgreSQL tests, and a Postman smoke collection.
- Validation stages full row errors under `ingestion_runs.errors.rows` and accepted rows under `ingestion_runs.errors.accepted`. Row numbers refer to the physical starting line, with the header on line 1. The response includes the first 50 errors and first 20 accepted rows. Rainfall and SPI-3 use database precision, and the server classifies the normalized SPI-3. Header-only files produce a zero-row run.
- Import takes `allow_partial` in the JSON body. It locks the run during import and uses a savepoint to roll back climate writes while persisting the failed status and audit event. The ingestion-runs list returns run metadata without the staged CSV payload. Kept the existing schema and system libpq setup.
- `uv run python -m pytest` passed all 49 tests with no skips on local `tigaman_test`. Starlette emitted its existing TestClient deprecation warning. `uv run ruff check` and `uv lock --check` passed. Postman CLI passed 14 assertions across seven HTTP requests against a local rollback-only test database session with reporting disabled.
- Used Superpowers using-superpowers, brainstorming, writing-plans, executing-plans, using-git-worktrees, test-driven-development, systematic-debugging, and verification-before-completion, and the Postman API testing skill. The supplied implementation brief defined the design and T3 provisioned the worktree.
- Implementation is ready for cross-agent contract and security review. The shared OpenAPI file was absent on the dev base and belongs to the orchestrator. FastAPI exposes the new route schemas for export after integration.

## BE-06 ? 2026-11-29 ? Codex ? `be/BE-06`

- Added the provider protocol, deterministic mock, unavailable sklearn stub, and prediction storage and response helpers in `services/api/app/predictions/`. Added public latest and history and dashboard integration in `app/api/v1/public.py`, plus protected generation and listing in `app/api/v1/admin_predictions.py`. Admin generation inserts an issue and its audit event in one transaction. History filters use forecast month. The dashboard uses the selected province and observation month, with a null prediction in the regional view. Stored predictions remain readable regardless of the configured generation provider.
- Extended `services/api/app/seed.py` and added `data/demo/predictions.csv` with 213 synthetic predictions. The two previous CSVs are byte-identical. The mock yielded 41 disagreements across the demo seed, or 19.2%. Seeded issues use the input availability timestamp and admin-generated mock issues use the request-time timestamp.
- Added `tests/test_predictions.py`, extended `tests/test_seed.py`, and added `postman/predictions-smoke.postman_collection.json`. `uv run python -m pytest -ra` passed all 70 tests, including 56 on local `tigaman_test`, with zero skips and one existing Starlette TestClient deprecation warning. `uv run python -m ruff check .` passed. Postman passed eight assertions over four live loopback requests with events disabled. Both runs used rollback-only transactions on `tigaman_test`.
- Regenerated `packages/contracts/openapi.json` using `uv run python -m app.export_openapi` and verified repeatable output. The export includes the BE-08 dataset routes already present on the dev base. Cross-agent contract review is pending.
- Used Superpowers brainstorming, writing-plans, executing-plans, test-driven-development, systematic-debugging, and verification-before-completion, plus Postman API testing. The supplied brief defined the design and the existing T3 worktree provided isolation. No local implementation blockers remain.

## BE-09 — Report CSV export

- Added the public report route in `services/api/app/api/v1/public.py` and streaming serializer in `app/core/report_csv.py`. Detail exports share JSON filters and serializers, with nested prediction fields flattened into dotted headers. Summary groups matching climate records by observation month and counts each category plus missing SPI-3.
- Added `tests/test_reports.py` and `postman/reports-smoke.postman_collection.json`. The first regression test failed with 404 before implementation. The API suite passed 79 tests on local `tigaman_test` with zero skips and one existing Starlette warning. Ruff lint passed and the changed Python files are formatted. Four untouched files fail the repository-wide Ruff formatter check.
- Postman CLI passed four assertions over two requests against the seeded loopback API with reporting disabled. Regenerated `packages/contracts/openapi.json` with `uv run python -m app.export_openapi`. Cross-agent contract review is pending.
- Used Superpowers writing-plans, TDD and verification-before-completion, plus Postman API testing. The supplied brief defined the design and T3 provided the isolated worktree.

## BE-10 — Windows local setup

- Updated the root `README.md` setup section and added `infra/db/README.md`. Verified the existing bootstrap script via native PostgreSQL 18 `psql.exe` on a temporary loopback instance. Verified `cp .env.example .env`, `uv sync`, both Alembic launch forms, `uv run python -m app.seed` (216 climate and 36 ENSO rows), and Uvicorn startup with reload on port 8000 (health reported database `ok`). Wrote test data only to the temporary instance's `tigaman_test`.
- Verified `uv run python -m app.create_admin --help`. The interactive admin prompt and web commands were excluded from verification. The documented Alembic invocation uses `python -m` for Windows Application Control compatibility.
- Used Superpowers writing-plans and verification-before-completion. This documentation-only task did not introduce code requiring TDD.

## BE-12 — Trained model integration handover

- Added `docs/ML_INTEGRATION.md` covering the local artifact bundle, SHA-256 validation, proposed feature schema, training–serving consistency, inference fixtures, provider selection and model version registration. The artifact-backed provider and the proposed evaluation response are TODOs. The model filenames and provisional feature schema need confirmation against the research brief and training handoff because plan §9 does not enumerate them.
- Final verification ran `uv run python -m pytest -q -ra` against local `tigaman_test`. All 79 tests passed, including 65 database tests, with no skips and one existing Starlette warning. Ruff lint and the formatter check on changed Python files passed. Repeated OpenAPI regeneration was byte-identical.
- Used Superpowers writing-plans and verification-before-completion. This documentation-only task did not introduce code requiring TDD. Orchestrator review is pending.
