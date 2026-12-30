import json

import pytest

from backend import db

CLAIM = "/api/claims/CLM-1001"


def decide(client, payout, decision="approve", claim=CLAIM):
    client.post(f"{claim}/start")
    return client.post(
        f"{claim}/decision",
        json={
            "decision": decision,
            "payout": payout,
            "reasons": "Covered.",
            "policy_section": "3. Trip Delay",
        },
    )


def pay(client, amount):
    return client.post(f"{CLAIM}/payment", json={"amount": amount})


def sign_off(client, handler="HND-01"):
    return client.post(f"{CLAIM}/sign-off", json={"handler_id": handler})


def test_at_the_limit_is_paid_without_sign_off(client):
    assert decide(client, 1000.00).json()["status"] == "decided"
    assert pay(client, 1000.00).json()["paid_amount"] == 1000.00


def test_over_the_limit_waits_for_sign_off(client):
    assert decide(client, 1000.01).json()["status"] == "awaiting_sign_off"
    refused = pay(client, 1000.01)
    assert refused.status_code == 409
    assert "sign-off" in refused.json()["detail"]
    signed = sign_off(client).json()
    assert signed["status"] == "decided"
    assert signed["paid_amount"] == 1000.01
    assert signed["signed_off_by"] == "HND-01"
    assert pay(client, 1000.01).status_code == 409
    assert sign_off(client).status_code == 409


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_only_approvals_are_paid(client, decision):
    decide(client, 0, decision)
    assert pay(client, 10).status_code == 409


def test_payment_must_match_and_happen_once(client):
    decide(client, 420)
    assert pay(client, 421).status_code == 409
    assert pay(client, 420).status_code == 200
    assert pay(client, 420).status_code == 409


def test_payout_must_suit_the_decision(client):
    assert decide(client, 0).status_code == 422
    assert decide(client, 5, "decline").status_code == 422


def test_only_a_claim_in_progress_is_decided(client):
    body = {
        "decision": "refer",
        "payout": 0,
        "reasons": "x",
        "policy_section": "x",
    }
    assert client.post(f"{CLAIM}/decision", json=body).status_code == 409
    assert client.post(f"{CLAIM}/start").status_code == 200
    assert client.post(f"{CLAIM}/start").status_code == 409
    assert client.post(f"{CLAIM}/release").json()["status"] == "waiting"
    assert client.post(f"{CLAIM}/release").status_code == 409
    assert client.post("/api/claims/CLM-9999/start").status_code == 404


def test_steps_are_kept_until_the_claim_restarts(client):
    step = {"kind": "tool", "text": "get_claim"}
    client.post(f"{CLAIM}/start")
    assert len(client.post(f"{CLAIM}/steps", json=step).json()["steps"]) == 1
    client.post(f"{CLAIM}/release")
    assert client.post(f"{CLAIM}/start").json()["steps"] == []


def test_sign_off_needs_an_authorized_handler(client):
    decide(client, 2000)
    assert sign_off(client, "HND-99").status_code == 404
    with db.connect() as conn:
        conn.execute(
            "UPDATE records SET data = ? WHERE id = 'HND-03'",
            (json.dumps({"can_approve_over_limit": False}),),
        )
    assert sign_off(client, "HND-03").status_code == 403
