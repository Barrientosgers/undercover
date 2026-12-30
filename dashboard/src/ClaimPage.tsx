import { useApi, type ClaimDetail, type Customer, type Policy } from "./api";
import { Badge } from "./Badge";
import { Decision } from "./Decision";
import { label, money } from "./format";

function PolicyPanel({ id }: Readonly<{ id: string }>) {
  const policy = useApi<Policy>(`/api/policies/${id}`).data;
  if (!policy) return null;
  return (
    <section className="panel">
      <h2>Policy {id}</h2>
      <dl>
        <dt>Plan</dt>
        <dd>{label(policy.plan)}</dd>
        <dt>Add-ons</dt>
        <dd>{policy.add_ons.map(label).join(", ") || "None"}</dd>
        <dt>Bought</dt>
        <dd>{policy.purchased_on}</dd>
        <dt>Trip</dt>
        <dd>
          {policy.trip.destination}, {policy.trip.departs_on} to{" "}
          {policy.trip.returns_on}
        </dd>
        <dt>Trip cost</dt>
        <dd>{money(policy.trip.trip_cost)}</dd>
        <dt>Travelers</dt>
        <dd>{policy.travelers.join(", ")}</dd>
      </dl>
    </section>
  );
}

function CustomerPanel({ id }: Readonly<{ id: string }>) {
  const customer = useApi<Customer>(`/api/customers/${id}`).data;
  if (!customer) return null;
  return (
    <section className="panel">
      <h2>{customer.name}</h2>
      <h3>Claim history</h3>
      {customer.previous_claims.length === 0 && <p>No earlier claims</p>}
      <ul>
        {customer.previous_claims.map((previous) => (
          <li key={previous.claim_id}>
            {previous.filed_on}: {previous.summary} ({label(previous.outcome)},{" "}
            {money(previous.amount_paid)})
          </li>
        ))}
      </ul>
    </section>
  );
}

export function ClaimPage({ id }: Readonly<{ id: string }>) {
  const { data: claim, failed } = useApi<ClaimDetail>(`/api/claims/${id}`);
  if (!claim) return <p>{failed ? "Could not load the claim" : "Loading"}</p>;

  return (
    <>
      <h1>
        <span className="number">{claim.claim_id}</span> {claim.summary}
      </h1>
      <p>
        <Badge status={claim.status} /> {label(claim.claim_type)},{" "}
        {claim.incident_location}. Incident {claim.incident_date}, filed{" "}
        {claim.submitted_on}.
      </p>
      <div className="columns">
        <div>
          <section className="panel">
            <h2>Customer's story</h2>
            <p>{claim.story}</p>
            <h3>Items claimed: {money(claim.amount_claimed)}</h3>
            <ul>
              {claim.items.map((item) => (
                <li key={item.description}>
                  {item.description}: {money(item.amount)}
                </li>
              ))}
            </ul>
            <h3>Documents</h3>
            {claim.documents.map((document) => (
              <details key={document.name}>
                <summary>{document.name}</summary>
                <p>{document.content}</p>
              </details>
            ))}
          </section>
          <PolicyPanel id={claim.policy_id} />
          <CustomerPanel id={claim.customer_id} />
        </div>
        <div>
          <Decision claim={claim} />
          <section className="panel">
            <h2>Agent's steps</h2>
            {claim.steps.length === 0 && <p>No steps yet</p>}
            <ol className="steps">
              {claim.steps.map((step, index) => (
                <li key={index} className={step.kind}>
                  <span>{label(step.kind)}</span>
                  <code>{step.text}</code>
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>
    </>
  );
}
