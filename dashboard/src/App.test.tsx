import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "./App";

const claim = {
  claim_id: "CLM-1003",
  policy_id: "POL-2003",
  customer_id: "CUS-3003",
  claim_type: "emergency_medical",
  submitted_on: "2026-07-06",
  incident_date: "2026-06-27",
  incident_location: "Lisbon",
  summary: "Fractured wrist",
  story: "I slipped.",
  amount_claimed: 3800,
  items: [{ description: "Hospital visit", amount: 3800 }],
  documents: [{ name: "Bill", content: "Total paid" }],
  status: "awaiting_sign_off",
  decision: "approve",
  payout: 3750,
  reasons: "Covered.",
  policy_section: "7. Emergency Medical",
  paid_at: null,
  signed_off_by: null,
  steps: [{ kind: "tool", text: "get_claim {}", at: "2026-07-06" }],
};

const policy = {
  plan: "premium",
  add_ons: [],
  purchased_on: "2026-05-01",
  trip: {
    destination: "Lisbon",
    departs_on: "2026-06-20",
    returns_on: "2026-06-30",
    trip_cost: 2000,
  },
  travelers: ["Aiko Tanaka"],
};

let responses: Record<string, unknown>;
const fetcher = vi.fn((url: string, init?: RequestInit) => {
  if (init) return Promise.resolve(new Response("{}"));
  const body = responses[url];
  return Promise.resolve(
    new Response(JSON.stringify(body), { status: body ? 200 : 404 }),
  );
});

beforeEach(() => {
  responses = {
    "/api/claims": [claim],
    "/api/claims/CLM-1003": claim,
    "/api/policies/POL-2003": policy,
    "/api/customers/CUS-3003": { name: "Aiko Tanaka", previous_claims: [] },
    "/api/handlers": [{ handler_id: "HND-01", name: "Dana Whitfield" }],
    "/api/instructions": { text: "You work one claim." },
  };
  window.location.hash = "";
  vi.stubGlobal("fetch", fetcher);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.clearAllMocks();
});

function open(hash: string) {
  window.location.hash = hash;
  render(<App />);
}

it("lists the queue with where each claim stands", async () => {
  open("");
  expect(await screen.findByText("CLM-1003")).toBeDefined();
  expect(screen.getAllByText("Waiting for sign-off")).toHaveLength(2);
  expect(screen.getByText("$3,750.00")).toBeDefined();
});

it("shows a claim in full and signs it off", async () => {
  open("#/claims/CLM-1003");
  expect(await screen.findByText("I slipped.")).toBeDefined();
  expect(await screen.findByText("No earlier claims")).toBeDefined();
  expect(screen.getByText("get_claim {}")).toBeDefined();
  await screen.findByText("Dana Whitfield");
  fireEvent.change(screen.getByRole("combobox"), {
    target: { value: "HND-01" },
  });
  fireEvent.click(screen.getByRole("button", { name: "Sign off and pay" }));
  expect(fetcher).toHaveBeenCalledWith(
    "/api/claims/CLM-1003/sign-off",
    expect.objectContaining({ body: '{"handler_id":"HND-01"}' }),
  );
});

it("shows who signed off a paid claim", async () => {
  responses["/api/claims/CLM-1003"] = {
    ...claim,
    status: "decided",
    paid_at: "2026-07-07",
    signed_off_by: "HND-01",
  };
  open("#/claims/CLM-1003");
  expect(
    await screen.findByText("Paid $3,750.00, signed off by Dana Whitfield"),
  ).toBeDefined();
});

it("shows the instructions with nothing to edit", async () => {
  open("#/instructions");
  expect(await screen.findByText("You work one claim.")).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
});

it("follows the links between pages", async () => {
  open("");
  await screen.findByText("CLM-1003");
  act(() => {
    window.location.hash = "#/instructions";
    window.dispatchEvent(new Event("hashchange"));
  });
  expect(await screen.findByText("You work one claim.")).toBeDefined();
});

it("says when something cannot be loaded", async () => {
  responses = {};
  open("");
  expect(await screen.findByText("Could not load the queue")).toBeDefined();
});
