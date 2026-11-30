"""Tool registry and schemas for Ollama LLM tool calling."""

from typing import Any, Callable
import tools


def _tool(name: str, description: str, properties: dict[str, Any], required: list[str] | None = None) -> dict[str, Any]:
    params: dict[str, Any] = {
        "type": "object",
        "properties": properties,
        "additionalProperties": False,
    }
    if required:
        params["required"] = required
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": params,
        },
    }


# Common schema fragments
ID_SCHEMA = {"type": "integer", "description": "Positive integer ID", "minimum": 1}
PAGINATION_SCHEMA = {
    "skip": {"type": "integer", "description": "Offset index for pagination", "minimum": 0, "default": 0},
    "limit": {"type": "integer", "description": "Max records to return (1-100)", "minimum": 1, "maximum": 100, "default": 100},
}

# Declarative tool schemas
TOOL_SCHEMAS: list[dict[str, Any]] = [
    # Customer Tools
    _tool("get_customer", "Get a single customer by their ID.", {"customer_id": ID_SCHEMA}, ["customer_id"]),
    _tool("list_customers", "List all customers with optional pagination.", PAGINATION_SCHEMA),
    _tool(
        "create_customer",
        "Create a new customer profile.",
        {
            "name": {"type": "string", "description": "Full name of the customer"},
            "email": {"type": "string", "description": "Email address"},
            "phone": {"type": "string", "description": "Phone number (optional)"},
            "address": {"type": "string", "description": "Physical address (optional)"},
            "is_active": {"type": "boolean", "description": "Active status", "default": True},
        },
        ["name", "email"],
    ),
    _tool(
        "update_customer",
        "Fully update an existing customer profile.",
        {
            "customer_id": ID_SCHEMA,
            "name": {"type": "string"},
            "email": {"type": "string"},
            "phone": {"type": "string"},
            "address": {"type": "string"},
            "is_active": {"type": "boolean"},
        },
        ["customer_id", "name", "email"],
    ),
    _tool(
        "patch_customer",
        "Partially update specific fields of a customer profile.",
        {
            "customer_id": ID_SCHEMA,
            "name": {"type": "string"},
            "email": {"type": "string"},
            "phone": {"type": "string"},
            "address": {"type": "string"},
            "is_active": {"type": "boolean"},
        },
        ["customer_id"],
    ),
    _tool("delete_customer", "Delete a customer by ID.", {"customer_id": ID_SCHEMA}, ["customer_id"]),

    # Product Tools
    _tool("get_product", "Get a single product by its ID.", {"product_id": ID_SCHEMA}, ["product_id"]),
    _tool("list_products", "List all products in the catalog with pagination.", PAGINATION_SCHEMA),
    _tool(
        "search_products",
        "Search products by name keyword, maximum price threshold, or category.",
        {
            "product_name": {"type": "string", "description": "Search keyword for product name or description"},
            "max_price": {"type": "number", "description": "Maximum price filter", "minimum": 0},
            "category": {"type": "string", "description": "Category name filter"},
        },
    ),
    _tool(
        "create_product",
        "Create a new product in the catalog.",
        {
            "name": {"type": "string", "description": "Product title"},
            "sku": {"type": "string", "description": "Unique SKU identifier"},
            "price": {"type": "number", "description": "Unit price", "minimum": 0},
            "stock_quantity": {"type": "integer", "description": "Initial stock quantity", "minimum": 0, "default": 0},
            "category": {"type": "string", "description": "Product category"},
            "description": {"type": "string", "description": "Detailed description"},
            "is_available": {"type": "boolean", "description": "Availability flag", "default": True},
        },
        ["name", "sku", "price"],
    ),
    _tool(
        "update_product",
        "Fully update a product in the catalog.",
        {
            "product_id": ID_SCHEMA,
            "name": {"type": "string"},
            "sku": {"type": "string"},
            "price": {"type": "number", "minimum": 0},
            "stock_quantity": {"type": "integer", "minimum": 0},
            "category": {"type": "string"},
            "description": {"type": "string"},
            "is_available": {"type": "boolean"},
        },
        ["product_id", "name", "sku", "price"],
    ),
    _tool(
        "patch_product",
        "Partially update product details or stock quantity.",
        {
            "product_id": ID_SCHEMA,
            "name": {"type": "string"},
            "sku": {"type": "string"},
            "price": {"type": "number", "minimum": 0},
            "stock_quantity": {"type": "integer", "minimum": 0},
            "category": {"type": "string"},
            "description": {"type": "string"},
            "is_available": {"type": "boolean"},
        },
        ["product_id"],
    ),
    _tool("delete_product", "Delete a product by ID.", {"product_id": ID_SCHEMA}, ["product_id"]),

    # Order Tools
    _tool("get_order", "Retrieve an order and its items by ID.", {"order_id": ID_SCHEMA}, ["order_id"]),
    _tool("list_orders", "List all orders placed across the business.", PAGINATION_SCHEMA),
    _tool(
        "get_customer_orders",
        "Retrieve all orders placed by a specific customer.",
        {"customer_id": ID_SCHEMA, **PAGINATION_SCHEMA},
        ["customer_id"],
    ),
    _tool(
        "create_order",
        "Place a new order for a customer. Validates customer and stock automatically.",
        {
            "customer_id": ID_SCHEMA,
            "items": {
                "type": "array",
                "description": "List of items to order",
                "minItems": 1,
                "items": {
                    "type": "object",
                    "properties": {
                        "product_id": ID_SCHEMA,
                        "quantity": {"type": "integer", "minimum": 1, "description": "Quantity to order"},
                    },
                    "required": ["product_id", "quantity"],
                },
            },
            "shipping_address": {"type": "string", "description": "Shipping address"},
            "notes": {"type": "string", "description": "Optional order notes"},
        },
        ["customer_id", "items"],
    ),
    _tool(
        "update_order",
        "Update order status or shipping details.",
        {
            "order_id": ID_SCHEMA,
            "status": {
                "type": "string",
                "enum": ["pending", "confirmed", "shipped", "delivered", "cancelled"],
            },
            "shipping_address": {"type": "string"},
            "notes": {"type": "string"},
        },
        ["order_id"],
    ),
    _tool(
        "patch_order",
        "Partially update order status or details.",
        {
            "order_id": ID_SCHEMA,
            "status": {
                "type": "string",
                "enum": ["pending", "confirmed", "shipped", "delivered", "cancelled"],
            },
            "shipping_address": {"type": "string"},
            "notes": {"type": "string"},
        },
        ["order_id"],
    ),
    _tool("delete_order", "Delete an order by ID.", {"order_id": ID_SCHEMA}, ["order_id"]),
]

# Dispatcher mapping names to functions
TOOL_DISPATCHER: dict[str, Callable[..., dict[str, Any]]] = {
    "get_customer": lambda **kw: tools.get_customer(**kw),
    "list_customers": lambda **kw: tools.list_customers(**kw),
    "create_customer": lambda **kw: tools.create_customer(**kw),
    "update_customer": lambda **kw: tools.update_customer(**kw),
    "patch_customer": lambda **kw: tools.patch_customer(**kw),
    "delete_customer": lambda **kw: tools.delete_customer(**kw),
    "get_product": lambda **kw: tools.get_product(**kw),
    "list_products": lambda **kw: tools.list_products(**kw),
    "search_products": lambda **kw: tools.search_products(**kw),
    "create_product": lambda **kw: tools.create_product(**kw),
    "update_product": lambda **kw: tools.update_product(**kw),
    "patch_product": lambda **kw: tools.patch_product(**kw),
    "delete_product": lambda **kw: tools.delete_product(**kw),
    "get_order": lambda **kw: tools.get_order(**kw),
    "list_orders": lambda **kw: tools.list_orders(**kw),
    "get_customer_orders": lambda **kw: tools.get_customer_orders(**kw),
    "create_order": lambda **kw: tools.create_order(**kw),
    "update_order": lambda **kw: tools.update_order(**kw),
    "patch_order": lambda **kw: tools.patch_order(**kw),
    "delete_order": lambda **kw: tools.delete_order(**kw),
}

# Operations that change state and require user confirmation
MUTATING_TOOLS: set[str] = {
    "create_customer",
    "update_customer",
    "patch_customer",
    "delete_customer",
    "create_product",
    "update_product",
    "patch_product",
    "delete_product",
    "create_order",
    "update_order",
    "patch_order",
    "delete_order",
}
