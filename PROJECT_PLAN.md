# AI Business Assistant — Project Plan & Roadmap

## 1. Project Objective & Scope

Deliver an enterprise-grade AI-powered Business Assistant for a microservices-based business application. The solution empowers business users to interact with three independent FastAPI services (Customer, Product, Order) using natural language through both a modern Streamlit chatbot web interface and a terminal CLI.

The agent uses a local Ollama LLM (`llama3.2:3b`), performs structured tool calling, validates business constraints (customer existence, product stock, decimal math), requires human confirmation for destructive mutations, and never accesses service databases directly.

---

## 2. Target Architecture

```text
Streamlit Web UI (:8501) / Interactive CLI
                  │
                  ▼
         AIBusinessAgent & Orchestrator
         (Ollama llama3.2:3b / Tool Loop)
                  │
                  ▼
         Business Validation Layer
  (Customer / Product / Order Tools, Decimal Math,
   Stock Checks, Confirmation Gates, Duplicate Guard)
                  │
                  ▼
         Integration Client Layer
   (CustomerClient, ProductClient, OrderClient)
                  │
    ┌─────────────┼─────────────┐
    ▼             ▼             ▼
Customer API   Product API   Order API
  (:8001)       (:8002)       (:8003)
    │             │             │
    ▼             ▼             ▼
Customer DB    Product DB    Order DB
```

---

## 3. Milestones & Implementation Batches

- [x] **Batch 1: Foundation & Workspace Setup**
  - Inspected repository, Python virtual environment, SQLite databases, and running microservices.
  - Installed `streamlit` (1.67.0) and `pytest` (9.2.0) via `uv`.
  - Configured `.gitignore` to protect `.env` secrets and SQLite database binaries.
  - Created `.env.example` and `config/settings.py`.
- [x] **Batch 2: Microservice Integration**
  - Built `integrations/base_client.py` with standard response envelope and error recovery.
  - Implemented `integrations/customer_client.py`, `product_client.py`, and `order_client.py`.
  - Tested clients with 14 unit tests in `tests/unit/test_api_clients.py`.
- [x] **Batch 3: Agent Intelligence**
  - Implemented Ollama LLM structured tool-calling in `agent/tool_registry.py` and `agent/orchestrator.py`.
  - Bounded tool execution loop to `MAX_TOOL_ITERATIONS = 8`.
  - Implemented context-aware conversation tracking in `agent/conversation.py`.
- [x] **Batch 4: CRUD & Business Validation**
  - Full CRUD operations for Customer, Product, and Order services.
  - Customer existence validation before order placement.
  - Product catalog validation and stock sufficiency checks.
  - Accurate Decimal monetary calculations avoiding float inaccuracies.
  - In-chat confirmation gating for mutating actions.
  - Duplicate mutation prevention.
- [x] **Batch 5: Streamlit Frontend**
  - Created dark navy theme with purple/blue gradients in `frontend/styles.py`.
  - Built live service health pills, hero card, and collapsible tool execution traces in `frontend/components.py`.
  - Built conversational chat interface with confirmation modal in `frontend/chat_interface.py`.
  - Created `app.py` entrypoint.
- [x] **Batch 6: Advanced Capabilities**
  - Cross-service orchestration (e.g. Customer lookup combined with Order history).
  - Clarifying dialogues and detailed execution traces.
  - Graceful degradation on network/service failure.
- [x] **Batch 7: Complete Testing**
  - Unit tests: 33 tests across clients, tools, orchestrator, agent, and UI.
  - Integration tests: 3 multi-service workflow tests.
  - Assessment compatibility: 4 tests in `tests/test_agent_tools.py`.
  - Live End-to-End: 1 live test executing 10 assertions against running ports.
  - Live Smoke Suite: 27 assertions in `test_services.py`.
- [x] **Batch 8: Final Submission Preparation**
  - Authored `docs/architecture.md`, `docs/api_documentation.md`, and `docs/testing.md`.
  - Updated root `README.md` with complete quickstart, UI instructions, and test logs.
  - Verified Git cleanliness and `.gitignore` safety.

---

## 4. Verification Record

- **Unit & Integration Suite**: `uv run pytest tests/unit tests/integration tests/test_agent_tools.py` -> **44 passed in 11.91s**.
- **Live End-to-End Suite**: `uv run pytest tests/end_to_end/test_live_services.py` -> **1 passed in 44.09s**.
- **Microservices Smoke Suite**: `uv run python test_services.py` -> **All 27 assertions passed**.
