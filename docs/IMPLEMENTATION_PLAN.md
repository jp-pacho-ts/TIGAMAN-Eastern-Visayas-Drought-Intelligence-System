# TIGAMAN — Implementation Plan (Phase 0)

Status: **APPROVED 2026-11-29**. Execution started at OR-01.
Date: 2026-11-29

## 1. Existing repository assessment

- Git repo initialised on `main`, **zero commits**, no files. No Amihan assets to rebrand.
- Toolchain on the dev machine: Node 26.8.1, Python 3.15.0, uv 0.13.7, git.
- **Missing:** Docker, PostgreSQL, pnpm. See blockers (§17).
- Python 3.15 is too new for some scientific wheels. Pin the API to Python 3.12 through uv (`uv python pin 3.12`).

## 2. Refined prototype scope

In scope: everything in the brief §5 "Include". Refinements:

- One database schema, owned by SQLAlchemy + Alembic. No Prisma.
- Drought thresholds live in one JSON file (`packages/contracts/drought-classes.json`). The Python and TypeScript code both read it.
- Regional views show **category counts** ("3 of 6 provinces in moderate drought or worse"). No averaged SPI-3.
- Reports: CSV export plus print-styled HTML pages (`@media print`). PDF is deferred.
- Evaluation page: an "awaiting evaluation" state, driven by `GET /models/evaluation` returning `status: "unavailable"`.

Out of scope: the brief §5 "Exclude" list, unchanged.

## 3. Technology stack

| Layer | Choice | Note |
|---|---|---|
| Web | Next.js 15 (App Router), TypeScript strict, Tailwind v4, shadcn/ui, Lucide | Next 15 + webpack keeps Serwist simple. Pin exact versions at init. |
| Map | Leaflet + react-leaflet, loaded with `dynamic(..., { ssr:false })` | |
| Charts | Recharts | |
| Data | TanStack Query; types from `openapi-typescript` | |
| Forms | React Hook Form + Zod | Login and CSV import only. |
| PWA | Serwist (`@serwist/next`) | |
| API | FastAPI, Pydantic v2, SQLAlchemy 2 (sync), Alembic, psycopg 3 | Sync is enough for a prototype. |
| DB | PostgreSQL 18 (native, local) | |
| Auth | Local auth in FastAPI: `users` table in Postgres, Argon2 password hashes (`argon2-cffi`), signed JWT (`PyJWT`) in an httpOnly SameSite=Lax cookie. No external service. | Owner decision 2026-11-29: fully local. |
| Tests | pytest, Vitest + Testing Library, Playwright | |
| Package mgmt | pnpm workspace (web + contracts), uv (api + climate) | |

## 4. System architecture

```
Browser (PWA, Serwist SW)
  └─ Next.js apps/web ──fetch /api/v1──▶ FastAPI services/api ──SQLAlchemy──▶ PostgreSQL
        │                                    │
        └─ /login ──POST /api/v1/auth/login──▶ API checks Argon2 hash, sets httpOnly JWT cookie, reads users.role
                                             │
                                  PredictionProvider (Mock now, Sklearn later)
                                             │
                                  packages/climate (classification, agreement)
```

- The web app talks only to the API. It never talks to Postgres and holds no secrets. Everything runs on localhost; no cloud services.
- In dev, the Next.js `rewrites` proxy `/api/v1/*` to `localhost:8000`. Same origin means simple CORS.
- Admin role comes from `users.role`, checked server-side for every `/admin/*` route.

## 5. Application page structure

Public (no auth): `/` (redirects to `/dashboard`), `/dashboard`, `/monitoring`, `/predictions`, `/analytics`, `/evaluation`, `/methodology`, `/reports`.
Auth: `/login`.
Admin (role=admin): `/admin`, `/admin/datasets`, `/admin/predictions`, `/admin/models`, `/admin/activity`.

Shared state: `?province=<code>&month=YYYY-MM` in the URL, so views can be linked and survive reloads.
Navigation: a left sidebar on desktop (≥1024px) and a bottom tab bar on mobile with 5 items plus "More". The admin section shows only for admins.

## 6. Design direction

- Tokens as in the brief §11, defined as CSS variables in `apps/web/app/globals.css` and mapped to Tailwind theme.
- Severity scale (to be checked for WCAG contrast at implementation): none `#6E8F5E`, moderate `#D9A32B`, severe `#C2611F`, extreme `#8E1F1F`, missing `#A3A8A4` with a hatch pattern. Every colour also gets a text label and a class number.
- Type: Geist Sans for UI, Geist Mono with `tabular-nums` for measurements.
- Mark: a stylised rain gauge or contour tick, drawn as one SVG path, mono-safe, legible at 16px.
- Layouts are dense GIS-dashboard style: 4px spacing grid, 1px borders, 6px radius maximum, no gradients or glass effects.
- A persistent "DEMONSTRATION DATA" strip shows whenever `is_synthetic` is true in a response.
- Full spec goes in `docs/DESIGN_SYSTEM.md` (task FE-01).

## 7. Database schema (proposal; Codex refines in BE-02)

Changes against the brief §15 are in **bold**.

- `provinces(id smallserial pk, name text unique, code text unique` **(PSGC code)**`, created_at)`
- `climate_records(id bigserial pk, province_id fk, observation_month date` **(first of month, CHECK day=1)**`, rainfall_mm numeric(7,2) CHECK ≥0 null, spi3 numeric(5,3) CHECK between -5 and 5 null, drought_class smallint CHECK 0..3 null, data_source text, is_synthetic bool, available_at timestamptz, created_at,` **ingestion_run_id fk null**`)`
  - UNIQUE `(province_id, observation_month, is_synthetic)`. This keeps demo data and future real data apart.
  - CHECK: `drought_class` is null exactly when `spi3` is null. A missing value is never class 0.
  - INDEX `(observation_month)`.
- `enso_records(id, observation_month date unique per is_synthetic, oni numeric(4,2), enso_phase text CHECK in ('el_nino','la_nina','neutral'), data_source, is_synthetic, available_at, created_at)`
- `model_versions(id, model_name, algorithm, version, status CHECK in ('unavailable','registered','active','retired'), metadata jsonb, created_at)`. UNIQUE `(model_name, version)`.
- `predictions(...brief fields..., decision_tree_model_version_id fk null, knn_model_version_id fk null, ...)`. CHECK: `models_agree = (decision_tree_class = knn_derived_class)`. INDEX `(province_id, forecast_month)`.
- `users(id uuid pk default gen_random_uuid(), email citext unique, password_hash text, display_name, role CHECK in ('viewer','admin'), is_active bool, created_at)`. Replaces the brief's `profiles` table, since there is no external auth provider. `activity_logs.user_id`, `ingestion_runs.created_by` and the prediction audit fields reference `users.id`. Needs the `pgcrypto` and `citext` extensions (both installed).
- `activity_logs(id, user_id uuid, action text, metadata jsonb, created_at)`. INDEX `(created_at desc)`.
- `ingestion_runs(id, filename, status CHECK in ('validated','imported','failed'), total/accepted/rejected int, created_by uuid, created_at,` **errors jsonb**`)`

Synthetic seed: 6 provinces × 36 months (2023-01 to 2025-12), using fixed seed 20261129. SPI-3 values are drawn directly; they are **not** computed from rainfall, and the label says so. ONI is a synthetic series. Predictions come from the mock provider for each province and month.

## 8. API contract (summary; full schema in `docs/API_CONTRACT.md` + OpenAPI)

Envelope: every response has `{ data, meta: { generated_at, is_synthetic, data_sources[], stale?: false } }`.
Errors: `{ error: { code, message, details? } }`, RFC 7807 style, with codes such as `VALIDATION_ERROR`, `NOT_FOUND`, `UNAUTHORIZED`, `FORBIDDEN`, `PROVIDER_UNAVAILABLE`.
Pagination: `?page=1&page_size=50` (max 500), with `meta.total`.

| Endpoint | Params | Auth |
|---|---|---|
| GET /health | – | public |
| POST /auth/login, POST /auth/logout, GET /auth/me | email+password (login) | public / cookie |
| GET /provinces | – | public |
| GET /dashboard | province?, month? | public |
| GET /climate | province?, from, to, page | public |
| GET /enso | from, to | public |
| GET /predictions/latest | province? | public |
| GET /predictions/history | province?, from, to, page | public |
| GET /models/status | – | public |
| GET /models/evaluation | – | public (returns `unavailable` until real results exist) |
| GET /reports/export | type=climate\|predictions\|summary, province?, from, to, format=csv | public |
| POST /admin/datasets/validate | multipart CSV ≤ 2 MB | admin |
| POST /admin/datasets/import | ingestion_run_id | admin |
| GET /admin/datasets, /admin/ingestion-runs | page | admin |
| POST /admin/predictions/generate | province, observation_month | admin |
| GET /admin/predictions, /admin/activity | page | admin |

Prediction object: `{ province, forecast_month, issued_at, data_cutoff, decision_tree: {class, label}, knn: {spi3, derived_class, label}, models_agree, provider: "mock"|"sklearn", model_versions: {dt, knn} | null, is_synthetic }`.

Contract flow: FastAPI produces `openapi.json`, committed at `packages/contracts/openapi.json`. `pnpm gen:types` then builds `packages/contracts/src/api.ts`. A change to the contract needs review by both agents.

## 9. Future ML integration contract

- `PredictionProvider` protocol: `predict(province_code, observation_month) -> PredictionResult`, plus `status() -> ProviderStatus`.
- `MockPredictionProvider` is deterministic: a hash of (province, month) gives the class and SPI-3. It sets `is_synthetic=True` and `provider="mock"`.
- `SklearnPredictionProvider` is a stub. Its `status()` returns `unavailable`, and `predict()` raises `ProviderUnavailable`, which maps to 503. It **never falls back** to mock.
- Env var `PREDICTION_PROVIDER=mock|sklearn` selects the provider, and `MODEL_ARTIFACT_DIR` points to the models. Artifacts are placed on the server by the operator. There is no upload endpoint.
- Loading checks the SHA-256 values from `model_metadata.json`, the feature list against the expected schema (brief §19), and the sklearn version. Tests use `inference_sample.json` and `inference_expected.json`.
- Full detail goes in `docs/ML_INTEGRATION.md` (task BE-12).

## 10. Claude Code responsibilities

`apps/web/**`, `docs/DESIGN_SYSTEM.md`, `tests/e2e/**`, and the frontend unit tests: UI, PWA, accessibility, and visual QA.

## 11. Codex responsibilities

`services/api/**`, `database/**`, `packages/climate/**`, `infra/**`, `docker-compose.yml`, `data/demo/**`: API, DB, seed, auth verification, CSV, providers, and backend tests.

Orchestrator-owned (one writer at a time): `AGENTS.md`, `CLAUDE.md`, `packages/contracts/**`, `docs/` (other than DESIGN_SYSTEM), root config, `data/boundaries/**`.

## 12. Task dependency graph

```
OR-01 baseline ─┬─ OR-02 contracts ─┬─ BE-03 endpoints ─┬─ INT-01 integration ─ QA-01
                │                   └─ FE-03 pages ─────┘
                ├─ BE-01 api init ─ BE-02 schema/migr ─ BE-04 seed
                ├─ FE-01 design sys ─ FE-02 shell
                └─ OR-03 boundaries ─ FE-04 map
BE-05 auth ─ BE-06 CSV ─ FE-06 admin ; FE-07 PWA after FE-03
```

## 13. Prioritised backlog

All tasks start as BACKLOG. Once the plan is approved, OR-01, OR-02 and OR-03 move to READY.

| ID | Title | Agent | Pri | Deps | Cx | Owns | Acceptance |
|---|---|---|---|---|---|---|---|
| OR-01 | Baseline commit: root config, pnpm workspace, .gitignore, .env.example, remaining docs | Orca | P0 | – | S | root, docs | `pnpm i` and `uv sync` succeed; baseline commit exists |
| OR-02 | drought-classes.json + OpenAPI draft + TS type gen | Orca | P0 | OR-01 | M | packages/contracts | both agents sign off; types generate |
| OR-03 | Fetch and validate province GeoJSON (§17 B3), PSGC ids, license note | Orca | P0 | OR-01 | S | data/boundaries | 6 valid polygons; ids match `provinces.code`; file ≤ 300 KB after simplification |
| BE-01 | FastAPI skeleton, settings, error envelope, /health | Codex | P0 | OR-01 | S | services/api | pytest green; /health returns DB status |
| BE-02 | SQLAlchemy models + Alembic initial migration + constraints | Codex | P0 | BE-01 | M | services/api, database | `alembic upgrade head` on empty DB; constraint tests |
| BE-03 | packages/climate: classify(), agreement(); tests for boundaries, NaN, None, inf | Codex | P0 | OR-02 | S | packages/climate | -1.0→1, -1.5→2, -2.0→3, -0.999→0, None→None |
| BE-04 | Deterministic seed command (`uv run tigaman-seed`) | Codex | P0 | BE-02, BE-03 | M | database/seeds, data/demo | same seed gives byte-identical CSV; ≥24 months × 6 provinces |
| BE-05 | Public endpoints (provinces, climate, enso, dashboard, models) | Codex | P0 | BE-04, OR-02 | M | services/api | contract tests pass against openapi.json |
| BE-06 | Provider interface, Mock, Sklearn stub, prediction endpoints | Codex | P0 | BE-03 | M | services/api | determinism test; sklearn returns 503, never mock |
| BE-07 | Local auth: login/logout/me endpoints, Argon2, JWT cookie, admin dependency, `tigaman-create-admin` CLI, login rate limit, activity log | Codex | P1 | BE-02 | M | services/api | 401 with no token, 403 for viewer, 200 for admin; wrong password returns 401 with no user enumeration |
| BE-08 | CSV validate/import (transactional, size limit, dedupe) | Codex | P1 | BE-07 | M | services/api | bad rows reported per line; all-or-nothing import |
| BE-09 | Report CSV export | Codex | P1 | BE-05 | S | services/api | export matches API values for the same filter |
| BE-10 | Native Postgres setup doc + DB create script | Codex | P1 | – | S | infra | README steps work on a clean machine |
| BE-12 | docs/ML_INTEGRATION.md | Codex | P2 | BE-06 | S | docs | reviewed by Orca |
| FE-01 | Design tokens, logo mark, DESIGN_SYSTEM.md | Claude | P0 | OR-01 | M | apps/web, docs | contrast check passes AA; icon legible at 16px |
| FE-02 | Next.js init, shell, responsive nav, API client, synthetic banner | Claude | P0 | FE-01, OR-02 | M | apps/web | nav works at 375px and 1440px; Vitest green |
| FE-03 | Dashboard, analytics, predictions, evaluation-empty, methodology, reports | Claude | P0 | FE-02, BE-05 | L | apps/web | every widget follows the province/month in the URL |
| FE-04 | Choropleth map + legend + table alternative | Claude | P0 | FE-02, OR-03 | M | apps/web | colours match API classes for the selected month |
| FE-05 | Login + protected admin routing | Claude | P1 | FE-02, BE-07 | S | apps/web | non-admins redirected; server still enforces |
| FE-06 | Admin pages (overview, datasets import flow, predictions, models, activity) | Claude | P1 | FE-05, BE-08 | L | apps/web | full import flow in e2e |
| FE-07 | PWA: manifest, icons, Serwist caching rules, offline/stale UI | Claude | P1 | FE-03 | M | apps/web | Lighthouse marks it installable; `/admin` and `/api/v1/admin/*` are network-only |
| INT-01 | Wire all modules to the live API; remove fixtures | Both | P0 | FE-03, BE-05, BE-06 | M | – | e2e smoke test passes |
| QA-01 | Playwright suite, a11y (axe), cross-agent review, completion report | Orca | P0 | all | M | tests/e2e, docs | acceptance criteria (§18) checked with evidence |

## 14. Parallel execution

- After OR-01: OR-02, OR-03, BE-01 and FE-01 can run in parallel.
- After OR-02: the BE-02→BE-06 chain and the FE-02→FE-04 chain can run in parallel. FE-03 starts on fixtures generated from the OpenAPI examples. INT-01 later swaps those fixtures for the live API.
- Admin work: BE-07/BE-08 and FE-05/FE-06 overlap once the auth contract is fixed.
- Isolation: one git worktree per agent (`../tigaman-fe`, `../tigaman-be`), each on its own branch. Orca merges to `main` after review.

## 15. Repository structure

As in the brief §22, with one change: `database/` holds only `seeds/`. Migrations live in `services/api/alembic/`, so the schema has one owner. Create a directory only when the first task that needs it starts.

## 16. Testing strategy

- Unit (pytest): classification boundaries, NaN/None/inf, agreement, mock determinism, CSV validator, DB constraints (on a real Postgres test DB), auth dependency.
- Unit (Vitest): severity mapping read from the shared JSON, formatters, URL-state hooks, stale-badge logic.
- Integration (pytest + httpx TestClient): every endpoint against the seeded DB; export equals API output.
- E2E (Playwright, desktop + Pixel 7 profile): navigation, dashboard filters, map selection, prediction view, admin login, CSV import, admin prediction generation, offline reload showing the stale label.
- CI: none for now. A local `pnpm test` plus `uv run pytest` is the verification gate. GitHub Actions is optional later.

## 17. Blockers and assumptions

- **B1 — RESOLVED.** Fully local: auth lives in FastAPI and the local Postgres. No Supabase. Admin accounts are created with `uv run tigaman-create-admin`; `JWT_SECRET` comes from `.env`.
- **B2 — RESOLVED.** Native PostgreSQL 18 runs locally (Windows service `postgresql-x64-18`). Use it for dev and test DBs. Docker Compose is dropped. BE-10 becomes a native setup doc only.
- **B3 — Boundaries source.** Proposed: geoBoundaries PHL ADM2 (CC BY 4.0), filtered to the 6 provinces and simplified. PSGC codes to verify: Biliran 0807800000, Eastern Samar 0802600000, Leyte 0803700000, Northern Samar 0804800000, Samar 0806000000, Southern Leyte 0806400000. Tacloban City (HUC) is separate in PSGC. Decide whether to merge it into Leyte for the map, as the brief assumes 6 polygons.
- **B4 — RESOLVED.** Codex provider is available through the orchestrator (`gpt-6.2-sol`), and the Orca CLI is installed.
- Assumptions: no public deployment; Python 3.12 for the API; demo window 2023-01 to 2025-12.

## 18. Acceptance criteria

These are the brief §28 criteria, unchanged. QA-01 must record evidence for each one in `docs/PROGRESS.md`: a test name, a command and its output, or a screenshot.

## 19. Recommended sequence

1. Owner approves the plan and settles B3.
2. OR-01 baseline commit → OR-02 + OR-03 + BE-01 + FE-01 in parallel.
3. BE-02→BE-04 seed ‖ FE-02 shell.
4. BE-05/BE-06 ‖ FE-03/FE-04 (on fixtures).
5. INT-01 integration, then a demo-able public prototype checkpoint.
6. BE-07/BE-08 ‖ FE-05/FE-06 admin.
7. FE-07 PWA ‖ BE-09/BE-10.
8. QA-01, then the completion report.

## 20. Required skills and plugins per agent

Every agent must load the listed skills before starting the matching task. Each handover records which skills it used. A skill that does not fit the situation may be skipped, but the handover must say why.

### All agents (every task)

| When | Claude Code skill | Codex skill/plugin |
|---|---|---|
| Before designing a feature | `superpowers:brainstorming` | `superpowers` (brainstorming) |
| Before writing code from a task | `superpowers:writing-plans`, then `superpowers:executing-plans` | `superpowers` (writing-plans, executing-plans) |
| Writing any logic | `superpowers:test-driven-development` | `superpowers` (test-driven-development) |
| Any bug or failing test | `superpowers:systematic-debugging` | `superpowers` (systematic-debugging) |
| Isolated workspace | `superpowers:using-git-worktrees`, `orca-cli` | `orca-cli` |
| Before marking REVIEW/VERIFIED | `superpowers:verification-before-completion` | `superpowers` (verification-before-completion) |
| Cross-agent review | `superpowers:requesting-code-review`, `superpowers:receiving-code-review`, `code-review` | `superpowers` (requesting/receiving code review) |
| Commit | `commit-commands:commit` | – (follow AGENTS.md commit rules) |
| Library/framework docs | `context7` MCP (Next.js, Serwist, react-leaflet, Recharts, TanStack Query, shadcn/ui) | `context7` if configured; otherwise official docs |

### Claude Code — frontend

| Task | Skills/plugins |
|---|---|
| FE-01 design system, logo | `impeccable:impeccable`, `frontend-design:frontend-design`, `ui-ux-pro-max:design-system`, `ui-ux-pro-max:ui-ux-pro-max` |
| FE-02 shell, nav | `impeccable:impeccable`, `ui-ux-pro-max:ui-styling`, `feature-dev:feature-dev` |
| FE-03/FE-04 dashboard, charts, map | `dataviz` (before any chart, legend or stat tile), `impeccable:impeccable`, `artifact-diagramming` only for methodology diagrams |
| FE-06 admin | `feature-dev:feature-dev`, `ui-ux-pro-max:ui-ux-pro-max` |
| FE-07 PWA | `context7` (Serwist docs) |
| UI review / QA | `impeccable:impeccable-finish-reviewer` agent, `pr-review-toolkit:review-pr`, `playwright` MCP for browser checks, `run` to launch the app |
| Docs copy (methodology, DESIGN_SYSTEM.md) | `humanizer:humanizer` |

### Codex — backend

| Task | Skills/plugins |
|---|---|
| BE-01..BE-09 | `superpowers` set above; `context7` for FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 |
| BE-05..BE-09 API verification | `postman` plugin / Postman CLI: a collection in `services/api/postman/` run against the local API |
| BE-07 auth, BE-08 CSV upload | security review via `security-review` (run by Orca on the branch) |
| Integration checks | `playwright` MCP when checking API behaviour through the UI |

### Orchestrator (Orca)

| Activity | Skills/plugins |
|---|---|
| Delegation, parallel work | `orchestration`, `superpowers:dispatching-parallel-agents`, `superpowers:subagent-driven-development` |
| Merging a branch | `superpowers:finishing-a-development-branch` |
| Pre-merge review | `code-review`, `security-review`, `pr-review-toolkit:review-pr` |
| QA-01 | `playwright` MCP, `run`, `superpowers:verification-before-completion` |
| Diagrams in docs | `diagram-design:diagram-design` |

### Not used

These are not used because they need authorisation or don't fit: Figma (needs sign-in), Higgsfield, MagicPath, Linear/Notion/Slack/Atlassian/Datadog/PagerDuty, and cloud scheduling. Nothing in the prototype calls a paid or external service.
