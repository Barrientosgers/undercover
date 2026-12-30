from fastapi.testclient import TestClient

from backend import db
from backend.main import app
from backend.seed import seed


def test_queue(client):
    claims = client.get("/api/claims").json()
    assert [c["claim_id"] for c in claims] == [f"CLM-{n}" for n in range(1001, 1026)]
    assert {c["status"] for c in claims} == {"waiting"}
    assert seed() == 25


def test_claim(client):
    claim = client.get("/api/claims/CLM-1001").json()
    assert claim["story"]
    assert claim["items"]
    assert claim["documents"]
    assert claim["steps"] == []
    assert client.get("/api/claims/CLM-9999").status_code == 404


def test_reference_records(client):
    assert client.get("/api/policies/POL-2001").json()["plan"] == "premium"
    assert client.get("/api/customers/CUS-3001").json()["previous_claims"]
    assert client.get("/api/policies/NONE").status_code == 404
    assert len(client.get("/api/plans").json()["plans"]) == 3
    assert len(client.get("/api/handlers").json()) == 3
    assert "Policy Wording" in client.get("/api/policy-wording").json()["text"]
    assert "UnderCover Agent" in client.get("/api/instructions").json()["text"]


def test_startup_seeds_a_missing_database():
    db.path().unlink()
    with TestClient(app) as client:
        assert len(client.get("/api/claims").json()) == 25


def test_every_operation_is_described():
    schema = app.openapi()
    operations = [op for path in schema["paths"].values() for op in path.values()]
    for operation in operations:
        assert operation["operationId"]
        assert "\n" not in operation["description"]
        assert all(p["required"] for p in operation.get("parameters", []))
        if "requestBody" in operation:
            assert operation["requestBody"]["required"]
    for model in schema.get("components", {}).get("schemas", {}).values():
        if model["title"] not in ("ValidationError", "HTTPValidationError"):
            assert set(model["required"]) == set(model["properties"])
