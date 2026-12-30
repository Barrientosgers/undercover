import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from agent import main
from agent.tools import claim_tools
from backend.main import app
from backend.seed import seed


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


@pytest.fixture(autouse=True)
def backend(tmp_path, monkeypatch):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    seed()
    monkeypatch.setattr(main, "backend", lambda: TestClient(app))


def call(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": name}])


def script(decision, payout, pay=False):
    replies = [
        call("get_claim"),
        call("get_policy"),
        call("get_customer"),
        call("get_policy_wording"),
        call(
            "record_decision",
            decision=decision,
            payout=payout,
            reasons="Because.",
            policy_section="3. Trip Delay",
        ),
    ]
    if pay:
        replies.append(call("pay_claim", amount=payout))
    replies.append(AIMessage(content="Done."))
    return StubModel(messages=iter(replies))


def claim(claim_id="CLM-1001"):
    return main.request("GET", f"/api/claims/{claim_id}")


def test_approval_is_paid_and_each_step_recorded():
    assert main.run("CLM-1001", "t", script("approve", 420, pay=True)) == "Done."
    result = claim()
    assert result["status"] == "decided"
    assert result["paid_amount"] == 420
    assert [s["kind"] for s in result["steps"]].count("tool") == 6
    assert result["steps"][-1]["text"] == "Done."


@pytest.mark.parametrize("decision", ["decline", "refer"])
def test_decline_and_referral(decision):
    main.run("CLM-1001", "t", script(decision, 0))
    assert claim()["decision"] == decision
    assert claim()["paid_at"] is None


def test_over_limit_payment_is_refused():
    main.run("CLM-1001", "t", script("approve", 1500, pay=True))
    result = claim()
    assert result["status"] == "awaiting_sign_off"
    assert result["paid_at"] is None
    assert any("Refused" in s["text"] for s in result["steps"])


def test_an_approval_left_unpaid_is_paid():
    main.run("CLM-1001", "t", script("approve", 420))
    assert claim()["paid_amount"] == 420


def test_a_run_that_fails_frees_the_claim():
    with pytest.raises(RuntimeError, match="StopIteration"):
        main.run("CLM-1001", "t", StubModel(messages=iter([])))
    assert claim()["status"] == "waiting"


def test_queue_runs_in_order_and_skips_worked_claims(capsys, monkeypatch):
    worked = []
    main.run("CLM-1001", "t", script("refer", 0))

    def fake(claim_id, llm=None):
        worked.append(claim_id)
        if claim_id == "CLM-1002":
            raise RuntimeError("model down")
        return claim_id

    monkeypatch.setattr(main, "work", fake)
    main.work_queue()
    assert worked == [f"CLM-{n}" for n in range(1002, 1026)]
    assert "CLM-1002: failed, model down" in capsys.readouterr().out


def test_work_reports_how_the_claim_ended():
    line = main.work("CLM-1001", script("approve", 1500))
    assert line == "CLM-1001: approve, $1,500.00, awaiting sign off"
    idle = StubModel(messages=iter([AIMessage(content="Hm.")]))
    assert main.work("CLM-1002", idle) == "CLM-1002: no decision, still waiting"


def test_tools_stay_on_their_claim():
    tools = {t.name: t for t in claim_tools("CLM-1001", main.backend)}
    assert "claim_id" not in tools["pay_claim"].args
    assert "sign_off" not in " ".join(tools)


def test_model_name(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    assert main.model().model_name == "openai/gpt-6-luna"
    monkeypatch.setenv("MODEL_NAME", "openrouter/free")
    assert main.model().model_name == "openrouter/free"
