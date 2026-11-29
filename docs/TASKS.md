# TASKS

The full definition of each task (dependencies, owned paths, acceptance criteria) is in `docs/IMPLEMENTATION_PLAN.md` §13. The required skills are in §20. This file tracks status only.

| ID | Title | Agent | Status | Blockers |
|---|---|---|---|---|
| OR-01 | Baseline repo config + shared docs | Orca | REVIEW | – |
| OR-02 | Drought classes JSON + OpenAPI draft + type gen | Orca | IN_PROGRESS | – |
| OR-03 | Province GeoJSON (geoBoundaries ADM2, PSGC ids) | Orca | READY | Tacloban merge decision (default: merge into Leyte) |
| BE-01 | FastAPI skeleton, settings, error envelope, /health | Codex | READY | – |
| BE-02 | Models + Alembic initial migration | Codex | BACKLOG | BE-01; Postgres role/password from owner |
| BE-03 | packages/climate classify + agreement | Codex | BACKLOG | OR-02 |
| BE-04 | Deterministic seed | Codex | BACKLOG | BE-02, BE-03 |
| BE-05 | Public endpoints | Codex | BACKLOG | BE-04, OR-02 |
| BE-06 | Prediction providers + endpoints | Codex | BACKLOG | BE-03 |
| BE-07 | Local auth | Codex | BACKLOG | BE-02 |
| BE-08 | CSV validate/import | Codex | BACKLOG | BE-07 |
| BE-09 | Report CSV export | Codex | BACKLOG | BE-05 |
| BE-10 | Native Postgres setup doc + DB script | Codex | BACKLOG | – |
| BE-12 | ML_INTEGRATION.md | Codex | BACKLOG | BE-06 |
| FE-01 | Design tokens, logo, DESIGN_SYSTEM.md | Claude | READY | – |
| FE-02 | Next.js shell, nav, API client | Claude | BACKLOG | FE-01, OR-02 |
| FE-03 | Public pages | Claude | BACKLOG | FE-02, BE-05 |
| FE-04 | Choropleth map | Claude | BACKLOG | FE-02, OR-03 |
| FE-05 | Login + admin routing | Claude | BACKLOG | FE-02, BE-07 |
| FE-06 | Admin pages | Claude | BACKLOG | FE-05, BE-08 |
| FE-07 | PWA | Claude | BACKLOG | FE-03 |
| INT-01 | Integration | Both | BACKLOG | FE-03, BE-05, BE-06 |
| QA-01 | E2E, a11y, review, completion report | Orca | BACKLOG | all |
