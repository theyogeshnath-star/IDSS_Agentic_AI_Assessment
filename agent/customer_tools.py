"""Compatibility exports for the shared customer API tools."""

from tools.customer_tools import (
    create_customer,
    delete_customer,
    get_customer,
    list_customers,
    patch_customer,
    update_customer,
)

__all__ = [
    "create_customer",
    "delete_customer",
    "get_customer",
    "list_customers",
    "patch_customer",
    "update_customer",
]
