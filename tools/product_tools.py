"""Product tools for AI Agent orchestration."""

import math
from typing import Any, Optional
from integrations.product_client import product_client

_PRODUCT_FIELDS = {
    "name",
    "description",
    "sku",
    "price",
    "stock_quantity",
    "category",
    "is_available",
}


def _to_int(val: Any) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str) and val.strip().isdigit():
        return int(val.strip())
    return None


def validate_product_payload(
    payload: dict[str, Any],
    *,
    full: bool,
) -> str | None:
    if not isinstance(payload, dict) or not payload:
        return "Provide product fields to update."
    unknown = set(payload) - _PRODUCT_FIELDS
    if unknown:
        return f"Unsupported product field(s): {', '.join(sorted(unknown))}."
    if full and not {"name", "sku", "price"}.issubset(payload):
        return "Product name, SKU, and price are required."
    for field in ("name", "sku"):
        if field in payload and (
            not isinstance(payload[field], str) or not payload[field].strip()
        ):
            return f"Product {field} cannot be empty."
    for field in ("description", "category"):
        if field in payload and payload[field] is not None and not isinstance(payload[field], str):
            return f"Product {field} must be text or null."
    if "price" in payload:
        price = payload["price"]
        if isinstance(price, str):
            try:
                price = float(price.strip())
                payload["price"] = price
            except ValueError:
                return "Price must be a finite, non-negative number."
        if (
            isinstance(price, bool)
            or not isinstance(price, (int, float))
            or not math.isfinite(float(price))
            or price < 0
        ):
            return "Price must be a finite, non-negative number."
    if "stock_quantity" in payload:
        sq = payload["stock_quantity"]
        if isinstance(sq, str) and sq.strip().isdigit():
            sq = int(sq.strip())
            payload["stock_quantity"] = sq
        if type(sq) is not int or sq < 0:
            return "Stock quantity must be a non-negative integer."
    if "is_available" in payload and payload["is_available"] is not None:
        val = payload["is_available"]
        if isinstance(val, bool):
            pass
        elif isinstance(val, str):
            v_low = val.strip().lower()
            if v_low in ("true", "1", "yes"):
                payload["is_available"] = True
            elif v_low in ("false", "0", "no"):
                payload["is_available"] = False
            else:
                return "Availability must be true or false."
        elif isinstance(val, int) and val in (0, 1):
            payload["is_available"] = bool(val)
        else:
            return "Availability must be true or false."
    return None


def get_product(product_id: int) -> dict[str, Any]:
    """Retrieve product by positive integer ID."""
    pid = _to_int(product_id)
    if pid is None or pid <= 0:
        return {"success": False, "message": "Product ID must be a positive integer."}
    return product_client.get_product(pid)


def list_products(skip: int = 0, limit: int = 100) -> dict[str, Any]:
    """List products with pagination."""
    s = _to_int(skip)
    if s is None or s < 0:
        return {"success": False, "message": "Skip must be a non-negative integer."}
    lim = _to_int(limit)
    if lim is None or not (1 <= lim <= 100):
        return {"success": False, "message": "Limit must be an integer between 1 and 100."}
    return product_client.list_products(skip=s, limit=lim)


def search_products(
    product_name: Optional[str] = None,
    max_price: Optional[float] = None,
    category: Optional[str] = None,
) -> dict[str, Any]:
    """Search products by keyword name, maximum price, or category."""
    if product_name is not None:
        if not isinstance(product_name, str) or not product_name.strip():
            return {"success": False, "message": "Product name cannot be empty."}
        product_name = product_name.strip()

    if max_price is not None:
        if (
            isinstance(max_price, bool)
            or not isinstance(max_price, (int, float))
            or not math.isfinite(float(max_price))
            or max_price < 0
        ):
            return {"success": False, "message": "Maximum price must be a non-negative finite number."}
    if category is not None and (not isinstance(category, str) or not category.strip()):
        return {"success": False, "message": "Category cannot be empty."}

    return product_client.search_products(query=product_name, max_price=max_price, category=category)


def create_product(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a product record."""
    error = validate_product_payload(payload, full=True)
    if error:
        return {"success": False, "message": error}

    return product_client.create_product(
        name=payload["name"].strip(),
        sku=payload["sku"].strip(),
        price=float(payload["price"]),
        stock_quantity=payload.get("stock_quantity", 0),
        category=payload.get("category"),
        description=payload.get("description"),
        is_available=payload.get("is_available", True),
    )


def update_product(product_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Fully replace product record."""
    pid = _to_int(product_id)
    if pid is None or pid <= 0:
        return {"success": False, "message": "Product ID must be a positive integer."}
    error = validate_product_payload(payload, full=True)
    if error:
        return {"success": False, "message": error}
    return product_client.update_product(pid, payload)


def patch_product(product_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Partially update product record."""
    pid = _to_int(product_id)
    if pid is None or pid <= 0:
        return {"success": False, "message": "Product ID must be a positive integer."}
    error = validate_product_payload(payload, full=False)
    if error:
        return {"success": False, "message": error}
    return product_client.patch_product(pid, payload)


def delete_product(product_id: int) -> dict[str, Any]:
    """Delete a product record."""
    pid = _to_int(product_id)
    if pid is None or pid <= 0:
        return {"success": False, "message": "Product ID must be a positive integer."}
    return product_client.delete_product(pid)
