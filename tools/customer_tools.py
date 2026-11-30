"""Customer tools for AI Agent orchestration."""

from typing import Any
from integrations.customer_client import customer_client

_CUSTOMER_FIELDS = {"name", "email", "phone", "address", "is_active"}


def validate_customer_payload(
    payload: dict[str, Any],
    *,
    full: bool,
) -> str | None:
    if not isinstance(payload, dict) or not payload:
        return "Provide customer fields to update."
    unknown = set(payload) - _CUSTOMER_FIELDS
    if unknown:
        return f"Unsupported customer field(s): {', '.join(sorted(unknown))}."
    if full and not {"name", "email"}.issubset(payload):
        return "Customer name and email are required."
    for field in ("name", "email"):
        if field in payload and (
            not isinstance(payload[field], str) or not payload[field].strip()
        ):
            return f"Customer {field} cannot be empty."
    if "email" in payload and "@" not in payload["email"]:
        return "A valid customer email is required."
    for field in ("phone", "address"):
        if field in payload and payload[field] is not None:
            if isinstance(payload[field], (int, float)) and not isinstance(payload[field], bool):
                payload[field] = str(payload[field])
            elif not isinstance(payload[field], str):
                return f"Customer {field} must be text or null."
    if "is_active" in payload and payload["is_active"] is not None:
        val = payload["is_active"]
        if isinstance(val, bool):
            pass
        elif isinstance(val, str):
            v_low = val.strip().lower()
            if v_low in ("true", "1", "yes"):
                payload["is_active"] = True
            elif v_low in ("false", "0", "no"):
                payload["is_active"] = False
            else:
                return "Customer active status must be true or false."
        elif isinstance(val, int) and val in (0, 1):
            payload["is_active"] = bool(val)
        else:
            return "Customer active status must be true or false."
    return None


def _to_int(val: Any) -> int | None:
    if isinstance(val, bool):
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, str) and val.strip().isdigit():
        return int(val.strip())
    return None


def get_customer(customer_id: int) -> dict[str, Any]:
    """Retrieve customer by positive integer ID."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    return customer_client.get_customer(cid)


def list_customers(skip: int = 0, limit: int = 100) -> dict[str, Any]:
    """List customers with pagination constraints."""
    s = _to_int(skip)
    if s is None or s < 0:
        return {"success": False, "message": "Skip must be a non-negative integer."}
    lim = _to_int(limit)
    if lim is None or not (1 <= lim <= 100):
        return {"success": False, "message": "Limit must be an integer between 1 and 100."}
    return customer_client.list_customers(skip=s, limit=lim)


def create_customer(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a customer with name and email."""
    error = validate_customer_payload(payload, full=True)
    if error:
        return {"success": False, "message": error}

    return customer_client.create_customer(
        name=payload["name"].strip(),
        email=payload["email"].strip(),
        phone=payload.get("phone"),
        address=payload.get("address"),
        is_active=payload.get("is_active", True),
    )


def update_customer(customer_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Fully replace customer record."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    error = validate_customer_payload(payload, full=True)
    if error:
        return {"success": False, "message": error}
    return customer_client.update_customer(cid, payload)


def patch_customer(customer_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Partially update customer record."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    error = validate_customer_payload(payload, full=False)
    if error:
        return {"success": False, "message": error}
    return customer_client.patch_customer(cid, payload)


def delete_customer(customer_id: int) -> dict[str, Any]:
    """Delete a customer record."""
    cid = _to_int(customer_id)
    if cid is None or cid <= 0:
        return {"success": False, "message": "Customer ID must be a positive integer."}
    return customer_client.delete_customer(cid)
