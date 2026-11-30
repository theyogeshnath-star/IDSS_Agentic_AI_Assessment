# Architecture & System Design

## 1. High-Level System Architecture

The AI-Powered Business Assistant is built on a clean, decoupled, layered microservices-and-agent architecture designed to provide natural language business operations over existing FastAPI microservices.

```mermaid
flowchart TD
    User([Business User]) -->|Natural Language| UI[Streamlit Frontend :8501]
    
    subgraph Frontend Layer
        UI --> UI_Components[Components & Custom CSS]
        UI --> HealthChecker[Service Health Monitor]
        UI --> ConfirmModal[Sensitive Action Confirmation Gate]
    end

    subgraph Agentic Orchestration Layer
        UI --> Agent[AIBusinessAgent / AgentTurnResponse]
        Agent --> Orchestrator[AgentOrchestrator]
        Orchestrator --> LLM[Ollama LLM :11434\nllama3.2:3b]
        Orchestrator --> ToolRegistry[Tool Registry & Dynamic Dispatcher]
        Orchestrator --> ConvManager[Conversation Manager & Trace Logger]
    end

    subgraph Business Logic & Validation Layer
        ToolRegistry --> CustTools[Customer Tools]
        ToolRegistry --> ProdTools[Product Tools]
        ToolRegistry --> OrderTools[Order Tools]
        CustTools --> Safety[Business Rules & Confirmation Gates]
        ProdTools --> Safety
        OrderTools --> Safety
    end

    subgraph Integration Layer
        CustTools --> CustClient[Customer API Client]
        ProdTools --> ProdClient[Product API Client]
        OrderTools --> OrderClient[Order API Client]
    end

    subgraph FastAPI Microservices Layer
        CustClient -->|HTTP REST| CustSvc[Customer Service :8001]
        ProdClient -->|HTTP REST| ProdSvc[Product Service :8002]
        OrderClient -->|HTTP REST| OrderSvc[Order Service :8003]
        
        CustSvc --> CustDB[(Customer SQLite DB)]
        ProdSvc --> ProdDB[(Product SQLite DB)]
        OrderSvc --> OrderDB[(Order SQLite DB)]
    end
```

---

## 2. Layered Component Responsibilities

### A. Frontend Layer (`frontend/` & `app.py`)
- **Technology**: Streamlit 1.67.0 with custom responsive dark navy theme CSS (`frontend/styles.py`).
- **Sidebar**: Displays real-time live connectivity status for all 3 microservices and Ollama, alongside session controls (reset conversation, new chat).
- **Chat Interface (`frontend/chat_interface.py`)**: Renders conversational messages, interactive recommendation cards, collapsible JSON tool execution traces, and safe Markdown rendering.
- **Human-in-the-Loop Confirmation**: Mutating and destructive operations (such as record deletion, email updates, and order placement) trigger an explicit in-chat interactive confirmation card preventing accidental changes.

### B. Agentic Orchestration Layer (`agent/`)
- **`AIBusinessAgent` (`agent/llm_agent.py`)**: Central entrypoint handling user queries, conversation history, and tool execution orchestration.
- **`AgentOrchestrator` (`agent/orchestrator.py`)**: Handles the iterative loop of prompting Ollama, parsing structured tool calls, dispatching execution, recording traces, and returning a coherent Markdown summary.
- **`ToolRegistry` (`agent/tool_registry.py`)**: Defines schemas compatible with Ollama/OpenAI tool-calling specifications for 19 distinct operations, manages mutating tool classifications, and provides dynamic runtime dispatching.
- **`ConversationManager` (`agent/conversation.py`)**: Manages in-memory chat session history, tool execution logs, and structured turn contexts.
- **`Prompts` (`agent/prompts.py`)**: Grounding system prompts instructing the LLM to never fabricate records, strictly adhere to tool outputs, and request confirmation for critical state changes.

### C. Business Validation & Tool Layer (`tools/`)
- Pure Python business logic layer enforcing domain validation before calling HTTP APIs:
  - **Stock Pre-Validation**: Prevents order placement if inventory is insufficient or product does not exist.
  - **Customer Pre-Validation**: Verifies customer existence before placing an order.
  - **Decimal Precision**: Computes order item totals and aggregate sums using Python's `Decimal` to avoid floating-point inaccuracies.
  - **Duplicate Mutation Guard**: Deduplicates identical mutation actions within the same turn or session.

### D. Integration Client Layer (`integrations/`)
- Standardized HTTPX clients (`base_client.py`, `customer_client.py`, `product_client.py`, `order_client.py`).
- Automatic request timeout handling (5.0s default, configurable via `.env`).
- Resilient error handling mapping HTTP 404, 422, 500, and network disconnects into standard Python dictionaries `{"success": bool, "data": ..., "error": ...}`.
- Zero direct database access: strict boundary honoring microservice REST endpoints.

---

## 3. Tool Execution & Confirmation Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant UI as Streamlit Chat UI
    participant Agent as AIBusinessAgent
    participant LLM as Ollama (llama3.2:3b)
    participant Tools as Tool Layer
    participant API as Microservice APIs

    User->>UI: "Create an order for customer 1 for 2 units of product 1"
    UI->>Agent: process_turn("Create an order...")
    Agent->>LLM: Prompt + Tool Definitions + History
    LLM-->>Agent: Tool Call: validate_and_create_order(customer_id=1, items=[{product_id:1, quantity:2}])
    
    rect rgb(240, 240, 255)
    Note over Agent,Tools: Business Rule Verification
    Agent->>Tools: validate_and_create_order(...)
    Tools->>API: GET /customers/1 (Customer exists?)
    API-->>Tools: 200 OK (Customer exists)
    Tools->>API: GET /products/1 (Stock sufficient?)
    API-->>Tools: 200 OK (Stock: 50 >= 2)
    end

    alt Operation is Mutating & requires Confirmation
        Tools-->>Agent: Action requires user confirmation (Summary & Details)
        Agent-->>UI: AgentTurnResponse(requires_confirmation=True, pending_action=...)
        UI-->>User: Render Confirmation Card with "Confirm" / "Cancel" buttons
        User->>UI: Clicks "Confirm"
        UI->>Agent: execute_confirmed_action(action_id)
        Agent->>Tools: execute_confirmed_action()
        Tools->>API: POST /orders/ (Payload)
        API-->>Tools: 201 Created (Order ID 10)
        Tools-->>Agent: Success Response
        Agent-->>UI: Final Response with Formatted Order Card & Trace
        UI-->>User: Display Success Message
    else Operation is Read-Only
        Tools->>API: GET /api/...
        API-->>Tools: Response Data
        Tools-->>Agent: Tool Result
        Agent->>LLM: Synthesize Final Natural Answer
        LLM-->>Agent: Final Markdown Response
        Agent-->>UI: AgentTurnResponse
        UI-->>User: Display Response
    end
```

---

## 4. Security & Safety Principles

1. **No Direct Database Access**: The agent never reads or writes SQLite databases directly (`data/`). All data access occurs strictly through RESTful microservice APIs.
2. **Environment Isolation**: Microservice connection parameters and Ollama configurations are loaded via `config/settings.py` from `.env`. Sensitive variables are strictly excluded from version control via `.gitignore`.
3. **No Hallucinated Operations**: The agent prompt strictly forbids stating that an operation succeeded unless an HTTP 200/201 response is confirmed by the microservice client.
4. **Resilient Degradation**: If Ollama or a microservice is offline, the UI highlights the affected service with red status badges and provides actionable instructions to restart the service.
