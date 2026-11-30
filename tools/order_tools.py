"""Order tools with customer, product, inventory, and total validation."""

from decimal import Decimal, InvalidOperation
from typing import Any

from integrations.customer_client import customer_client
from integrations.order_client import order_client
from integrations.product_client import product_client

_ORDER_STATUSES = {"pending", "confirmed", "shipped", "delivered", "cancelled"}
_TOTAL_TOLERANCE = Decimal("0.000001")


def _to_decimal(value: Any, label: str) -> Decimal:
    """Convert an API or user value to a finite, non-negative decimal."""
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a valid number.")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{label} must be a valid number.") from None
    if not number.is_finite() or number < 0:
        raise ValueError(f"{label} must be finite and non-negative.")
    return number


def _to_int(val: Any) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str) and val.strip().isdigit():
        return int(val.strip())
    return None


def get_order(order_id: int) -> dict[str, Any]:
    """Retrieve an order and its line items."""
    oid = _to_int(order_id)
    if oid is None or oid <= 0:
        return {"success": False, "message": "Order ID must be a positive integer."}
    return order_client.get_order(oid)


def list_orders(skip: int = 0, limit: int = 100) -> dict[str, Any]:
    """List orders with bounded pagination."""
    s = _to_int(skip)
    if s is None or s < 0:
        return {"success": False, "message": "Skip must be a non-negative integer."}
    lim = _to_int(limit)
    if lim is None or not (1 <= lim <= 100):
        return {"success": False, "message": "Limit must be an integer between 1 and 100."}
    return order_client.list_orders(skip=s, limit=lim)


def get_customer_orders(
    customer_id: int,
    skip: int = 0,
    limit: int = 100,
) -> dict[str, Any]:
    """List a customer's orders with bounded pagination."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    s = _to_int(skip)
    if s is None or s < 0:
        return {"success": False, "message": "Skip must be a non-negative integer."}
    lim = _to_int(limit)
    if lim is None or not (1 <= lim <= 100):
        return {"success": False, "message": "Limit must be an integer between 1 and 100."}
    return order_client.get_orders_by_customer(cid, skip=s, limit=lim)


def validate_order_request(
    customer_id: int,
    items: list[dict[str, Any]],
    shipping_address: str | None = None,
    notes: str | None = None,
) -> tuple[bool, str, dict[str, Any] | None, Decimal | None]:
    """Verify customer/products and build line items from authoritative API data."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return False, "Customer ID must be a positive integer.", None, None
    if not isinstance(items, list) or not items:
        return False, "An order must contain at least one item.", None, None
    for label, value in (("Shipping address", shipping_address), ("Notes", notes)):
        if value is not None and not isinstance(value, str):
            return False, f"{label} must be text or null.", None, None

    requested: dict[int, int] = {}
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            return False, f"Item #{index} must include a product ID and quantity.", None, None
        product_id = item.get("product_id")
        quantity = item.get("quantity")
        if type(product_id) is not int or product_id <= 0:
            return False, f"Item #{index} product ID must be a positive integer.", None, None
        if type(quantity) is not int or quantity <= 0:
            return False, f"Item #{index} quantity must be a positive integer.", None, None
        requested[product_id] = requested.get(product_id, 0) + quantity

    customer_result = customer_client.get_customer(customer_id)
    if not customer_result.get("success"):
        detail = customer_result.get("message", "Not found")
        return False, f"Customer #{customer_id} could not be validated: {detail}", None, None
    if not customer_result.get("customer"):
        return False, f"Customer #{customer_id} does not exist.", None, None

    validated_items: list[dict[str, Any]] = []
    expected_total = Decimal("0")
    for product_id, quantity in requested.items():
        product_result = product_client.get_product(product_id)
        if not product_result.get("success"):
            detail = product_result.get("message", "Not found")
            return False, f"Product #{product_id} could not be validated: {detail}", None, None
        product = product_result.get("product")
        if not isinstance(product, dict):
            return False, f"Product #{product_id} does not exist in the catalog.", None, None
        if product.get("is_available") is not True:
            return False, f"Product #{product_id} is not available for purchase.", None, None

        stock = product.get("stock_quantity")
        if type(stock) is not int or stock < quantity:
            return (
                False,
                f"Insufficient stock for product #{product_id}: requested {quantity}, "
                f"but available {stock!r} in inventory.",
                None,
                None,
            )
        name = product.get("name")
        if not isinstance(name, str) or not name.strip():
            return False, f"Product #{product_id} has no valid name.", None, None
        try:
            unit_price = _to_decimal(product.get("price"), f"Price for product #{product_id}")
        except ValueError as error:
            return False, str(error), None, None

        expected_total += unit_price * quantity
        validated_items.append(
            {
                "product_id": product_id,
                "product_name": name,
                "quantity": quantity,
                "unit_price": float(unit_price),
            }
        )

    validated_payload: dict[str, Any] = {
        "customer_id": customer_id,
        "items": validated_items,
        "shipping_address": shipping_address,
        "notes": notes,
    }
    return True, "", validated_payload, expected_total


def _submit_validated_order(payload: dict[str, Any]) -> dict[str, Any]:
    """Submit an order already validated by the agent's confirmation workflow."""
    customer_id = payload.get("customer_id")
    items = payload.get("items")
    if type(customer_id) is not int or customer_id <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    if not isinstance(items, list) or not items:
        return {"success": False, "message": "An order must contain at least one item."}
    for item in items:
        if (
            not isinstance(item, dict)
            or type(item.get("product_id")) is not int
            or item["product_id"] <= 0
            or type(item.get("quantity")) is not int
            or item["quantity"] <= 0
            or not isinstance(item.get("product_name"), str)
        ):
            return {"success": False, "message": "Validated order items are invalid."}
        try:
            _to_decimal(item.get("unit_price"), "Unit price")
        except ValueError as error:
            return {"success": False, "message": str(error)}
    return order_client.create_order(
        customer_id=customer_id,
        items=items,
        shipping_address=payload.get("shipping_address"),
        notes=payload.get("notes"),
    )


def _verify_order_result(
    result: dict[str, Any],
    payload: dict[str, Any],
    expected_total: Decimal,
) -> dict[str, Any]:
    """Check that Order Service returned the total and items submitted."""
    if not result.get("success"):
        return result
    order = result.get("order")
    items = order.get("items") if isinstance(order, dict) else None
    if (
        not isinstance(order, dict)
        or type(order.get("id")) is not int
        or not isinstance(items, list)
        or len(items) != len(payload["items"])
    ):
        return {
            "success": False,
            "message": (
                "The Order Service accepted the request but returned an "
                "unverifiable response. Check orders before retrying."
            ),
        }
    try:
        returned_total = _to_decimal(order.get("total_amount"), "Returned order total")
        actual_items = {
            item["product_id"]: item
            for item in items
            if isinstance(item, dict) and type(item.get("product_id")) is int
        }
        if len(actual_items) != len(items):
            raise ValueError("Duplicate or invalid returned items.")
        for expected in payload["items"]:
            actual = actual_items.get(expected["product_id"])
            unit_price = _to_decimal(expected["unit_price"], "Validated unit price")
            if (
                actual is None
                or actual.get("quantity") != expected["quantity"]
                or actual.get("product_name") != expected["product_name"]
                or abs(_to_decimal(actual.get("unit_price"), "Returned unit price") - unit_price)
                > _TOTAL_TOLERANCE
                or abs(
                    _to_decimal(actual.get("subtotal"), "Returned subtotal")
                    - unit_price * expected["quantity"]
                )
                > _TOTAL_TOLERANCE
            ):
                raise ValueError("Returned order item does not match.")
    except (KeyError, ValueError):
        return {
            "success": False,
            "message": (
                f"Order #{order['id']} was created, but its items could not be "
                "verified. Check the order before retrying."
            ),
        }
    if abs(returned_total - expected_total) > _TOTAL_TOLERANCE:
        return {
            "success": False,
            "message": (
                f"Order #{order['id']} was created, but total {returned_total} "
                f"did not match validated total {expected_total}. Check before retrying."
            ),
        }
    return result


def create_order(payload: dict[str, Any]) -> dict[str, Any]:
    """Validate an order against current service records, then submit it."""
    valid, message, validated, expected_total = validate_order_request(
        customer_id=payload.get("customer_id"),
        items=payload.get("items", []),
        shipping_address=payload.get("shipping_address"),
        notes=payload.get("notes"),
    )
    if not valid or validated is None or expected_total is None:
        return {"success": False, "message": message}
    return submit_validated_order(validated, expected_total)


def submit_validated_order(
    payload: dict[str, Any],
    expected_total: Decimal,
) -> dict[str, Any]:
    """Submit preflight-validated order data and verify the service response."""
    result = _submit_validated_order(payload)
    return _verify_order_result(result, payload, expected_total)


def validate_order_update(payload: dict[str, Any]) -> tuple[bool, str]:
    allowed = {"status", "shipping_address", "notes"}
    if not payload or set(payload) - allowed:
        return False, "Provide valid order status or shipping detail fields."
    status = payload.get("status")
    if status is not None and status not in _ORDER_STATUSES:
        return False, f"Status must be one of: {', '.join(sorted(_ORDER_STATUSES))}."
    for field in ("shipping_address", "notes"):
        value = payload.get(field)
        if field in payload and value is not None and not isinstance(value, str):
            return False, f"{field.replace('_', ' ').capitalize()} must be text or null."
    return True, ""


def update_order(order_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update an order's status or shipping details."""
    oid = _to_int(order_id)
    if oid is None or oid <= 0:
        return {"success": False, "message": "Order ID must be a positive integer."}
    valid, message = validate_order_update(payload)
    if not valid:
        return {"success": False, "message": message}
    return order_client.update_order(oid, payload)


def patch_order(order_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Partially update an order's status or shipping details."""
    oid = _to_int(order_id)
    if oid is None or oid <= 0:
        return {"success": False, "message": "Order ID must be a positive integer."}
    valid, message = validate_order_update(payload)
    if not valid:
        return {"success": False, "message": message}
    return order_client.patch_order(oid, payload)


def delete_order(order_id: int) -> dict[str, Any]:
    """Delete an order."""
    oid = _to_int(order_id)
    if oid is None or oid <= 0:
        return {"success": False, "message": "Order ID must be a positive integer."}
    return order_client.delete_order(oid)
