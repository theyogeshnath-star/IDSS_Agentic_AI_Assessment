# IDSS_Agentic_AI_Assessment

An Agentic AI-powered Business Assistant built with Python, Ollama, and Streamlit. Integrates Customer, Product, and Order microservices to handle natural-language queries, CRUD operations, multi-step workflows, and business validations through an interactive chatbot.

---

# AI Business Assistant — Microservices Agentic AI

An enterprise-ready, natural language Business Assistant built for microservices-based business applications. Users can interact via a modern, dark-themed Streamlit chat interface or a terminal CLI to orchestrate business operations across independent FastAPI microservices (Customer, Product, and Order).

Powered by a local Ollama LLM (`llama3.2:3b`), the agent performs structured tool-calling, multi-step cross-service workflows, preflight business validation (customer verification, stock checks, exact Decimal pricing), duplicate mutation prevention, and interactive confirmation gating for destructive operations.

---

## 📑 Table of Contents

- [Key Features](#-key-features)
- [Architecture](#-architecture)
- [Prerequisites](#-prerequisites)
- [Installation & Quickstart](#-installation--quickstart)
- [Running the Microservices](#-running-the-microservices)
- [Running the Streamlit UI](#-running-the-streamlit-ui)
- [Running the CLI Agent](#-running-the-cli-agent)
- [Example Queries & Capabilities](#-example-queries--capabilities)
- [Testing & Quality Assurance](#-testing--quality-assurance)
- [Project Structure](#-project-structure)
- [Documentation Index](#-documentation-index)
- [Safety & Reliability Guarantees](#-safety--reliability-guarantees)

---

## 🚀 Key Features

- **Decoupled Architecture**: Strictly communicates via HTTP REST APIs (`httpx`). Never accesses service SQLite databases directly.
- **Local AI Privacy**: Powered locally by Ollama using `llama3.2:3b`. Zero external telemetry or API fees.
- **Interactive Streamlit UI**:
  - Apple/Betterment-inspired minimalist black-and-white interface with crisp contrast and refined typography.
  - Visually distinct chat bubbles: right-aligned black bubble with white text for user messages; left-aligned soft light-grey card with crisp dark text for assistant responses.
  - Real-time live status pills monitoring Customer (:8001), Product (:8002), Order (:8003), and Ollama (:11434).
  - Interactive prompt suggestion cards for fast navigation.
  - Collapsible JSON execution traces displaying tool arguments, HTTP responses, and latency.
  - In-chat confirmation modal for mutating operations (e.g., delete customer, update stock, place order).
  - Permanent, editable chat input with instant submission and clear upon send.
  - Multi-conversation history in the sidebar with active indicators and quick switching.
- **Enterprise Business Validation**:
  - Pre-validates customer existence and catalog product stock before order submission.
  - High-precision monetary calculations using Python's `Decimal`.
  - In-memory duplicate mutation guard preventing duplicate API submissions in the same turn.
- **Comprehensive Test Suite**: 46 automated Pytest tests (unit, integration, E2E) + 27 microservice smoke checks + full live CRUD & validation suite.

---

## 🏛️ Architecture

```text
                                 +-------------------------+
                                 |   Business User (UI)    |
                                 +-------------------------+
                                              |
                   +--------------------------+--------------------------+
                   |                                                     |
        Streamlit Web App (:8501)                               Terminal CLI
       (frontend/chat_interface.py)                           (agent_cli.py)
                   |                                                     |
                   +--------------------------+--------------------------+
                                              |
                                              v
                              +-------------------------------+
                              |    Agent Orchestrator Layer   |
                              |   (agent/llm_agent.py)        |
                              |   (agent/orchestrator.py)     |
                              +-------------------------------+
                                      |               ^
                   Tool Schema Calls  |               |  Natural Language
                                      v               |
                             +------------------+     |
                             |   Ollama LLM     |-----+
                             |  (llama3.2:3b)   |
                             +------------------+
                                      |
                                      v
                             +------------------+
                             | Business Tools   |  (Validation, Stock Checks,
                             | (tools/*)        |   Decimal Precision, Guard)
                             +------------------+
                                      |
                             +------------------+
                             | API Clients      |  (HTTPX, Timeouts, Envelopes)
                             | (integrations/*) |
                             +------------------+
                                      |
         +-----------------------------+-----------------------------+
         |                             |                             |
         v                             v                             v
 +----------------+            +----------------+            +----------------+
 | Customer API   |            | Product API    |            | Order API      |
 | Port: 8001     |            | Port: 8002     |            | Port: 8003     |
 +----------------+            +----------------+            +----------------+
         |                             |                             |
         v                             v                             v
 [ Customer DB ]               [ Product DB ]                [ Order DB ]
```

---

## 📚 Documentation Index

- [Architecture & Design (`docs/architecture.md`)](file:///c:/Users/Yogesh%20Nath/Desktop/ID_Soft-Assestment/IDSS-AgenticAi-Test%20(1)%20(1)/IDSS-AgenticAi-Test/docs/architecture.md)
- [API & Tool Schemas (`docs/api_documentation.md`)](file:///c:/Users/Yogesh%20Nath/Desktop/ID_Soft-Assestment/IDSS-AgenticAi-Test%20(1)%20(1)/IDSS-AgenticAi-Test/docs/api_documentation.md)
- [Testing & QA (`docs/testing.md`)](file:///c:/Users/Yogesh%20Nath/Desktop/ID_Soft-Assestment/IDSS-AgenticAi-Test%20(1)%20(1)/IDSS-AgenticAi-Test/docs/testing.md)
- [Project Plan (`PROJECT_PLAN.md`)](file:///c:/Users/Yogesh%20Nath/Desktop/ID_Soft-Assestment/IDSS-AgenticAi-Test%20(1)%20(1)/IDSS-AgenticAi-Test/PROJECT_PLAN.md)
- [Implementation Status (`IMPLEMENTATION_STATUS.md`)](file:///c:/Users/Yogesh%20Nath/Desktop/ID_Soft-Assestment/IDSS-AgenticAi-Test%20(1)%20(1)/IDSS-AgenticAi-Test/IMPLEMENTATION_STATUS.md)

---

## 🛡️ Safety & Reliability Guarantees

1. **Zero Database Probing**: The AI agent operates purely as an API client, preserving service boundary isolation.
2. **Explicit Confirmation**: Any mutating call (create, update, delete) requires user confirmation before execution.
3. **Deterministic Pricing**: Order totals are computed strictly with Python's `Decimal` rather than floating point math or model guessing.
4. **No Hallucinated Success**: If an API returns an error or status code ≥ 400, the assistant reports the exact failure to the user.
5. **Duplicate Prevention**: Identical mutating operations within a turn are automatically blocked.

---

*For full details, see the documentation files in the `docs/` directory.*
