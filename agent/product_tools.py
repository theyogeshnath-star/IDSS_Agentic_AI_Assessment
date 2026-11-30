"""Compatibility exports for the shared product API tools."""

from tools.product_tools import (
    create_product,
    delete_product,
    get_product,
    list_products,
    patch_product,
    search_products,
    update_product,
)

__all__ = [
    "create_product",
    "delete_product",
    "get_product",
    "list_products",
    "patch_product",
    "search_products",
    "update_product",
]
