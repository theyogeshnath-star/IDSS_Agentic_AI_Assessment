"""Unit tests for CustomerClient, ProductClient, and OrderClient."""

from typing import Any
import httpx
import pytest

from integrations.customer_client import CustomerClient
from integrations.product_client import ProductClient
from integrations.order_client import OrderClient


class TestCustomerClient:
    """Tests for CustomerClient operations."""

    def test_create_customer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        calls: list[dict[str, Any]] = []

        def fake_request(client_self, method, url, **kwargs):
            calls.append({"method": method, "url": str(url), "kwargs": kwargs})
            return httpx.Response(201, json={"id": 1, "name": "Alice", "email": "alice@example.com", "is_active": True})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test-customer:8001")
        res = client.create_customer("Alice", "alice@example.com")

        assert res["success"] is True
        assert res["customer"]["id"] == 1
        assert calls[0]["method"] == "POST"
        assert "/customers/" in calls[0]["url"]

    def test_get_customer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json={"id": 42, "name": "Bob", "email": "bob@example.com", "is_active": True})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test-customer:8001")
        res = client.get_customer(42)

        assert res["success"] is True
        assert res["customer"]["id"] == 42

    def test_list_customers(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json=[{"id": 1, "name": "Alice"}, {"id": 2, "name": "Bob"}])

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test-customer:8001")
        res = client.list_customers(skip=0, limit=10)

        assert res["success"] is True
        assert len(res["customers"]) == 2

    def test_update_and_patch_customer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        methods_called: list[str] = []

        def fake_request(client_self, method, url, **kwargs):
            methods_called.append(method)
            return httpx.Response(200, json={"id": 1, "name": "Alice Updated"})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test-customer:8001")

        res_put = client.update_customer(1, {"name": "Alice Updated", "email": "alice@example.com"})
        assert res_put["success"] is True
        assert methods_called[-1] == "PUT"

        res_patch = client.patch_customer(1, {"name": "Alice Updated"})
        assert res_patch["success"] is True
        assert methods_called[-1] == "PATCH"

    def test_delete_customer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json={"id": 1, "name": "Deleted"})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test-customer:8001")
        res = client.delete_customer(1)

        assert res["success"] is True
        assert res["customer"]["id"] == 1


class TestProductClient:
    """Tests for ProductClient operations."""

    def test_create_and_get_product(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            if method == "POST":
                return httpx.Response(201, json={"id": 10, "name": "Keyboard", "sku": "KB-1", "price": 49.99})
            return httpx.Response(200, json={"id": 10, "name": "Keyboard", "sku": "KB-1", "price": 49.99})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = ProductClient(base_url="http://test-product:8002")

        created = client.create_product("Keyboard", "KB-1", 49.99)
        assert created["success"] is True
        assert created["product"]["id"] == 10

        fetched = client.get_product(10)
        assert fetched["success"] is True
        assert fetched["product"]["sku"] == "KB-1"

    def test_search_products_filter(self, monkeypatch: pytest.MonkeyPatch) -> None:
        catalog = [
            {"id": 1, "name": "Wireless Mouse", "price": 25.0, "category": "Electronics"},
            {"id": 2, "name": "Ergonomic Keyboard", "price": 85.0, "category": "Electronics"},
            {"id": 3, "name": "Coffee Mug", "price": 12.0, "category": "Kitchen"},
        ]

        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json=catalog)

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = ProductClient(base_url="http://test-product:8002")

        # Search by keyword
        res_mouse = client.search_products(query="mouse")
        assert res_mouse["success"] is True
        assert len(res_mouse["products"]) == 1
        assert res_mouse["products"][0]["name"] == "Wireless Mouse"

        # Search by max_price
        res_price = client.search_products(max_price=30.0)
        assert len(res_price["products"]) == 2  # Mouse and Mug

        # Search with no match
        res_none = client.search_products(query="laptop")
        assert res_none["products"] == []

    def test_update_and_delete_product(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json={"id": 10, "name": "Keyboard"})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = ProductClient(base_url="http://test-product:8002")

        assert client.update_product(10, {"name": "Keyboard", "sku": "KB-1", "price": 45.0})["success"] is True
        assert client.patch_product(10, {"price": 39.99})["success"] is True
        assert client.delete_product(10)["success"] is True


class TestOrderClient:
    """Tests for OrderClient operations."""

    def test_create_and_get_order(self, monkeypatch: pytest.MonkeyPatch) -> None:
        order_data = {
            "id": 99,
            "customer_id": 5,
            "status": "pending",
            "total_amount": 50.0,
            "items": [{"id": 1, "product_id": 2, "product_name": "Mouse", "quantity": 2, "unit_price": 25.0, "subtotal": 50.0}],
        }

        def fake_request(client_self, method, url, **kwargs):
            if method == "POST":
                return httpx.Response(201, json=order_data)
            return httpx.Response(200, json=order_data)

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = OrderClient(base_url="http://test-order:8003")

        created = client.create_order(customer_id=5, items=[{"product_id": 2, "quantity": 2, "unit_price": 25.0}])
        assert created["success"] is True
        assert created["order"]["id"] == 99

        fetched = client.get_order(99)
        assert fetched["success"] is True
        assert fetched["order"]["status"] == "pending"

    def test_get_orders_by_customer(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            assert "/customer/5" in str(url)
            return httpx.Response(200, json=[{"id": 1, "customer_id": 5}, {"id": 2, "customer_id": 5}])

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = OrderClient(base_url="http://test-order:8003")
        res = client.get_orders_by_customer(5)

        assert res["success"] is True
        assert len(res["orders"]) == 2

    def test_update_patch_delete_order(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(200, json={"id": 99, "status": "shipped"})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = OrderClient(base_url="http://test-order:8003")

        assert client.update_order(99, {"status": "shipped"})["success"] is True
        assert client.patch_order(99, {"status": "shipped"})["success"] is True
        assert client.delete_order(99)["success"] is True


class TestBaseClientErrorHandling:
    """Tests for HTTP transport errors and status codes."""

    def test_timeout_handling(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            raise httpx.ReadTimeout("Request timed out", request=httpx.Request("GET", str(url)))

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test:8001", timeout=2.0)
        res = client.get_customer(1)

        assert res["success"] is False
        assert "timed out" in res["message"].lower()

    def test_connection_error_handling(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            raise httpx.ConnectError("Connection refused", request=httpx.Request("GET", str(url)))

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = ProductClient(base_url="http://test:8002")
        res = client.get_product(1)

        assert res["success"] is False
        assert "connection error" in res["message"].lower()

    def test_404_not_found_handling(self, monkeypatch: pytest.MonkeyPatch) -> None:
        def fake_request(client_self, method, url, **kwargs):
            return httpx.Response(404, json={"detail": "Customer #999 not found."})

        monkeypatch.setattr(httpx.Client, "request", fake_request)
        client = CustomerClient(base_url="http://test:8001")
        res = client.get_customer(999)

        assert res["success"] is False
        assert res["status_code"] == 404
        assert "Customer #999 not found" in res["message"]
