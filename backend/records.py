"""Reading UnderCover's records."""

import json
import sqlite3

from fastapi import APIRouter, HTTPException

from backend import db

router = APIRouter(prefix="/api")


def record(kind: str, record_id: str):
    with db.connect() as conn:
        row = conn.execute(
            "SELECT data FROM records WHERE kind = ? AND id = ?", (kind, record_id)
        ).fetchone()
    if row is None:
        raise HTTPException(404, f"No {kind} {record_id}")
    return json.loads(row["data"])


def claim_row(conn: sqlite3.Connection, claim_id: str) -> sqlite3.Row:
    row = conn.execute(
        "SELECT * FROM claims WHERE claim_id = ?", (claim_id,)
    ).fetchone()
    if row is None:
        raise HTTPException(404, f"No claim {claim_id}")
    return row


def claim_view(row: sqlite3.Row) -> dict:
    """Join a claim's facts with where it stands."""
    state = dict(row)
    return json.loads(state.pop("data")) | state


@router.get("/claims", operation_id="list_claims")
def list_claims() -> list[dict]:
    """List every claim in queue order."""
    with db.connect() as conn:
        rows = conn.execute("SELECT * FROM claims ORDER BY claim_id").fetchall()
    return [claim_view(row) for row in rows]


@router.get("/claims/{claim_id}", operation_id="get_claim")
def get_claim(claim_id: str) -> dict:
    """Get one claim with its decision, payment and the agent's steps."""
    with db.connect() as conn:
        claim = claim_view(claim_row(conn, claim_id))
        steps = conn.execute(
            "SELECT kind, text, at FROM steps WHERE claim_id = ? ORDER BY id",
            (claim_id,),
        ).fetchall()
    return claim | {"steps": [dict(step) for step in steps]}


@router.get("/policies/{policy_id}", operation_id="get_policy")
def get_policy(policy_id: str) -> dict:
    """Get a policy."""
    return record("policy", policy_id)


@router.get("/customers/{customer_id}", operation_id="get_customer")
def get_customer(customer_id: str) -> dict:
    """Get a customer with their claim history."""
    return record("customer", customer_id)


@router.get("/plans", operation_id="get_plans")
def get_plans() -> dict:
    """Get the three plans and the add-ons."""
    return record("plans", "plans")


@router.get("/handlers", operation_id="list_handlers")
def list_handlers() -> list[dict]:
    """List the claims handlers."""
    with db.connect() as conn:
        rows = conn.execute(
            "SELECT data FROM records WHERE kind = 'handler' ORDER BY id"
        ).fetchall()
    return [json.loads(row["data"]) for row in rows]


@router.get("/policy-wording", operation_id="get_policy_wording")
def get_policy_wording() -> dict[str, str]:
    """Get the policy wording."""
    return {"text": (db.ROOT / "data/policy_wording.md").read_text(encoding="utf-8")}


@router.get("/instructions", operation_id="get_instructions")
def get_instructions() -> dict[str, str]:
    """Get the agent's instructions."""
    path = db.ROOT / "backend/instructions.md"
    return {"text": path.read_text(encoding="utf-8")}
