"""Unit tests for the Orchestrator, confirmation gating, and duplicate mutation protection."""

import pytest
import tools
from agent.orchestrator import Orchestrator


class TestOrchestratorConfirmationGating:
    """Verify safety confirmation gating and duplicate mutations."""

    def test_read_operations_do_not_require_confirmation(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(tools, "get_customer", lambda customer_id: {"success": True, "customer": {"id": customer_id, "name": "Alice"}})

        orchestrator = Orchestrator()
        tool_call = {
            "function": {
                "name": "get_customer",
                "arguments": {"customer_id": 1},
            }
        }
        res, trace, pending = orchestrator.execute_tool_call(tool_call)

        assert pending is None
        assert res["success"] is True
        assert trace.success is True
        assert trace.tool_name == "get_customer"

    def test_mutations_without_callback_return_pending_confirmation(self) -> None:
        orchestrator = Orchestrator(confirm_callback=None)
        tool_call = {
            "function": {
                "name": "delete_customer",
                "arguments": {"customer_id": 5},
            }
        }
        res, trace, pending = orchestrator.execute_tool_call(tool_call)

        assert pending is not None
        assert pending["tool_name"] == "delete_customer"
        assert "Warning" in pending["prompt"] or "Delete" in pending["prompt"]

    def test_mutations_with_declined_callback_abort(self) -> None:
        orchestrator = Orchestrator(confirm_callback=lambda prompt: False)
        tool_call = {
            "function": {
                "name": "delete_customer",
                "arguments": {"customer_id": 5},
            }
        }
        res, trace, pending = orchestrator.execute_tool_call(tool_call)

        assert pending is None
        assert res["success"] is False
        assert "cancelled" in res["message"].lower()

    def test_mutations_with_approved_callback_execute(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(tools, "delete_customer", lambda customer_id: {"success": True, "customer": {"id": customer_id}})

        orchestrator = Orchestrator(confirm_callback=lambda prompt: True)
        tool_call = {
            "function": {
                "name": "delete_customer",
                "arguments": {"customer_id": 5},
            }
        }
        res, trace, pending = orchestrator.execute_tool_call(tool_call)

        assert pending is None
        assert res["success"] is True
        assert res["customer"]["id"] == 5

    def test_duplicate_mutations_in_same_turn_blocked(self, monkeypatch: pytest.MonkeyPatch) -> None:
        calls = []
        monkeypatch.setattr(tools, "delete_product", lambda product_id: calls.append(product_id) or {"success": True, "product": {"id": product_id}})

        orchestrator = Orchestrator(confirm_callback=lambda prompt: True)
        tool_call = {
            "function": {
                "name": "delete_product",
                "arguments": {"product_id": 10},
            }
        }

        # First call: executes
        res1, trace1, _ = orchestrator.execute_tool_call(tool_call)
        assert res1["success"] is True
        assert len(calls) == 1

        # Second call in same turn: blocked
        res2, trace2, _ = orchestrator.execute_tool_call(tool_call)
        assert res2["success"] is False
        assert "Duplicate mutation blocked" in res2["message"]
        assert len(calls) == 1

    @pytest.mark.parametrize(
        ("name", "arguments", "expected_message"),
        [
            ("create_customer", {"name": "Ada"}, "email"),
            (
                "create_product",
                {"name": "Pen", "sku": "PEN-1", "price": float("nan")},
                "finite",
            ),
            ("delete_order", {"order_id": 0}, "positive integer"),
        ],
    )
    def test_invalid_mutations_are_rejected_before_confirmation(
        self,
        name: str,
        arguments: dict[str, object],
        expected_message: str,
    ) -> None:
        orchestrator = Orchestrator(
            confirm_callback=lambda _: pytest.fail(
                "Invalid mutation input must not request confirmation."
            )
        )

        result, _, pending = orchestrator.execute_tool_call(
            {"function": {"name": name, "arguments": arguments}}
        )

        assert pending is None
        assert result["success"] is False
        assert expected_message in result["message"].lower()
