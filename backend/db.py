"""The SQLite database."""

import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SCHEMA = """
CREATE TABLE records (kind TEXT, id TEXT, data TEXT, PRIMARY KEY (kind, id));
CREATE TABLE claims (
    claim_id TEXT PRIMARY KEY,
    data TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting',
    decision TEXT,
    payout REAL,
    reasons TEXT,
    policy_section TEXT,
    paid_amount REAL,
    paid_at TEXT,
    signed_off_by TEXT,
    signed_off_at TEXT
);
CREATE TABLE steps (
    id INTEGER PRIMARY KEY,
    claim_id TEXT NOT NULL,
    kind TEXT NOT NULL,
    text TEXT NOT NULL,
    at TEXT NOT NULL
);
"""


def path() -> Path:
    """Return the database file, which UNDERCOVER_DB can move."""
    return Path(os.getenv("UNDERCOVER_DB") or ROOT / "undercover.db")


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    """Open the database, committing on success."""
    db = sqlite3.connect(path())
    db.row_factory = sqlite3.Row
    try:
        with db:
            yield db
    finally:
        db.close()
