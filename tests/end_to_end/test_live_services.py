"""End-to-end integration and smoke tests executing against live FastAPI microservices."""

import time
import pytest
from integrations.customer_client import customer_client
from integrations.product_client import product_client
from integrations.order_client import order_client


@pytest.fixture(scope="module")
def check_live_services():
    """Ensure microservices are running before attempting live E2E tests."""
    c_ok = customer_client.check_health().get("success", False)
    p_ok = product_client.check_health().get("success", False)
    o_ok = order_client.check_health().get("success", False)

    if not (c_ok and p_ok and o_ok):
        pytest.skip("One or more live microservices are not running. Start services on ports 8001, 8002, 8003.")


class TestLiveMicroserviceLifecycle:
    """Full lifecycle testing against live running services."""

    def test_live_full_crud_and_cascade(self, check_live_services) -> None:
        ts = int(time.time())

        # 1. Customer CRUD
        c_res = customer_client.create_customer(
            name="Diana Prince",
            email=f"diana_{ts}@themyscira.org",
            phone="+1-555-4321",
            address="Paradise Island",
        )
        assert c_res["success"] is True
        cust_id = c_res["customer"]["id"]

        get_c = customer_client.get_customer(cust_id)
        assert get_c["success"] is True
        assert get_c["customer"]["name"] == "Diana Prince"

        patch_c = customer_client.patch_customer(cust_id, {"phone": "+1-555-8888"})
        assert patch_c["success"] is True

        # 2. Product CRUD
        p_res = product_client.create_product(
            name=f"Lasso of Truth {ts}",
            sku=f"LASSO-{ts}",
            price=299.99,
            stock_quantity=5,
            category="Artifacts",
        )
        assert p_res["success"] is True
        prod_id = p_res["product"]["id"]

        get_p = product_client.get_product(prod_id)
        assert get_p["success"] is True

        # Search product
        search_p = product_client.search_products(query="Lasso")
        assert search_p["success"] is True
        assert any(p["id"] == prod_id for p in search_p["products"])

        # 3. Order Placement & Tracking
        o_res = order_client.create_order(
            customer_id=cust_id,
            items=[{
                "product_id": prod_id,
                "product_name": f"Lasso of Truth {ts}",
                "quantity": 1,
                "unit_price": 299.99,
            }],
            shipping_address="Themyscira Embassy, Washington DC",
            notes="Handle with divine care",
        )
        assert o_res["success"] is True
        order_id = o_res["order"]["id"]
        assert o_res["order"]["total_amount"] == 299.99

        # Get by customer
        by_cust = order_client.get_orders_by_customer(cust_id)
        assert by_cust["success"] is True
        assert any(o["id"] == order_id for o in by_cust["orders"])

        # Update order status
        up_order = order_client.patch_order(order_id, {"status": "confirmed"})
        assert up_order["success"] is True
        assert up_order["order"]["status"] == "confirmed"

        # 4. Cleanup & Cascade Delete
        assert order_client.delete_order(order_id)["success"] is True
        assert product_client.delete_product(prod_id)["success"] is True
        assert customer_client.delete_customer(cust_id)["success"] is True

        # 5. 404 Guards
        missing_customer = customer_client.get_customer(cust_id)
        missing_product = product_client.get_product(prod_id)
        missing_order = order_client.get_order(order_id)
        assert missing_customer.get("status_code") == 404, missing_customer
        assert missing_product.get("status_code") == 404, missing_product
        assert missing_order.get("status_code") == 404, missing_order
