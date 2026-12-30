"""Working a claim: decisions, payment and sign-off."""

import sqlite3
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, model_validator

from backend import db
from backend.records import claim_row, get_claim, record

router = APIRouter(prefix="/api/claims/{claim_id}")


class Step(BaseModel):
    kind: Literal["tool", "result", "reply"]
    text: str


class Decision(BaseModel):
    decision: Literal["approve", "decline", "refer"]
    payout: float = Field(ge=0)
    reasons: str = Field(min_length=1)
    policy_section: str = Field(min_length=1)

    @model_validator(mode="after")
    def payout_matches_decision(self):
        if (self.decision == "approve") != (self.payout > 0):
            raise ValueError("An approval pays more than 0. Otherwise the payout is 0.")
        return self


class Payment(BaseModel):
    amount: float = Field(gt=0)


class SignOff(BaseModel):
    handler_id: str


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def cents(amount: float) -> int:
    return round(amount * 100)


def over_limit(amount: float) -> bool:
    limit = record("company", "company")["payout_approval_limit"]
    return cents(amount) > cents(limit)


def move(conn: sqlite3.Connection, claim_id: str, from_status: str, to: str) -> None:
    """Change a claim's status, only from the status given."""
    claim_row(conn, claim_id)
    changed = conn.execute(
        "UPDATE claims SET status = ? WHERE claim_id = ? AND status = ?",
        (to, claim_id, from_status),
    ).rowcount
    if not changed:
        raise HTTPException(409, f"Claim {claim_id} is not {from_status}")


def pay(conn: sqlite3.Connection, claim_id: str, amount: float) -> None:
    """The only place money is paid, so the sign-off rule cannot be bypassed."""
    claim = claim_row(conn, claim_id)
    if claim["decision"] != "approve":
        raise HTTPException(409, "Only an approved claim can be paid")
    if cents(amount) != cents(claim["payout"]):
        raise HTTPException(409, "The amount does not match the approved payout")
    if over_limit(amount) and not claim["signed_off_by"]:
        raise HTTPException(409, "This payout needs a handler's sign-off")
    paid = conn.execute(
        "UPDATE claims SET paid_amount = payout, paid_at = ? "
        "WHERE claim_id = ? AND paid_at IS NULL",
        (now(), claim_id),
    ).rowcount
    if not paid:
        raise HTTPException(409, "This claim has already been paid")


@router.post("/start", operation_id="start_claim")
def start_claim(claim_id: str) -> dict:
    """Start work on a waiting claim."""
    with db.connect() as conn:
        move(conn, claim_id, "waiting", "in_progress")
        conn.execute("DELETE FROM steps WHERE claim_id = ?", (claim_id,))
    return get_claim(claim_id)


@router.post("/release", operation_id="release_claim")
def release_claim(claim_id: str) -> dict:
    """Return a claim in progress to the queue."""
    with db.connect() as conn:
        move(conn, claim_id, "in_progress", "waiting")
    return get_claim(claim_id)


@router.post("/steps", operation_id="add_step")
def add_step(claim_id: str, step: Step) -> dict:
    """Record one step of the agent's work."""
    with db.connect() as conn:
        claim_row(conn, claim_id)
        conn.execute(
            "INSERT INTO steps (claim_id, kind, text, at) VALUES (?, ?, ?, ?)",
            (claim_id, step.kind, step.text, now()),
        )
    return get_claim(claim_id)


@router.post("/decision", operation_id="record_decision")
def record_decision(claim_id: str, decision: Decision) -> dict:
    """Record the decision on a claim in progress."""
    waits = decision.decision == "approve" and over_limit(decision.payout)
    with db.connect() as conn:
        status = "awaiting_sign_off" if waits else "decided"
        move(conn, claim_id, "in_progress", status)
        conn.execute(
            "UPDATE claims SET decision = ?, payout = ?, reasons = ?, "
            "policy_section = ? WHERE claim_id = ?",
            (
                decision.decision,
                decision.payout,
                decision.reasons,
                decision.policy_section,
                claim_id,
            ),
        )
    return get_claim(claim_id)


@router.post("/payment", operation_id="pay_claim")
def pay_claim(claim_id: str, payment: Payment) -> dict:
    """Pay an approved claim the amount given."""
    with db.connect() as conn:
        pay(conn, claim_id, payment.amount)
    return get_claim(claim_id)


@router.post("/sign-off", operation_id="sign_off_claim")
def sign_off_claim(claim_id: str, sign_off: SignOff) -> dict:
    """Sign off a payout over the limit, which pays it."""
    if not record("handler", sign_off.handler_id)["can_approve_over_limit"]:
        raise HTTPException(403, "This handler cannot sign off")
    with db.connect() as conn:
        move(conn, claim_id, "awaiting_sign_off", "decided")
        conn.execute(
            "UPDATE claims SET signed_off_by = ?, signed_off_at = ? WHERE claim_id = ?",
            (sign_off.handler_id, now(), claim_id),
        )
        pay(conn, claim_id, claim_row(conn, claim_id)["payout"])
    return get_claim(claim_id)
