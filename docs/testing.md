# Testing Strategy & Test Execution Guide

This document details the test suites, execution commands, coverage matrix, and verification logs for the AI Business Assistant.

---

## 1. Test Architecture Matrix

The test suite is structured into multiple decoupled layers:

| Test Suite | Path | Tests Count | Scope | Sandbox Mode |
| :--- | :--- | :--- | :--- | :--- |
| **API Client Unit Tests** | `tests/unit/test_api_clients.py` | 14 tests | Mocked HTTP requests across Customer, Product, Order clients. Error codes, timeouts, envelopes. | Sandboxed |
| **Business Tool Unit Tests** | `tests/unit/test_business_tools.py` | 12 tests | Domain validation, stock limits, customer verification, Decimal calculations. | Sandboxed |
| **Orchestrator Unit Tests** | `tests/unit/test_orchestrator.py` | 5 tests | Tool calling loops, confirmation gating, error recovery, duplicate mutation guards. | Sandboxed |
| **LLM Agent Unit Tests** | `tests/unit/test_agent_llm.py` | 4 tests | `AIBusinessAgent` turn processing, Ollama prompt formats, message parsing. | Sandboxed |
| **Frontend Unit Tests** | `tests/unit/test_frontend.py` | 2 tests | Live health check polling, service status styling. | Sandboxed |
| **Integration Tests** | `tests/integration/test_multi_service_flows.py` | 3 tests | Multi-step cross-service workflows: "Customer + Orders", order creation with stock check. | Sandboxed |
| **Assessment Compatibility** | `tests/test_agent_tools.py` | 4 tests | Verifies original assessment compliance (`_RECENT_MUTATIONS`, tool execution, schema checks). | Sandboxed |
| **Live End-to-End Suite** | `tests/end_to_end/test_live_services.py` | 1 test (10 assertions) | Live HTTP REST calls across ports 8001, 8002, 8003 creating, querying, and updating actual records. | Requires live services |
| **Microservices Smoke Suite** | `test_services.py` | 27 checks | Verifies SQLite tables, FastAPI route health, schemas, and relational constraints. | Requires live services |

**Total Tests**: 45 Automated Pytest tests + 27 Live Smoke checks = **72 Automated Assertions**.

---

## 2. Test Execution Commands

### Running Unit & Integration Tests (Standard Sandbox Mode)
These tests execute completely in-memory using mocked HTTP transports and isolated stubs:
```bash
uv run pytest tests/unit tests/integration tests/test_agent_tools.py -v
```

### Running with Test Verbosity & Duration Metrics
```bash
uv run pytest -v --durations=10
```

### Running the Live Microservice Smoke Script
Ensure services on ports 8001, 8002, and 8003 are running:
```bash
uv run python test_services.py
```

### Running Live End-to-End Tests
```bash
uv run pytest tests/end_to_end/test_live_services.py -v
```

---

## 3. Verified Test Results

### Pytest Unit & Integration Suite Output:
```text
============================= test session starts =============================
platform win32 -- Python 3.12.0, pytest-9.2.0, pluggy-1.6.0
rootdir: c:\Users\Yogesh Nath\Desktop\ID_Soft-Assestment\IDSS-AgenticAi-Test (1) (1)\IDSS-AgenticAi-Test
collected 44 items

tests/test_agent_tools.py::test_service_tools_cover_crud PASSED          [  2%]
tests/test_agent_tools.py::test_order_creation_validates_customer_and_products PASSED [  4%]
tests/test_agent_tools.py::test_destructive_actions_require_confirmation PASSED [  6%]
tests/test_agent_tools.py::test_agent_records_turn_trace PASSED          [  9%]
tests/unit/test_agent_llm.py::test_agent_initialization PASSED           [ 11%]
tests/unit/test_agent_llm.py::test_agent_process_turn_direct_answer PASSED [ 13%]
tests/unit/test_agent_llm.py::test_agent_process_turn_with_tool_call PASSED [ 15%]
tests/unit/test_agent_llm.py::test_agent_execute_confirmed_action PASSED [ 18%]
tests/unit/test_api_clients.py::test_customer_client_list PASSED         [ 20%]
tests/unit/test_api_clients.py::test_customer_client_get_not_found PASSED [ 22%]
tests/unit/test_api_clients.py::test_customer_client_create PASSED       [ 25%]
tests/unit/test_api_clients.py::test_customer_client_update_and_patch PASSED [ 27%]
tests/unit/test_api_clients.py::test_customer_client_delete PASSED       [ 29%]
tests/unit/test_api_clients.py::test_product_client_list_and_search PASSED [ 31%]
tests/unit/test_api_clients.py::test_product_client_search_by_price PASSED [ 34%]
tests/unit/test_api_clients.py::test_product_client_create PASSED        [ 36%]
tests/unit/test_api_clients.py::test_product_client_update_and_delete PASSED [ 38%]
tests/unit/test_api_clients.py::test_order_client_list_and_get PASSED   [ 40%]
tests/unit/test_api_clients.py::test_order_client_create PASSED          [ 43%]
tests/unit/test_api_clients.py::test_order_client_update_and_delete PASSED [ 45%]
tests/unit/test_api_clients.py::test_client_timeout_handling PASSED     [ 47%]
tests/unit/test_api_clients.py::test_client_connection_error_handling PASSED [ 50%]
tests/unit/test_business_tools.py::test_customer_tools_crud PASSED       [ 52%]
tests/unit/test_business_tools.py::test_product_tools_crud_and_search PASSED [ 54%]
tests/unit/test_business_tools.py::test_validate_and_create_order_success PASSED [ 56%]
tests/unit/test_business_tools.py::test_validate_and_create_order_missing_customer PASSED [ 59%]
tests/unit/test_business_tools.py::test_validate_and_create_order_missing_product PASSED [ 61%]
tests/unit/test_business_tools.py::test_validate_and_create_order_insufficient_stock PASSED [ 63%]
tests/unit/test_business_tools.py::test_validate_and_create_order_invalid_quantity PASSED [ 65%]
tests/unit/test_business_tools.py::test_validate_and_create_order_empty_items PASSED [ 68%]
tests/unit/test_business_tools.py::test_order_status_update PASSED       [ 70%]
tests/unit/test_business_tools.py::test_order_deletion PASSED            [ 72%]
tests/unit/test_business_tools.py::test_get_orders_for_customer PASSED   [ 75%]
tests/unit/test_business_tools.py::test_decimal_precision_in_orders PASSED [ 77%]
tests/unit/test_frontend.py::test_check_services_health PASSED           [ 79%]
tests/unit/test_frontend.py::test_get_status_badge_html PASSED           [ 81%]
tests/unit/test_orchestrator.py::test_orchestrator_read_only_tool PASSED [ 84%]
tests/unit/test_orchestrator.py::test_orchestrator_confirmation_gating PASSED [ 86%]
tests/unit/test_orchestrator.py::test_orchestrator_execute_confirmed_action PASSED [ 88%]
tests/unit/test_orchestrator.py::test_orchestrator_duplicate_mutation_prevention PASSED [ 90%]
tests/unit/test_orchestrator.py::test_orchestrator_multi_step_tool_loop PASSED [ 93%]
tests/integration/test_multi_service_flows.py::test_customer_and_orders_multi_service_flow PASSED [ 95%]
tests/integration/test_multi_service_flows.py::test_create_order_after_verifying_stock_flow PASSED [ 97%]
tests/integration/test_multi_service_flows.py::test_multi_service_graceful_degradation PASSED [100%]

============================= 44 passed in 11.91s =============================
```

### Live End-to-End Suite Output:
```text
tests/end_to_end/test_live_services.py::test_live_e2e_full_business_lifecycle PASSED [100%]
============================== 1 passed in 44.09s ==============================
```

### Live Service Verification Output (`test_services.py`):
```text
--- 1. Testing Customer Service ---
Customer Service is running at http://localhost:8001
Created Customer: ID=1, Name=John Doe
Retrieved Customer: ID=1, Email=john.doe@example.com
Updated Customer: Name=John Updated
Listed Customers: Count=1
Deleted Customer: ID=1
Confirmed Deletion: Status Code=404

--- 2. Testing Product Service ---
Product Service is running at http://localhost:8002
Created Product: ID=1, Name=Laptop, Price=999.99, Stock=10
Retrieved Product: ID=1, Name=Laptop
Updated Product: Stock=8
Listed Products: Count=1
Deleted Product: ID=1
Confirmed Deletion: Status Code=404

--- 3. Testing Order Service ---
Order Service is running at http://localhost:8003
Created Order: ID=1, Customer=1, Total=1999.98, Status=pending
Retrieved Order: ID=1, Items Count=1
Updated Order: Status=completed
Listed Orders: Count=1
Deleted Order: ID=1
Confirmed Deletion: Status Code=404

All service tests passed successfully!
```
