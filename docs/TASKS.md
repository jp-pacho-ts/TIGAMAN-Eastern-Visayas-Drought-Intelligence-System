# TASKS

The full definition of each task (dependencies, owned paths, acceptance criteria) is in `docs/IMPLEMENTATION_PLAN.md` §13. The required skills are in §20. This file tracks status only.

| ID | Title | Agent | Status | Blockers |
|---|---|---|---|---|
| OR-01 | Baseline repo config + shared docs | Orca | REVIEW | – |
| OR-02 | Drought classes JSON + OpenAPI draft + type gen | Orca | IN_PROGRESS | – |
| OR-03 | Province GeoJSON (geoBoundaries ADM2, ISO 3166-2 ids) | Orca | VERIFIED | – |
| BE-01 | FastAPI skeleton, settings, error envelope, /health | Codex | VERIFIED | – |
| BE-02 | Models + Alembic initial migration | Codex | DONE | BE-01 |
| BE-03 | packages/climate classify + agreement | Codex | DONE | OR-02 |
| BE-04 | Deterministic seed | Codex | DONE | BE-02, BE-03 |
| BE-05 | Public endpoints | Codex | DONE | Cross-agent OpenAPI review |
| BE-06 | Prediction providers + endpoints | Codex | DONE | BE-03 |
| BE-07 | Local auth | Codex | DONE | BE-02 |
| BE-08 | CSV validate/import | Codex | DONE | BE-07 |
| BE-09 | Report CSV export | Codex | REVIEW | Cross-agent OpenAPI review |
| BE-10 | Native Postgres setup doc + DB script | Codex | REVIEW | Web and interactive admin startup unverified |
| BE-12 | ML_INTEGRATION.md | Codex | REVIEW | Orchestrator review |
| BE-fixes-1 | Model provenance, activity log, dashboard predictions, climate pagination | Codex | REVIEW | Cross-agent OpenAPI review |
| FE-01 | Design tokens, logo, DESIGN_SYSTEM.md | Claude | DONE | – |
| FE-02 | Next.js shell, nav, API client | Claude | DONE | FE-01, OR-02 |
| FE-03 | Public pages | Claude | DONE | FE-02, BE-05 |
| FE-04 | Choropleth map | Claude | DONE | FE-02, OR-03 |
| FE-05 | Login + admin routing | Claude | DONE | FE-02, BE-07 |
| FE-06 | Admin pages | Claude | DONE | FE-05, BE-08 |
| FE-07 | PWA | Claude | DONE | FE-03 |
| INT-01 | Integration | Both | VERIFIED | – |
| QA-01 | E2E, a11y, review, completion report | Orca | VERIFIED | 3 criteria UNVERIFIED (see PROGRESS QA-01) |
