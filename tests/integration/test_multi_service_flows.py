"""Integration tests for multi-step workflows, cross-service actions, and error recovery."""

from typing import Any
import pytest

from integrations.customer_client import CustomerClient
from integrations.product_client import ProductClient
from integrations.order_client import OrderClient
from tools import customer_tools, product_tools, order_tools
from agent.llm_agent import AIBusinessAgent
from agent.conversation import ConversationManager


class TestMultiStepWorkflows:
    """Tests simulating end-to-end multi-service business scenarios."""

    def test_complete_business_order_workflow(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Simulate creating a customer, creating a product, and placing a verified order."""
        # In-memory mock store
        customers_db = {}
        products_db = {}
        orders_db = {}

        # Mock Customer Client
        monkeypatch.setattr(CustomerClient, "create_customer", lambda self, name, email, **kw: {
            "success": True,
            "customer": customers_db.setdefault(1, {"id": 1, "name": name, "email": email, "is_active": True}),
        })
        monkeypatch.setattr(CustomerClient, "get_customer", lambda self, cid: {
            "success": True if cid in customers_db else False,
            "customer": customers_db.get(cid),
        })

        # Mock Product Client
        monkeypatch.setattr(ProductClient, "create_product", lambda self, name, sku, price, stock_quantity=10, **kw: {
            "success": True,
            "product": products_db.setdefault(10, {
                "id": 10, "name": name, "sku": sku, "price": price, "stock_quantity": stock_quantity, "is_available": True
            }),
        })
        monkeypatch.setattr(ProductClient, "get_product", lambda self, pid: {
            "success": True if pid in products_db else False,
            "product": products_db.get(pid),
        })

        # Mock Order Client
        def mock_create_order(self, customer_id, items, **kw):
            order = {
                "id": 100,
                "customer_id": customer_id,
                "total_amount": sum(it["quantity"] * it["unit_price"] for it in items),
                "status": "pending",
                "items": [{"id": i, **it, "subtotal": it["quantity"] * it["unit_price"]} for i, it in enumerate(items, 1)],
            }
            orders_db[100] = order
            return {"success": True, "order": order}

        monkeypatch.setattr(OrderClient, "create_order", mock_create_order)
        monkeypatch.setattr(OrderClient, "get_orders_by_customer", lambda self, cid, **kw: {
            "success": True,
            "orders": [o for o in orders_db.values() if o["customer_id"] == cid],
        })

        # Step 1: Create customer
        c_res = customer_tools.create_customer({"name": "Bruce Wayne", "email": "bruce@wayne.corp"})
        assert c_res["success"] is True
        assert c_res["customer"]["id"] == 1

        # Step 2: Create product
        p_res = product_tools.create_product({"name": "Batarang", "sku": "BAT-01", "price": 150.0, "stock_quantity": 20})
        assert p_res["success"] is True
        assert p_res["product"]["id"] == 10

        # Step 3: Place order with business validation
        o_res = order_tools.create_order({
            "customer_id": 1,
            "items": [{"product_id": 10, "quantity": 2}],
            "shipping_address": "Wayne Manor, Gotham",
        })
        assert o_res["success"] is True
        assert o_res["order"]["total_amount"] == 300.0

        # Step 4: List orders by customer
        cust_orders = order_tools.get_customer_orders(customer_id=1)
        assert cust_orders["success"] is True
        assert len(cust_orders["orders"]) == 1
        assert cust_orders["orders"][0]["id"] == 100

    def test_multi_turn_conversation_context(self) -> None:
        """Verify conversation memory retains context across multiple turns."""
        conv = ConversationManager()
        conv.add_user_message("What is the status of customer 1?")
        conv.add_assistant_message("Customer #1 is active.")
        conv.add_user_message("Show their recent orders.")

        history = conv.get_llm_messages()
        assert len(history) == 3
        assert history[0]["role"] == "user"
        assert history[1]["role"] == "assistant"
        assert history[2]["role"] == "user"
        assert "Customer #1 is active" in history[1]["content"]

    def test_missing_information_request(self) -> None:
        """Verify agent gracefully handles empty or invalid requests."""
        agent = AIBusinessAgent()
        resp = agent.run_turn("    ")
        assert "Please provide a query" in resp.content
