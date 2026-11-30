# API & Tool Integration Documentation

This document specifies the microservice endpoints, schemas, and AI agent tool definitions integrated within the AI Business Assistant.

---

## 1. Microservice Endpoints Overview

| Service | Base URL | Responsibilities | Default Port |
| :--- | :--- | :--- | :--- |
| **Customer Service** | `http://localhost:8001` | Customer identity, profile, contact info | `8001` |
| **Product Service** | `http://localhost:8002` | Product catalog, pricing, inventory stock | `8002` |
| **Order Service** | `http://localhost:8003` | Order headers, multi-item line entries, statuses | `8003` |

---

## 2. Standard Client Response Envelope

All integration clients (`integrations/base_client.py`) return a uniform envelope structure:

```json
{
  "success": true,
  "data": { ... },
  "error": null
}
```

On failure (network timeout, HTTP 404, 422, or 500):
```json
{
  "success": false,
  "data": null,
  "error": "Customer with ID 999 not found"
}
```

---

## 3. Customer Service Endpoints (`:8001`)

### `GET /api/v1/customers/`
- **Description**: List customers with pagination.
- **Query Parameters**:
  - `skip` (int, default `0`)
  - `limit` (int, default `100`)
- **Sample 200 Response**:
  ```json
  [
    {
      "id": 1,
      "name": "Alice Smith",
      "email": "alice@example.com",
      "phone": "+1-555-0100",
      "address": "123 Main St, Springfield",
      "created_at": "2026-01-15T08:30:00Z"
    }
  ]
  ```

### `GET /api/v1/customers/{customer_id}`
- **Description**: Retrieve customer details by unique ID.
- **Sample 200 Response**:
  ```json
  {
    "id": 1,
    "name": "Alice Smith",
    "email": "alice@example.com",
    "phone": "+1-555-0100",
    "address": "123 Main St, Springfield"
  }
  ```

### `POST /api/v1/customers/`
- **Description**: Register a new customer.
- **Request Body**:
  ```json
  {
    "name": "John Doe",
    "email": "john.doe@example.com",
    "phone": "+1-555-0199",
    "address": "742 Evergreen Terrace"
  }
  ```
- **Response**: `201 Created` with created customer object.

### `PUT /api/v1/customers/{customer_id}` & `PATCH /api/v1/customers/{customer_id}`
- **Description**: Full or partial update of customer details.
- **Response**: `200 OK` with updated customer object.

### `DELETE /api/v1/customers/{customer_id}`
- **Description**: Delete customer record.
- **Response**: `200 OK` or `204 No Content`.

---

## 4. Product Service Endpoints (`:8002`)

### `GET /api/v1/products/`
- **Description**: List products with pagination.
- **Query Parameters**:
  - `skip` (int, default `0`)
  - `limit` (int, default `100`)
- **Sample 200 Response**:
  ```json
  [
    {
      "id": 1,
      "name": "Wireless Mouse",
      "description": "Ergonomic 2.4GHz wireless mouse",
      "price": 29.99,
      "stock": 150,
      "category": "Electronics"
    }
  ]
  ```

### `GET /api/v1/products/{product_id}`
- **Description**: Retrieve a specific product by ID.

### `POST /api/v1/products/`
- **Description**: Add a new product to the catalog.
- **Request Body**:
  ```json
  {
    "name": "Mechanical Keyboard",
    "description": "RGB Backlit Cherry MX Blue",
    "price": 89.99,
    "stock": 45,
    "category": "Electronics"
  }
  ```

### `PUT /api/v1/products/{product_id}` & `PATCH /api/v1/products/{product_id}`
- **Description**: Update product price, stock level, or details.

### `DELETE /api/v1/products/{product_id}`
- **Description**: Remove product from catalog.

---

## 5. Order Service Endpoints (`:8003`)

### `GET /api/v1/orders/`
- **Description**: List orders.
- **Query Parameters**:
  - `skip` (int, default `0`), `limit` (int, default `100`)
  - `customer_id` (int, optional filter)

### `GET /api/v1/orders/{order_id}`
- **Description**: Retrieve complete order details including nested items.
- **Sample 200 Response**:
  ```json
  {
    "id": 101,
    "customer_id": 1,
    "total_amount": 59.98,
    "status": "pending",
    "created_at": "2026-03-01T12:00:00Z",
    "items": [
      {
        "id": 1,
        "product_id": 1,
        "quantity": 2,
        "unit_price": 29.99
      }
    ]
  }
  ```

### `POST /api/v1/orders/`
- **Description**: Create a new multi-line order.
- **Request Body**:
  ```json
  {
    "customer_id": 1,
    "items": [
      {
        "product_id": 1,
        "quantity": 2,
        "unit_price": 29.99
      }
    ],
    "total_amount": 59.98,
    "status": "pending"
  }
  ```

### `PATCH /api/v1/orders/{order_id}`
- **Description**: Update order status (e.g. `shipped`, `delivered`, `cancelled`).

### `DELETE /api/v1/orders/{order_id}`
- **Description**: Delete an order record.

---

## 6. AI Agent Tool Registry (19 Tools)

The agent tools are defined in `tools/` and registered with structured schemas in `agent/tool_registry.py`:

### Customer Tools
1. `list_customers(skip=0, limit=100)`: List registered customers.
2. `get_customer(customer_id)`: Retrieve customer profile by ID.
3. `create_customer(name, email, phone=None, address=None)`: Create new customer record.
4. `update_customer(customer_id, ...)`: Full update of customer.
5. `patch_customer(customer_id, ...)`: Partial update of customer fields.
6. `delete_customer(customer_id)`: Delete customer (requires confirmation).

### Product Tools
7. `list_products(skip=0, limit=100)`: List all catalog products.
8. `get_product(product_id)`: Retrieve specific product and stock level.
9. `search_products(query=None, category=None, max_price=None)`: Search catalog by name, category, or maximum price threshold.
10. `create_product(name, price, stock=0, description=None, category=None)`: Add new product to catalog.
11. `update_product(product_id, ...)`: Full product update.
12. `patch_product(product_id, price=None, stock=None, ...)`: Update stock or price.
13. `delete_product(product_id)`: Delete product from catalog (requires confirmation).

### Order Tools
14. `list_orders(skip=0, limit=100, customer_id=None)`: List orders, optionally filtered by customer ID.
15. `get_order(order_id)`: Retrieve detailed order with items.
16. `get_orders_for_customer(customer_id)`: Convenience tool to list all orders for a specific customer.
17. `validate_and_create_order(customer_id, items)`: High-level business validation tool. Checks customer existence, validates product stock, calculates total amount with Decimal precision, and creates order.
18. `update_order_status(order_id, status)`: Update order lifecycle state (`pending`, `shipped`, `delivered`, `cancelled`).
19. `delete_order(order_id)`: Delete order (requires confirmation).
