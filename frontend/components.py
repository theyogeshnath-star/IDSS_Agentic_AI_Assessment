"""Minimalist Apple-inspired UI components: cards, service pills, traces, suggestions."""

import streamlit as st
from typing import Any, Optional


def render_service_pill(name: str, is_online: bool, port_info: str) -> None:
    """Render a clean, minimal status row in the sidebar."""
    dot_class = "dot-online" if is_online else "dot-offline"
    status_text = "Online" if is_online else "Offline"
    st.markdown(
        f"""
        <div class="service-row">
            <div>
                <div class="service-name">{name}</div>
                <div class="service-port">{port_info}</div>
            </div>
            <div class="status-dot-container">
                <span class="status-dot {dot_class}"></span>
                <span>{status_text}</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_hero_section() -> None:
    """Display clean welcome header with exact title and subtitle."""
    st.markdown(
        """
        <div class="welcome-container">
            <div class="welcome-title">How can I help you today?</div>
            <div class="welcome-subtitle">Your intelligent assistant for customers, products and orders.</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_suggested_prompts() -> Optional[str]:
    """Render the four requested minimal prompt cards. Returns prompt query if clicked."""
    st.markdown("<div class='suggested-section-label'>Suggested Actions</div>", unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    # 4 distinct requested actions
    prompts_col1 = [
        ("Show all customers.", "List all customer accounts in the database"),
        ("Search products.", "Find products under a given price threshold (e.g. 50.0)"),
    ]
    prompts_col2 = [
        ("View customer orders.", "Show all orders for customer ID 1"),
        ("Create a new customer.", "Register a new customer with contact details"),
    ]

    clicked_prompt: Optional[str] = None

    with col1:
        for query, desc in prompts_col1:
            label = f"**{query}**\n\n{desc}"
            if st.button(label, key=f"btn_{query}", use_container_width=True):
                clicked_prompt = query

    with col2:
        for query, desc in prompts_col2:
            label = f"**{query}**\n\n{desc}"
            if st.button(label, key=f"btn_{query}", use_container_width=True):
                clicked_prompt = query

    return clicked_prompt


def render_tool_traces(traces: list[Any]) -> None:
    """Render collapsible tool execution traces with minimal black-and-white styling."""
    if not traces:
        return

    count = len(traces)
    label = f"Execution Trace ({count} operation{'s' if count > 1 else ''})"

    with st.expander(label, expanded=False):
        for idx, trace in enumerate(traces, 1):
            t_name = getattr(trace, "tool_name", "tool")
            t_dur = getattr(trace, "execution_time_seconds", 0.0)
            t_success = getattr(trace, "success", True)
            status_symbol = "✓" if t_success else "✗"

            st.markdown(f"**Step {idx} [{status_symbol}]** `{t_name}` — *{t_dur:.3f}s*")

            args = getattr(trace, "arguments", {})
            result = getattr(trace, "result", {})

            col_args, col_res = st.columns(2)
            with col_args:
                st.caption("Arguments")
                st.json(args, expanded=False)
            with col_res:
                st.caption("Result")
                st.json(result, expanded=False)

            if idx < count:
                st.divider()
