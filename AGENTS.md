# TIGAMAN — Shared Engineering Instructions

TIGAMAN — Eastern Visayas Drought Intelligence System. *Recognizing the signs before drought strikes.*
This is an academic master's research prototype. It is not an official forecasting service and must never claim to replace PAGASA.

The full plan is in `docs/IMPLEMENTATION_PLAN.md`; read it first. Task state is in `docs/TASKS.md`, and the log is in `docs/PROGRESS.md`.

## Hard rules

1. **Local only.** Use the local PostgreSQL 18 and local auth (Argon2 + JWT cookie). No cloud services, paid APIs or deployment without owner approval.
2. **Research integrity.** Never fabricate observations, ML outputs, model metrics or model artifacts. Every synthetic record sets `is_synthetic=true`, and the UI labels it as demo data. Model agreement is not a confidence score.
3. **Drought classes** come only from `packages/contracts/drought-classes.json`. A missing SPI-3 value gets class `null`, never 0.
4. **The single schema owner** is SQLAlchemy + Alembic in `services/api`. No Prisma and no hand-written DDL elsewhere.
5. **Contract first.** `packages/contracts/openapi.json` is the API source of truth. Changing it needs review from both agents.
6. **No secrets in git.** Use `.env` (gitignored) and `.env.example` only.
7. **The Sklearn provider never falls back to mock.** If models are unavailable, return 503 `PROVIDER_UNAVAILABLE`.

## Ownership (one writer per path)

| Owner | Paths |
|---|---|
| Claude Code (frontend) | `apps/web/**`, `tests/e2e/**`, `docs/DESIGN_SYSTEM.md` |
| Codex (backend) | `services/api/**`, `database/**`, `packages/climate/**`, `infra/**`, `data/demo/**`, `docs/DATABASE_SCHEMA.md`, `docs/ML_INTEGRATION.md` |
| Claude Code (ML pipeline) | `ml/**` (owner-approved 2026-11-30) |
| Orchestrator | `AGENTS.md`, `CLAUDE.md`, `packages/contracts/**`, `data/boundaries/**`, other `docs/**`, root config |

Do not edit another owner's paths. If you need a change there, write it in your handover.

## Branches

- `main` is the **live** branch. It only receives tested merges from `dev`, and only with owner approval. Never commit to it directly.
- `dev` is the integration branch. All task branches start from it and merge back into it.

## Per-task workflow

1. Read this file and your task in `docs/TASKS.md`.
2. Load the skills listed for the task (plan §20).
3. Work in your own worktree and branch: `fe/<task-id>`, `be/<task-id>` or `or/<task-id>`, branched from `dev`. Merge back into `dev` only after review.
4. Write tests first (TDD). Run the relevant suite.
5. Do not mark a task VERIFIED without the command output to back it.
6. Make focused commits that start with the task ID: `BE-02: add initial migration`.
7. Write a handover in `docs/PROGRESS.md`: files changed, tests run with their results, skills used, and blockers.

Statuses: BACKLOG, READY, IN_PROGRESS, REVIEW, BLOCKED, VERIFIED, DONE.

## Commands

- Web: `pnpm install`, `pnpm dev:web`, `pnpm test:web`
- API: `cd services/api && uv sync && uv run alembic upgrade head && uv run tigaman-seed && uv run fastapi dev`
- API tests: `cd services/api && uv run pytest`
- Types: `pnpm gen:types`

Escalate to the owner before scope changes, destructive DB operations, security-sensitive changes or external costs.
