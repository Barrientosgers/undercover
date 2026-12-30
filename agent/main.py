"""The UnderCover Agent."""

import json
import os
import uuid

import httpx
from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent.tools import claim_tools

load_dotenv(override=True)

BACKEND_URL = "http://localhost:8000"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"
STEP_LENGTH = 500


def backend() -> httpx.Client:
    """Return a client for the UnderCover backend."""
    return httpx.Client(base_url=BACKEND_URL, timeout=10)


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=OPENROUTER_BASE_URL,
        api_key=SecretStr(os.environ["OPENROUTER_API_KEY"]),
        reasoning_effort=None if name else "low",
        timeout=120,
        max_retries=5,
    )


def request(method: str, url: str, **kwargs):
    with backend() as client:
        response = client.request(method, url, **kwargs)
    response.raise_for_status()
    return response.json()


def steps(message: BaseMessage) -> list[tuple[str, str]]:
    """Describe a message as the steps a handler would follow."""
    if isinstance(message, ToolMessage):
        return [("result", f"{message.name}: {message.text}")]
    if not isinstance(message, AIMessage):
        return []
    calls = [
        ("tool", f"{call['name']} {json.dumps(call['args'])}")
        for call in message.tool_calls
    ]
    return ([("reply", message.text)] if message.text else []) + calls


def settle(path: str) -> None:
    """Leave no claim stuck after a run: free it, or pay what was approved."""
    claim = request("GET", path)
    if claim["status"] == "in_progress":
        request("POST", f"{path}/release")
    unpaid = claim["decision"] == "approve" and not claim["paid_at"]
    if claim["status"] == "decided" and unpaid:
        request("POST", f"{path}/payment", json={"amount": claim["payout"]})


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Work one waiting claim and return the agent's final reply."""
    path = f"/api/claims/{claim_id}"
    request("POST", f"{path}/start")
    final = ""
    try:
        agent = create_agent(
            llm or model(),
            tools=claim_tools(claim_id, backend),
            system_prompt=request("GET", "/api/instructions")["text"],
        )
        updates = agent.stream(
            {"messages": [{"role": "user", "content": f"Claim {claim_id}"}]},
            config={"configurable": {"thread_id": thread_id}},
            stream_mode="updates",
        )
        for update in updates:
            for node in update.values():
                for message in (node or {}).get("messages", []):
                    for kind, text in steps(message):
                        body = {"kind": kind, "text": text[:STEP_LENGTH]}
                        request("POST", f"{path}/steps", json=body)
                    if isinstance(message, AIMessage):
                        final = message.text
    finally:
        settle(path)
    return final


def work(claim_id: str, llm: BaseChatModel | None = None) -> str:
    """Work one claim on a new thread and return a line on how it ended."""
    run(claim_id, str(uuid.uuid4()), llm)
    claim = request("GET", f"/api/claims/{claim_id}")
    if claim["status"] == "waiting":
        return f"{claim_id}: no decision, still waiting"
    return (
        f"{claim_id}: {claim['decision']}, ${claim['payout']:,.2f}, "
        f"{claim['status'].replace('_', ' ')}"
    )


def work_queue(llm: BaseChatModel | None = None) -> None:
    """Work every waiting claim in queue order."""
    for claim in request("GET", "/api/claims"):
        if claim["status"] != "waiting":
            continue
        try:
            print(work(claim["claim_id"], llm), flush=True)
        except Exception as error:  # one failed claim must not stop the queue
            print(f"{claim['claim_id']}: failed, {error}", flush=True)
