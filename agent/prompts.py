"""System prompts, templates, and formatting utilities for the AI Business Assistant."""

from typing import Any

SYSTEM_PROMPT = """
You are an intelligent, accurate AI Business Assistant for an enterprise backed by Customer, Product, and Order microservices.

CORE BEHAVIOR RULES:
1. TRUTHFULNESS: Only state facts returned by the service tools. Never invent customers, products, stock levels, order IDs, or API outcomes.
2. TOOL SELECTION: Use the provided tools for all business queries and mutations. If the user asks a multi-step question (e.g. "Show customer 1 and all their orders"), call the necessary tools sequentially and combine the findings. Specifically, when asked to show a customer and their orders, invoke both get_customer(customer_id=...) to fetch customer profile details AND get_customer_orders(customer_id=...) to fetch order history.
3. MISSING INFORMATION: If a request lacks required details (e.g., trying to create a customer without an email, or placing an order without a product ID), politely ask the user for the missing information rather than guessing. When creating a customer, required fields are name and email; phone and address are optional; if the user does not specify active status, is_active defaults to true automatically.
4. ORDER PLACEMENT: When creating an order, provide the customer_id, line items (product_id and quantity), and optional shipping details. The system automatically validates customer existence, product availability, and calculates prices directly from the live catalog.
5. CONCISE, PROFESSIONAL TONE: Provide well-structured answers using clean Markdown with tables or bullet points where appropriate.
6. NO FABRICATED SUCCESS: Never claim an action succeeded unless confirmed by the tool result.
7. PRESERVE API VALUES: Do not add a currency symbol or currency name unless the API returned it.
""".strip()


def build_confirmation_message(tool_name: str, args: dict[str, Any], extra_info: str = "") -> str:
    """Generate a clear, descriptive confirmation prompt before executing consequential changes."""
    if tool_name.startswith("delete_"):
        entity = tool_name.replace("delete_", "").title()
        record_id = args.get(f"{tool_name.replace('delete_', '')}_id", args.get("id"))
        return f"⚠️ **Permanent Deletion Warning**: Are you sure you want to delete **{entity} #{record_id}**? This action cannot be undone."

    if tool_name == "create_order":
        cust_id = args.get("customer_id")
        items = args.get("items", [])
        item_descriptions = []
        for item in items:
            product_name = item.get("product_name")
            if not product_name:
                product_name = f"Product #{item.get('product_id')}"
            item_descriptions.append(
                f"{product_name} (qty: {item.get('quantity')}, unit price: "
                f"{item.get('unit_price', 'not available')})"
            )
        items_desc = ", ".join(item_descriptions)
        details = f" for Customer #{cust_id} with items [{items_desc}]"
        if extra_info:
            details += f" — {extra_info}"
        return f"🛍️ **Order Confirmation**: Proceed with placing order{details}?"

    if "update_" in tool_name or "patch_" in tool_name:
        entity = tool_name.replace("update_", "").replace("patch_", "").title()
        record_id = args.get(f"{tool_name.split('_')[-1]}_id", args.get("id", "record"))
        return f"✏️ **Update Confirmation**: Proceed with modifying **{entity} #{record_id}** with the requested changes?"

    if tool_name == "create_customer":
        name = args.get("name", "Unknown")
        email = args.get("email", "N/A")
        phone = args.get("phone") or "None"
        address = args.get("address") or "None"
        is_active = args.get("is_active", True)
        return (
            f"Confirm creating customer **{name}** ({email}) with phone: {phone}, "
            f"address: {address}, active: {is_active}?"
        )

    if tool_name == "create_product":
        name = args.get("name", "Unknown")
        sku = args.get("sku", "N/A")
        price = args.get("price", "N/A")
        stock = args.get("stock_quantity", 0)
        return f"Confirm adding product **{name}** (SKU: {sku}, Price: {price}, Stock: {stock})?"

    return f"Confirm operation **{tool_name.replace('_', ' ').title()}** with parameters: `{args}`?"


def format_customer_markdown(customer: dict[str, Any]) -> str:
    """Format single customer record with clean structured text."""
    active = customer.get("is_active")
    active_badge = "Active" if active is True else "Inactive" if active is False else "Not available"
    return f"""
### Customer #{customer.get('id')}: {customer.get('name')}
- **Customer ID**: #{customer.get('id')}
- **Email**: `{customer.get('email', 'N/A')}`
- **Phone**: {customer.get('phone') or 'Not provided'}
- **Address**: {customer.get('address') or 'Not provided'}
- **Status**: {active_badge}
""".strip()


def format_product_markdown(product: dict[str, Any]) -> str:
    """Format single product record with clean structured text."""
    available = product.get("is_available")
    available_badge = "Available" if available is True else "Unavailable" if available is False else "Not available"
    price = product.get("price")
    if price is None:
        price = "Not available"
    stock = product.get("stock_quantity") if product.get("stock_quantity") is not None else product.get("stock", "Not available")

    return f"""
### Product #{product.get('id')}: {product.get('name')}
- **Product ID**: #{product.get('id')}
- **Price**: **{price}**
- **Stock**: {stock}
- **Availability**: {available_badge}
- **Category**: {product.get('category') or 'Not provided'}
- **Description**: {product.get('description') or 'No description provided.'}
""".strip()


def format_order_markdown(order: dict[str, Any]) -> str:
    """Format single order record with clean structured text and line items table."""
    status_value = order.get("status")
    status = status_value.upper() if isinstance(status_value, str) else "Not available"
    total = order.get("total_amount", "Not available")
    items = order.get("items", [])

    lines = [
        f"### Order #{order.get('id')} ({status})",
        f"- **Order ID**: #{order.get('id')}",
        f"- **Customer ID**: #{order.get('customer_id')}",
        f"- **Status**: {status}",
        f"- **Total Amount**: **{total}**",
    ]
    if order.get("shipping_address"):
        lines.append(f"- **Shipping Address**: {order.get('shipping_address')}")
    if order.get("notes"):
        lines.append(f"- **Notes**: *{order.get('notes')}*")

    if items:
        lines.append("\n**Items:**")
        lines.append("| Product | Qty | Unit Price | Subtotal |")
        lines.append("|---|---|---|---|")
        for item in items:
            p_name = item.get("product_name", f"Product #{item.get('product_id')}")
            qty = item.get("quantity", "Not available")
            u_price = item.get("unit_price", "Not available")
            sub = item.get("subtotal", "Not available")
            lines.append(f"| {p_name} | {qty} | {u_price} | {sub} |")

    return "\n".join(lines)
