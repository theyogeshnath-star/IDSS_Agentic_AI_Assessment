"""Main chat interface for Streamlit incorporating minimal black-and-white design and session management."""

import time
import httpx
import streamlit as st
from typing import Any

from config.settings import settings
from agent.llm_agent import agent_singleton, AgentTurnResponse
from agent.conversation import ConversationManager
from agent.orchestrator import _RECENT_MUTATIONS
from frontend.styles import apply_styles
from frontend.components import (
    render_service_pill,
    render_hero_section,
    render_suggested_prompts,
    render_tool_traces,
)


def check_services_health() -> dict[str, bool]:
    """Perform quick non-blocking probes on the 3 microservices and Ollama."""
    health: dict[str, bool] = {
        "Customer Service": False,
        "Product Service": False,
        "Order Service": False,
        "Ollama LLM": False,
    }

    endpoints = [
        ("Customer Service", f"{settings.customer_service_url}/health"),
        ("Product Service", f"{settings.product_service_url}/health"),
        ("Order Service", f"{settings.order_service_url}/health"),
        ("Ollama LLM", settings.ollama_tags_url),
    ]

    for name, url in endpoints:
        try:
            with httpx.Client(timeout=1.2) as client:
                r = client.get(url)
                if r.status_code < 400:
                    health[name] = True
        except Exception:
            health[name] = False

    return health


def init_session_state() -> None:
    """Initialize persistent Streamlit session keys supporting multi-conversation memory."""
    if "conversations" not in st.session_state:
        st.session_state.conversations = {}

    if "current_conv_id" not in st.session_state:
        conv_id = "chat_1"
        st.session_state.current_conv_id = conv_id
        st.session_state.conversations[conv_id] = {
            "title": "New Conversation",
            "messages": [],
            "manager": ConversationManager(),
        }

    if "pending_confirmation" not in st.session_state:
        st.session_state.pending_confirmation = None

    if "suggested_input" not in st.session_state:
        st.session_state.suggested_input = None


def start_new_conversation() -> None:
    """Create a genuinely new conversation, resetting history and turn mutation limits."""
    _RECENT_MUTATIONS.clear()
    st.session_state.pending_confirmation = None
    st.session_state.suggested_input = None

    # Generate next conversation ID
    new_id = f"chat_{int(time.time() * 1000)}"
    st.session_state.conversations[new_id] = {
        "title": "New Conversation",
        "messages": [],
        "manager": ConversationManager(),
    }
    st.session_state.current_conv_id = new_id


def render_sidebar(health_state: dict[str, bool]) -> None:
    """Render minimal black-and-white sidebar with branding, new chat, and service health."""
    with st.sidebar:
        st.markdown(
            """
            <div class="brand-container">
                <div class="brand-title">AI Business Assistant</div>
                <div class="brand-subtitle">Microservices Agentic Platform</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Primary Black New Chat Button
        if st.button("＋ New Chat", use_container_width=True, type="primary", key="btn_new_chat"):
            start_new_conversation()
            st.rerun()

        # Recent Conversations List
        st.markdown("<h3>Recent Conversations</h3>", unsafe_allow_html=True)
        conv_items = list(st.session_state.conversations.items())
        # Display most recent first (up to 5)
        for c_id, c_data in reversed(conv_items[-5:]):
            is_active = c_id == st.session_state.current_conv_id
            title = c_data.get("title", "Conversation")
            if len(title) > 28:
                title = title[:25] + "..."

            btn_label = f"● {title}" if is_active else f"  {title}"
            if st.button(
                btn_label,
                key=f"conv_{c_id}",
                use_container_width=True,
                type="secondary",
            ):
                if c_id != st.session_state.current_conv_id:
                    st.session_state.current_conv_id = c_id
                    st.session_state.pending_confirmation = None
                    st.rerun()

        st.divider()

        # Service Infrastructure Status
        st.markdown("<h3>Service Status</h3>", unsafe_allow_html=True)
        render_service_pill("Customer Service", health_state["Customer Service"], "Port 8001")
        render_service_pill("Product Service", health_state["Product Service"], "Port 8002")
        render_service_pill("Order Service", health_state["Order Service"], "Port 8003")
        render_service_pill("Ollama LLM", health_state["Ollama LLM"], f"{settings.ollama_model}")

        st.divider()
        st.caption("Python 3.12 | FastAPI REST | SQLite WAL")


def render_chat_app() -> None:
    """Main Streamlit application layout and event loop."""
    st.set_page_config(
        page_title="AI Business Assistant",
        page_icon="⚡",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    # Inject Minimalist Apple/Betterment CSS
    st.markdown(apply_styles(), unsafe_allow_html=True)
    init_session_state()

    # Sidebar monitoring
    health = check_services_health()
    render_sidebar(health)

    # Current active conversation data
    curr_id = st.session_state.current_conv_id
    if curr_id not in st.session_state.conversations:
        start_new_conversation()
        curr_id = st.session_state.current_conv_id

    curr_conv = st.session_state.conversations[curr_id]
    messages: list[dict[str, Any]] = curr_conv["messages"]
    manager: ConversationManager = curr_conv["manager"]

    # Main Chat View Container
    main_area = st.container()

    clicked_suggestion: str | None = None

    with main_area:
        # Display Welcome Screen if conversation is empty
        if not messages:
            render_hero_section()
            clicked_suggestion = render_suggested_prompts()

        # Render conversation history with distinct User/AI styling
        for msg in messages:
            role = msg.get("role", "assistant")
            content = msg.get("content", "")
            traces = msg.get("traces", [])

            with st.chat_message(role):
                st.markdown(content)
                if traces:
                    render_tool_traces(traces)

        # In-Chat Confirmation Modal for Consequential Actions
        if st.session_state.pending_confirmation:
            pending = st.session_state.pending_confirmation
            st.markdown(
                f"""
                <div class="confirm-box">
                    <div class="confirm-title">Confirmation Required</div>
                    <div class="confirm-body">{pending.get('prompt', 'Please confirm before executing this action.')}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            col_yes, col_no = st.columns([1, 1])
            with col_yes:
                if st.button("Confirm Operation", type="primary", key="btn_confirm_action", use_container_width=True):
                    with st.spinner("Executing confirmed action..."):
                        response: AgentTurnResponse = agent_singleton.run_turn(
                            user_message="",
                            executed_confirmed_tool=pending,
                        )
                        messages.append({
                            "role": "assistant",
                            "content": response.content,
                            "traces": response.traces,
                        })
                        manager.add_assistant_message(
                            content=response.content,
                            traces=response.traces,
                        )
                        st.session_state.pending_confirmation = None
                        st.rerun()

            with col_no:
                if st.button("Cancel", type="secondary", key="btn_cancel_action", use_container_width=True):
                    messages.append({
                        "role": "assistant",
                        "content": "Operation cancelled. No changes were made.",
                        "traces": [],
                    })
                    manager.add_assistant_message(content="Operation cancelled. No changes were made.")
                    st.session_state.pending_confirmation = None
                    st.rerun()

    # Check for suggested prompt button click
    if clicked_suggestion:
        st.session_state.suggested_input = clicked_suggestion
        st.rerun()

    # Fixed Chat Input Bar - always visible, outside any conditional blocks
    user_input = st.chat_input("Ask a question, search products, or manage orders...")

    prompt_to_run = user_input or st.session_state.suggested_input
    if prompt_to_run:
        # Clear suggested_input immediately
        st.session_state.suggested_input = None

        # Auto-title conversation on first message
        if not messages:
            title_text = prompt_to_run.strip()
            curr_conv["title"] = title_text if len(title_text) <= 30 else title_text[:27] + "..."

        # Append User Message to session and agent manager
        messages.append({"role": "user", "content": prompt_to_run})
        manager.add_user_message(prompt_to_run)

        # Clear any old pending confirmation when user asks a new question
        st.session_state.pending_confirmation = None

        with main_area:
            with st.chat_message("user"):
                st.markdown(prompt_to_run)

            with st.chat_message("assistant"):
                with st.spinner("Processing request..."):
                    response = agent_singleton.run_turn(
                        prompt_to_run,
                        conversation=manager,
                    )
                    st.markdown(response.content)
                    if response.traces:
                        render_tool_traces(response.traces)

                    # Persist response
                    messages.append({
                        "role": "assistant",
                        "content": response.content,
                        "traces": response.traces,
                    })
                    manager.add_assistant_message(
                        content=response.content,
                        traces=response.traces,
                        pending_confirmation=response.pending_confirmation,
                    )

                    if response.pending_confirmation:
                        st.session_state.pending_confirmation = response.pending_confirmation

        # Trigger clean rerun to update history and refresh input
        st.rerun()
