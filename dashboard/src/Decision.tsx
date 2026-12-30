import { useState } from "react";
import { request, useApi, type ClaimDetail, type Handler } from "./api";
import { DECISION_LABELS, money } from "./format";

function SignOff({
  claimId,
  handlers,
}: Readonly<{ claimId: string; handlers: Handler[] }>) {
  const [chosen, setChosen] = useState("");
  const [error, setError] = useState("");

  const signOff = () => {
    request(`/api/claims/${claimId}/sign-off`, { handler_id: chosen }).catch(
      () => {
        setError("The sign-off did not go through");
      },
    );
  };

  return (
    <div className="sign-off">
      <label>
        Handler{" "}
        <select
          value={chosen}
          onChange={(event) => {
            setChosen(event.target.value);
          }}
        >
          <option value="">Choose your name</option>
          {handlers.map((handler) => (
            <option key={handler.handler_id} value={handler.handler_id}>
              {handler.name}
            </option>
          ))}
        </select>
      </label>
      <button type="button" disabled={!chosen} onClick={signOff}>
        Sign off and pay
      </button>
      {error && <p role="alert">{error}</p>}
    </div>
  );
}

function payment(claim: ClaimDetail, handlers: Handler[]) {
  if (claim.status === "awaiting_sign_off") {
    return "Payment is on hold until a handler signs off";
  }
  if (!claim.paid_at) {
    return claim.decision === "approve" ? "Not paid yet" : "No payment";
  }
  const signer = handlers.find((h) => h.handler_id === claim.signed_off_by);
  const paid = `Paid ${money(claim.payout ?? 0)}`;
  return signer ? `${paid}, signed off by ${signer.name}` : paid;
}

export function Decision({ claim }: Readonly<{ claim: ClaimDetail }>) {
  const handlers = useApi<Handler[]>("/api/handlers").data ?? [];

  return (
    <section className="panel">
      <h2>Decision</h2>
      {claim.decision ? (
        <>
          <p className="verdict">
            {DECISION_LABELS[claim.decision]}
            {claim.decision === "approve" && (
              <span className="number"> {money(claim.payout ?? 0)}</span>
            )}
          </p>
          <p>{claim.reasons}</p>
          <p>Policy section: {claim.policy_section}</p>
          <p>
            <strong>{payment(claim, handlers)}</strong>
          </p>
          {claim.status === "awaiting_sign_off" && (
            <SignOff claimId={claim.claim_id} handlers={handlers} />
          )}
        </>
      ) : (
        <p>No decision yet</p>
      )}
    </section>
  );
}
