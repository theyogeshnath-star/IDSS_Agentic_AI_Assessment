"""Unit tests for AIBusinessAgent orchestration and Ollama integration."""

import httpx
import pytest
import tools

from agent.llm_agent import AIBusinessAgent
from agent.conversation import ConversationManager


class TestAIBusinessAgent:
    """Test LLM Agent turn processing and multi-step orchestration."""

    def test_multi_tool_chain_customer_and_orders(self, monkeypatch: pytest.MonkeyPatch) -> None:
        # Mock Customer tool
        monkeypatch.setattr(tools, "get_customer", lambda customer_id: {
            "success": True,
            "customer": {"id": customer_id, "name": "Jane Doe", "email": "jane@example.com"},
        })
        # Mock Order tool
        monkeypatch.setattr(tools, "get_customer_orders", lambda customer_id, **kwargs: {
            "success": True,
            "orders": [{"id": 101, "customer_id": customer_id, "status": "delivered", "total_amount": 120.0}],
        })

        # Mock Ollama returning sequential tool calls then final answer
        responses = iter([
            {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {"id": "call_1", "function": {"name": "get_customer", "arguments": {"customer_id": 1}}},
                        {"id": "call_2", "function": {"name": "get_customer_orders", "arguments": {"customer_id": 1}}},
                    ],
                }
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Here is customer #1 (Jane Doe) and their 1 order.",
                }
            },
        ])

        agent = AIBusinessAgent()
        monkeypatch.setattr(agent, "call_ollama", lambda msgs: next(responses))

        conv = ConversationManager()
        resp = agent.run_turn("Show customer ID 1 and all their orders.", conversation=conv)

        assert resp.success is True
        assert len(resp.traces) == 2
        assert "Jane Doe" in resp.content or "Customer #1" in resp.content

    def test_ollama_offline_fallback(self, monkeypatch: pytest.MonkeyPatch) -> None:
        agent = AIBusinessAgent()

        def fail_ollama(msgs):
            raise httpx.ConnectError("Offline", request=httpx.Request("POST", "http://localhost:11434"))

        monkeypatch.setattr(agent, "call_ollama", fail_ollama)

        resp = agent.run_turn("Show all customers.")
        assert resp.success is False
        assert "Ollama Service Unavailable" in resp.content
        assert "ollama run llama3.2:3b" in resp.content

    def test_iteration_limit_enforced(self, monkeypatch: pytest.MonkeyPatch) -> None:
        agent = AIBusinessAgent()
        agent.max_iterations = 3

        # Always returns another tool call to trigger limit
        infinite_tool_response = {
            "message": {
                "role": "assistant",
                "tool_calls": [
                    {"id": "loop", "function": {"name": "list_customers", "arguments": {}}},
                ],
            }
        }
        monkeypatch.setattr(agent, "call_ollama", lambda msgs: infinite_tool_response)
        monkeypatch.setattr(tools, "list_customers", lambda **kwargs: {"success": True, "customers": []})

        resp = agent.run_turn("List customers in a loop")
        assert len(resp.traces) == 3
        assert "Iteration Limit Reached" in resp.content or resp.success is True
