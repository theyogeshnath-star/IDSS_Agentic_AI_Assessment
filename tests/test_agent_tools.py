"""Compatibility tests for the CLI-facing agent API."""

import pytest

import tools
from agent import llm_agent
from agent.orchestrator import _RECENT_MUTATIONS


@pytest.fixture(autouse=True)
def clear_recent_mutations():
    _RECENT_MUTATIONS.clear()
    yield
    _RECENT_MUTATIONS.clear()


def test_chat_uses_service_tool_results_not_model_claims(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    responses = iter(
        [
            {
                "message": {
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "function": {
                                "name": "get_customer",
                                "arguments": {"customer_id": 5},
                            },
                        }
                    ]
                }
            },
            {"message": {"content": "The customer is Alice."}},
        ]
    )
    monkeypatch.setattr(llm_agent, "ask_ollama", lambda _: next(responses))
    monkeypatch.setattr(
        tools,
        "get_customer",
        lambda customer_id: {
            "success": True,
            "customer": {
                "id": customer_id,
                "name": "Alice",
                "email": "alice@example.com",
                "is_active": True,
            },
        },
    )

    answer = llm_agent.chat("Show me customer 5")

    assert "Customer #5: Alice" in answer
    assert "The customer is Alice" not in answer


def test_chat_does_not_repeat_unverified_business_claims(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        llm_agent,
        "ask_ollama",
        lambda _: {"message": {"content": "Customer #7 has three orders."}},
    )

    answer = llm_agent.chat("How many orders does customer 7 have?")

    assert "couldn't retrieve" in answer
    assert "three orders" not in answer


def test_mutations_require_confirmation_and_honor_cancellation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[dict[str, str]] = []
    monkeypatch.setattr(
        tools,
        "create_customer",
        lambda payload: calls.append(payload)
        or {"success": True, "customer": {"id": 5}},
    )
    tool_call = {
        "function": {
            "name": "create_customer",
            "arguments": {"name": "Ada", "email": "ada@example.com"},
        }
    }

    pending = llm_agent.execute_tool(tool_call)
    cancelled = llm_agent.execute_tool(tool_call, confirm=lambda _: False)
    approved = llm_agent.execute_tool(tool_call, confirm=lambda _: True)

    assert pending["success"] is False
    assert "confirmation required" in pending["message"].lower()
    assert cancelled["success"] is False
    assert "cancelled" in cancelled["message"].lower()
    assert approved["success"] is True
    assert calls == [{"name": "Ada", "email": "ada@example.com"}]
