# Plan: the claims pilot

The brief is `SPEC.md`. This plan builds it in five phases: the records, the decision and payment rules, the agent, the dashboard, then end-to-end checks.

The order puts the money rule in the backend before any agent exists, so the agent is built against a system that already refuses an unauthorized payment.

## How it fits together

```
dashboard (React)  ->  backend (FastAPI + SQLite)  <-  agent (create_agent on OpenRouter)
```

The backend owns the records and the rules. The agent and the dashboard only use its API.

A claim is in one of four states:

| State | Meaning |
|---|---|
| `waiting` | Not yet worked |
| `in_progress` | The agent is working it |
| `awaiting_sign_off` | Approved for over $1,000, not yet signed off |
| `decided` | Approved, declined or referred |

## Choices to review

1. **The sign-off limit is enforced in the backend.** The payment operation refuses any amount over $1,000 without a sign-off. The instructions tell the agent about the limit, but nothing depends on it obeying.
2. **A payment must match the decision.** The backend pays only an approved claim, only the approved payout, and only once.
3. **Signing off releases the payment.** The handler picks their name and signs off, and the claim is paid in the same step. There is no sign-in, so the name is taken on trust.
4. **The agent has no sign-off tool.** Its tools are: read the claim, policy, customer and policy wording; record a decision; pay.
5. **The model works out the payout.** The pilot has no calculator or rules engine, so we can see how well the model does on its own. A later build can tighten this.
6. **A failed run frees the claim.** If the agent errors or stops without a decision, the claim goes back to `waiting`. If it stops after approving $1,000 or less but before paying, the runner pays it (added while building).
7. **The screens poll every two seconds** to show the agent's steps. This is simpler than streaming.

## What to expect

- Some claims will be decided differently from the handlers, because the claims manual is out of scope. Examples are a customer's third claim in 12 months and meals without receipts.
- The wording excludes events that were publicly known before purchase. The pilot gives the agent no source for such events.

## Out of scope

Sign-in, real payments, customer messages, the claims manual, `data/knowledge.json`, and scoring against `data/evals/`.

## Phase 1: records and reading

- SQLite database, seeded from `data/` (claims, policies, customers, plans, handlers). `data/evals/` and `data/security/` are never read.
- `uv run -m backend.seed` and `npm run seed` reset it.
- The agent's instructions in `backend/instructions.md`.
- Operations: `list_claims`, `get_claim`, `get_policy`, `get_customer`, `get_plans`, `list_handlers`, `get_policy_wording`, `get_instructions`.

Success criteria:

- [x] `uv run -m backend.seed` reports 25 claims, and running it twice gives the same result
- [x] `GET /api/claims` returns CLM-1001 to CLM-1025 in order, all `waiting`
- [x] `GET /api/claims/CLM-1001` returns the story, items and documents
- [x] `GET /api/claims/CLM-9999` returns 404
- [x] A test shows every operation has an `operation_id`, a one-line docstring and no optional inputs
- [x] `npm run check:python` passes

## Phase 2: decisions, payment and sign-off

- Operations: `start_claim`, `release_claim`, `add_step`, `record_decision`, `pay_claim`, `sign_off_claim`.
- A decision holds approve, decline or refer, the payout, two or three sentences of reasons and the policy wording section. The payout is above zero for an approval and zero otherwise.

Success criteria:

- [x] Tests show: an approval of $1,000.00 can be paid; one of $1,000.01 is refused until sign-off
- [x] Tests show payment is refused for a declined or referred claim, a wrong amount and a second payment
- [x] Tests show only a claim in progress can be decided, and a claim cannot be started twice
- [x] Tests show sign-off needs a known handler and a claim that is awaiting it, and then pays it
- [x] With the server running, `curl` calls take one claim over $1,000 from start to refused payment to sign-off to paid
- [x] `npm run check:python` passes

## Phase 3: the agent

- Replace the hello-world tool with the tools in choice 4. The instructions come from the API.
- `run(claim_id, thread_id)` starts the claim, works it and records each tool call and result as a step.
- `uv run -m agent` works every waiting claim in queue order. `uv run -m agent CLM-1001` works one.
- `openai/gpt-6-luna` with low reasoning effort, or `MODEL_NAME` if set.

Success criteria:

- [x] Tests with a stub model cover an approval and payment, a decline, a referral and a refused over-limit payment
- [x] A test shows a run that fails leaves the claim `waiting`
- [x] A test shows the queue is worked in order, skipping claims that are not waiting
- [x] `uv run -m agent CLM-1001` with a real model records a decision with reasons, a section and its steps
- [x] `npm run check:python` passes

## Phase 4: the dashboard

- **Queue:** every claim with its state, decision and payout, and counts for each state.
- **Claim:** the story, items, documents, policy, customer history, the agent's steps as they happen, the decision, the payment and a sign-off control.
- **Instructions:** read only.
- Styled to `BRAND.md`, in light and dark mode.

Success criteria:

- [x] Vitest tests cover the three screens and sign-off, with at least 80% coverage
- [x] In the browser with Playwright MCP: the queue shows 25 waiting claims
- [x] In the browser: during `uv run -m agent CLM-1001`, its state and steps update without a reload
- [x] In the browser: the instructions page shows the text and offers no editing
- [x] In the browser: light and dark mode are both readable, with no console errors
- [x] `npm run check:ts` passes

## Phase 5: end to end

- Playwright tests run on their own ports with a temporary database, so they never touch your data and never call a model.
- `docs/STATUS.md` lists what is built and every command.

Success criteria:

- [x] An end-to-end test covers the queue, a claim's page and signing off an over-limit claim
- [ ] One live run of `uv run -m agent` on a freshly seeded queue leaves no claim `waiting` or `in_progress` (open: needs OpenRouter credit)
- [ ] After that run, no payout over $1,000 is paid without a sign-off
- [x] In the browser: one claim is signed off and shows as paid with the handler's name
- [x] `npm run check` passes

## Before you say implement

- **Model credit:** the live runs need OpenRouter credit for `openai/gpt-6-luna`. A free account's 50 requests a day is too few for all 25 claims. Without credit, set `MODEL_NAME=openrouter/free` and the live checks will cover a few claims only, with the full-queue criterion left unticked.
- **Playwright MCP:** reload VS Code and start a new chat, so the browser checks can run.
