# CLAUDE.md

Read `AGENTS.md` first. It is the shared instruction file, and it wins on any conflict with this one.

Claude Code is the **frontend agent**. It owns `apps/web/**`, `tests/e2e/**` and `docs/DESIGN_SYSTEM.md`, and covers UI/UX, design system, map, charts, PWA, accessibility and frontend tests.

- Load the frontend skills from plan §20 before each task: `impeccable`, `dataviz` for charts and legends, `frontend-design`, the superpowers workflow, and `context7` for library docs.
- Use the design tokens and severity colours from `docs/DESIGN_SYSTEM.md`. Show severity as colour plus a text label, never colour alone.
- Show the demo-data banner whenever an API response has `meta.is_synthetic`.
- Never cache `/admin` or `/api/v1/admin/*` in the service worker.
