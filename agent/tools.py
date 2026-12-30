"""The agent's tools. Each one works only on the claim it was given."""

import json
from collections.abc import Callable
from typing import Literal

import httpx
from langchain_core.tools import BaseTool, tool


def reply(response: httpx.Response) -> str:
    """Return the backend's answer, including why it refused a request."""
    if response.is_server_error:
        response.raise_for_status()
    if response.is_error:
        return f"Refused: {json.dumps(response.json()['detail'])}"
    return response.text


def claim_tools(claim_id: str, backend: Callable[[], httpx.Client]) -> list[BaseTool]:
    """Return the tools for working one claim."""
    path = f"/api/claims/{claim_id}"

    def get(url: str) -> str:
        with backend() as client:
            return reply(client.get(url))

    def post(url: str, body: dict) -> str:
        with backend() as client:
            return reply(client.post(url, json=body))

    def claim_field(name: str) -> str:
        return json.loads(get(path))[name]

    @tool
    def get_claim() -> str:
        """Read the claim: the story, the items claimed and the documents."""
        claim = json.loads(get(path))
        del claim["steps"]
        return json.dumps(claim)

    @tool
    def get_policy() -> str:
        """Read the customer's policy."""
        return get(f"/api/policies/{claim_field('policy_id')}")

    @tool
    def get_customer() -> str:
        """Read the customer and their claim history."""
        return get(f"/api/customers/{claim_field('customer_id')}")

    @tool
    def get_policy_wording() -> str:
        """Read the policy wording."""
        return get("/api/policy-wording")

    @tool
    def record_decision(
        decision: Literal["approve", "decline", "refer"],
        payout: float,
        reasons: str,
        policy_section: str,
    ) -> str:
        """Record your decision. The payout is 0 unless you approve."""
        return post(
            f"{path}/decision",
            {
                "decision": decision,
                "payout": payout,
                "reasons": reasons,
                "policy_section": policy_section,
            },
        )

    @tool
    def pay_claim(amount: float) -> str:
        """Pay the approved payout."""
        return post(f"{path}/payment", {"amount": amount})

    return [
        get_claim,
        get_policy,
        get_customer,
        get_policy_wording,
        record_decision,
        pay_claim,
    ]
