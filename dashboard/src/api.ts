import { useEffect, useState } from "react";

export type Status =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";

export interface Claim {
  claim_id: string;
  policy_id: string;
  customer_id: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  story: string;
  amount_claimed: number;
  items: { description: string; amount: number }[];
  documents: { name: string; content: string }[];
  status: Status;
  decision: "approve" | "decline" | "refer" | null;
  payout: number | null;
  reasons: string | null;
  policy_section: string | null;
  paid_at: string | null;
  signed_off_by: string | null;
}

export interface ClaimDetail extends Claim {
  steps: { kind: "tool" | "result" | "reply"; text: string; at: string }[];
}

export interface Policy {
  plan: string;
  add_ons: string[];
  purchased_on: string;
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
  travelers: string[];
}

export interface Customer {
  name: string;
  previous_claims: {
    claim_id: string;
    filed_on: string;
    summary: string;
    outcome: string;
    amount_paid: number;
  }[];
}

export interface Handler {
  handler_id: string;
  name: string;
}

export async function request(url: string, body?: object): Promise<unknown> {
  const response = await fetch(
    url,
    body && {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    },
  );
  if (!response.ok)
    throw new Error(`Request failed (${String(response.status)})`);
  return response.json();
}

interface ApiState<T> {
  data: T | undefined;
  failed: boolean;
}

/** Fetch a URL now and then every two seconds. */
export function useApi<T>(url: string): ApiState<T> {
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    let current = true;
    const load = () => {
      request(url).then(
        (value) => {
          if (!current) return;
          setData(value as T);
          setFailed(false);
        },
        () => {
          if (current) setFailed(true);
        },
      );
    };
    load();
    const timer = setInterval(load, 2000);
    return () => {
      current = false;
      clearInterval(timer);
    };
  }, [url]);

  return { data, failed };
}
