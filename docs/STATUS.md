# Status

## Built

- Phase 1: the SQLite database seeded from `data/`, and the operations that read it
- Phase 2: decisions, payment and sign-off, with the $1,000 limit enforced in the backend
- Phase 3: the agent, run with `uv run -m agent` (whole queue) or `uv run -m agent CLM-1001` (one claim)
- Phase 4: the dashboard at http://localhost:5173, with the queue, each claim with live steps and sign-off, and the instructions

## Commands

- `npm run dev`: the backend and the dashboard
- `uv run -m backend.seed` or `npm run seed`: reset the database
- `npm run check`: every check
