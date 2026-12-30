import { useApi, type Claim, type Status } from "./api";
import { Badge } from "./Badge";
import { DECISION_LABELS, label, money, STATUS_LABELS } from "./format";

export function Queue() {
  const { data: claims, failed } = useApi<Claim[]>("/api/claims");
  if (!claims) return <p>{failed ? "Could not load the queue" : "Loading"}</p>;

  return (
    <>
      <h1>Claims queue</h1>
      <ul className="counts">
        {(Object.keys(STATUS_LABELS) as Status[]).map((status) => (
          <li key={status} className={`panel ${status}`}>
            <strong>
              {claims.filter((claim) => claim.status === status).length}
            </strong>
            {STATUS_LABELS[status]}
          </li>
        ))}
      </ul>
      <div className="panel scroll">
        <table>
          <thead>
            <tr>
              <th>Claim</th>
              <th>Type</th>
              <th>Summary</th>
              <th>Claimed</th>
              <th>Status</th>
              <th>Decision</th>
              <th>Payout</th>
            </tr>
          </thead>
          <tbody>
            {claims.map((claim) => (
              <tr key={claim.claim_id}>
                <td>
                  <a href={`#/claims/${claim.claim_id}`}>{claim.claim_id}</a>
                </td>
                <td>{label(claim.claim_type)}</td>
                <td>{claim.summary}</td>
                <td className="number">{money(claim.amount_claimed)}</td>
                <td>
                  <Badge status={claim.status} />
                </td>
                <td>{claim.decision && DECISION_LABELS[claim.decision]}</td>
                <td className="number">
                  {claim.payout === null ? "" : money(claim.payout)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
