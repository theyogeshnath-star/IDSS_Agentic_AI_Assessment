"""Unit tests for business validation and tools in tools/."""

from decimal import Decimal
import pytest
from tools import customer_tools, product_tools, order_tools
from integrations.customer_client import customer_client
from integrations.product_client import product_client


class TestCustomerToolsValidation:
    """Validation tests for customer tools."""

    def test_invalid_customer_id(self) -> None:
        res = customer_tools.get_customer(-1)
        assert res["success"] is False
        assert "positive integer" in res["message"]

        res_zero = customer_tools.get_customer(0)
        assert res_zero["success"] is False

    def test_create_customer_missing_name_or_email(self) -> None:
        res1 = customer_tools.create_customer({"name": "", "email": "test@example.com"})
        assert res1["success"] is False
        assert "name cannot be empty" in res1["message"]

        res2 = customer_tools.create_customer({"name": "Alice", "email": "invalid-email"})
        assert res2["success"] is False
        assert "valid customer email" in res2["message"]

    def test_create_customer_active_status_and_coercion(self, monkeypatch: pytest.MonkeyPatch) -> None:
        created = []
        monkeypatch.setattr(
            customer_client,
            "create_customer",
            lambda name, email, phone, address, is_active: created.append(
                {"name": name, "email": email, "phone": phone, "address": address, "is_active": is_active}
            ) or {"success": True, "customer": {"id": 99, "name": name, "email": email, "is_active": is_active}},
        )

        # 1. Without specifying active status -> defaults to True
        res_default = customer_tools.create_customer({
            "name": "Test User",
            "email": "testuser_default@example.com",
            "phone": 9876543210,
            "address": "Chennai",
        })
        assert res_default["success"] is True
        assert created[-1]["is_active"] is True
        assert created[-1]["phone"] == "9876543210"

        # 2. Explicit is_active=True
        res_true = customer_tools.create_customer({
            "name": "Active User",
            "email": "active@example.com",
            "is_active": True,
        })
        assert res_true["success"] is True
        assert created[-1]["is_active"] is True

        # 3. Explicit is_active=False
        res_false = customer_tools.create_customer({
            "name": "Inactive User",
            "email": "inactive@example.com",
            "is_active": False,
        })
        assert res_false["success"] is True
        assert created[-1]["is_active"] is False

        # 4. String is_active="true" and "false"
        res_str_true = customer_tools.create_customer({
            "name": "Str Active",
            "email": "str_active@example.com",
            "is_active": "true",
        })
        assert res_str_true["success"] is True
        assert created[-1]["is_active"] is True

        res_str_false = customer_tools.create_customer({
            "name": "Str Inactive",
            "email": "str_inactive@example.com",
            "is_active": "false",
        })
        assert res_str_false["success"] is True
        assert created[-1]["is_active"] is False

        # 5. Reject invalid active status
        res_invalid = customer_tools.create_customer({
            "name": "Invalid User",
            "email": "invalid@example.com",
            "is_active": "maybe",
        })
        assert res_invalid["success"] is False
        assert "Customer active status must be true or false" in res_invalid["message"]

        res_invalid_num = customer_tools.create_customer({
            "name": "Invalid User 2",
            "email": "invalid2@example.com",
            "is_active": 99,
        })
        assert res_invalid_num["success"] is False
        assert "Customer active status must be true or false" in res_invalid_num["message"]

    def test_pagination_bounds(self) -> None:
        res = customer_tools.list_customers(skip=-1, limit=50)
        assert res["success"] is False
        assert "Skip must be a non-negative integer" in res["message"]

        res2 = customer_tools.list_customers(skip=0, limit=200)
        assert res2["success"] is False
        assert "Limit must be an integer between 1 and 100" in res2["message"]


class TestProductToolsValidation:
    """Validation tests for product tools."""

    def test_invalid_product_id(self) -> None:
        res = product_tools.get_product(-5)
        assert res["success"] is False
        assert "positive integer" in res["message"]

    def test_create_product_validation(self) -> None:
        # Invalid price
        res_price = product_tools.create_product({"name": "Item", "sku": "SKU-1", "price": -10.0})
        assert res_price["success"] is False
        assert "Price must be a finite, non-negative number" in res_price["message"]

        # Negative stock
        res_stock = product_tools.create_product({"name": "Item", "sku": "SKU-1", "price": 10.0, "stock_quantity": -5})
        assert res_stock["success"] is False
        assert "Stock quantity must be a non-negative integer" in res_stock["message"]

    def test_search_products_validation(self, monkeypatch: pytest.MonkeyPatch) -> None:
        res_empty = product_tools.search_products(product_name="   ")
        assert res_empty["success"] is False
        assert "Product name cannot be empty" in res_empty["message"]

        res_price = product_tools.search_products(max_price=-5.0)
        assert res_price["success"] is False
        assert "Maximum price must be a non-negative" in res_price["message"]


class TestOrderToolsBusinessValidation:
    """Rigorous business validation tests for order placement."""

    def test_customer_must_exist(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(customer_client, "get_customer", lambda cid: {"success": False, "message": "Not found", "customer": None})

        valid, err, payload, total = order_tools.validate_order_request(
            customer_id=999,
            items=[{"product_id": 1, "quantity": 1}],
        )
        assert valid is False
        assert "Customer #999" in err

    def test_product_must_exist(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(customer_client, "get_customer", lambda cid: {"success": True, "customer": {"id": cid}})
        monkeypatch.setattr(product_client, "get_product", lambda pid: {"success": False, "message": "Not found", "product": None})

        valid, err, payload, total = order_tools.validate_order_request(
            customer_id=1,
            items=[{"product_id": 999, "quantity": 1}],
        )
        assert valid is False
        assert "Product #999" in err

    def test_insufficient_stock_rejected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(customer_client, "get_customer", lambda cid: {"success": True, "customer": {"id": cid}})
        monkeypatch.setattr(product_client, "get_product", lambda pid: {
            "success": True,
            "product": {"id": pid, "name": "USB Cable", "price": 10.0, "stock_quantity": 2, "is_available": True},
        })

        valid, err, payload, total = order_tools.validate_order_request(
            customer_id=1,
            items=[{"product_id": 1, "quantity": 5}],
        )
        assert valid is False
        assert "insufficient stock" in err.lower()
        assert "available 2" in err.lower()

    def test_unavailable_product_rejected(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(customer_client, "get_customer", lambda cid: {"success": True, "customer": {"id": cid}})
        monkeypatch.setattr(product_client, "get_product", lambda pid: {
            "success": True,
            "product": {"id": pid, "name": "Discontinued Mouse", "price": 20.0, "stock_quantity": 10, "is_available": False},
        })

        valid, err, payload, total = order_tools.validate_order_request(
            customer_id=1,
            items=[{"product_id": 1, "quantity": 1}],
        )
        assert valid is False
        assert "not available for purchase" in err

    def test_deterministic_price_calculation(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(customer_client, "get_customer", lambda cid: {"success": True, "customer": {"id": cid}})
        monkeypatch.setattr(product_client, "get_product", lambda pid: {
            "success": True,
            "product": {"id": pid, "name": "Mechanical Keyboard", "price": 49.99, "stock_quantity": 10, "is_available": True},
        })

        valid, err, payload, total = order_tools.validate_order_request(
            customer_id=1,
            items=[{"product_id": 1, "quantity": 3}],
        )
        assert valid is True
        assert total == Decimal("149.97")
        assert payload["items"][0]["unit_price"] == 49.99
        assert payload["items"][0]["quantity"] == 3
