# Status

The claims pilot (`PLAN.md`) is built. One success criterion is open: a live run of the whole queue, which needs OpenRouter credit.

## Built

- `backend/`: SQLite records seeded from `data/`, and decisions, payment and sign-off, with the $1,000 limit enforced here
- `agent/`: the UnderCover Agent, which works one claim through the backend's API and records each step
- `dashboard/`: the queue, each claim with live steps and sign-off, and the agent's instructions
- `e2e/`: end-to-end tests on their own ports and a temporary database

## Commands

- `npm run dev`: the backend (port 8000) and the dashboard (http://localhost:5173)
- `uv run -m agent`: work every waiting claim in queue order (needs `npm run dev` running)
- `uv run -m agent CLM-1001`: work one claim
- `uv run -m backend.seed` or `npm run seed`: reset the database
- `npm run check`: every check

The model is `openai/gpt-6-luna`, which needs OpenRouter credit. To use free models, add `MODEL_NAME=openrouter/free` to `.env`.

## Checked live

- `gpt-6-luna` decided CLM-1001, then OpenRouter stopped the run for lack of credit
- `openrouter/free` approved and paid CLM-1001, and approved CLM-1003 for $3,750, which waited for sign-off
- Browser checks were Playwright scripts driving Chrome, as the Playwright MCP server was not available
