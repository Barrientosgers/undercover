"""Fill the database from data/, replacing what is there."""

import json

from backend import db

DATA = db.ROOT / "data"
SOURCES = {
    "policy": ("policies.json", "policy_id"),
    "customer": ("customers.json", "customer_id"),
    "handler": ("handlers.json", "handler_id"),
}


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def seed() -> int:
    """Reset the database and return the number of claims."""
    db.path().unlink(missing_ok=True)
    claims = load("claims.json")
    with db.connect() as conn:
        conn.executescript(db.SCHEMA)
        for kind, (name, key) in SOURCES.items():
            conn.executemany(
                "INSERT INTO records VALUES (?, ?, ?)",
                [(kind, row[key], json.dumps(row)) for row in load(name)],
            )
        for kind in ("plans", "company"):
            conn.execute(
                "INSERT INTO records VALUES (?, ?, ?)",
                (kind, kind, json.dumps(load(f"{kind}.json"))),
            )
        for claim in claims:
            data = {k: v for k, v in claim.items() if k != "status"}
            conn.execute(
                "INSERT INTO claims (claim_id, data) VALUES (?, ?)",
                (claim["claim_id"], json.dumps(data)),
            )
    return len(claims)


if __name__ == "__main__":
    print(f"Seeded {seed()} claims")
