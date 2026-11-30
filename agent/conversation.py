"""Conversation state and history management for session-based chats."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


@dataclass
class ToolExecutionTrace:
    """Detailed trace of an executed tool call."""
    tool_name: str
    arguments: dict[str, Any]
    result: dict[str, Any]
    success: bool
    execution_time_seconds: float = 0.0
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


@dataclass
class ChatMessage:
    """Individual chat message within a session."""
    role: str  # "user", "assistant", "system", "tool"
    content: str
    tool_calls: Optional[list[dict[str, Any]]] = None
    traces: list[ToolExecutionTrace] = field(default_factory=list)
    pending_confirmation: Optional[dict[str, Any]] = None
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%H:%M:%S"))


class ConversationManager:
    """Manages multi-turn conversation memory and structured message history."""

    def __init__(self) -> None:
        self.messages: list[ChatMessage] = []

    def add_user_message(self, content: str) -> ChatMessage:
        msg = ChatMessage(role="user", content=content)
        self.messages.append(msg)
        return msg

    def add_assistant_message(
        self,
        content: str,
        tool_calls: Optional[list[dict[str, Any]]] = None,
        traces: Optional[list[ToolExecutionTrace]] = None,
        pending_confirmation: Optional[dict[str, Any]] = None,
    ) -> ChatMessage:
        msg = ChatMessage(
            role="assistant",
            content=content,
            tool_calls=tool_calls,
            traces=traces or [],
            pending_confirmation=pending_confirmation,
        )
        self.messages.append(msg)
        return msg

    def clear(self) -> None:
        self.messages.clear()

    def get_llm_messages(self) -> list[dict[str, Any]]:
        """Format history for Ollama / LLM chat completion API."""
        formatted: list[dict[str, Any]] = []
        for msg in self.messages:
            entry: dict[str, Any] = {"role": msg.role, "content": msg.content}
            if msg.tool_calls:
                entry["tool_calls"] = msg.tool_calls
            formatted.append(entry)
        return formatted
