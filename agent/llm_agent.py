"""Ollama-backed agent coordinating validated microservice tools."""

import json
from dataclasses import dataclass, field
from typing import Any, Callable

import httpx

from agent.conversation import ConversationManager, ToolExecutionTrace
from agent.orchestrator import Orchestrator, _RECENT_MUTATIONS
from agent.prompts import SYSTEM_PROMPT
from agent.tool_registry import TOOL_SCHEMAS
from config.settings import settings

ConfirmationHandler = Callable[[str], bool]
OperationHandler = Callable[[str], None]
TOOLS = TOOL_SCHEMAS
MAX_TOOL_ITERATIONS = settings.max_tool_iterations


def ask_ollama(messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Send one non-streaming request to the configured Ollama instance."""
    with httpx.Client(timeout=settings.ollama_timeout_seconds) as client:
        response = client.post(
            settings.ollama_url,
            json={
                "model": settings.ollama_model,
                "messages": messages,
                "tools": TOOL_SCHEMAS,
                "stream": False,
            },
        )
    response.raise_for_status()
    body = response.json()
    if not isinstance(body, dict) or not isinstance(body.get("message"), dict):
        raise ValueError("Ollama returned an invalid response structure.")
    return body


@dataclass
class AgentTurnResponse:
    """Content and metadata returned by one agent turn."""

    content: str
    traces: list[ToolExecutionTrace] = field(default_factory=list)
    pending_confirmation: dict[str, Any] | None = None
    success: bool = True


class AIBusinessAgent:
    """Process natural-language requests through Ollama and service API tools."""

    def __init__(self, model_name: str | None = None) -> None:
        self.model_name = model_name or settings.ollama_model
        self.ollama_url = settings.ollama_url
        self.timeout = settings.ollama_timeout_seconds
        self.max_iterations = settings.max_tool_iterations

    def call_ollama(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        """Send a non-streaming Ollama chat request with registered tools."""
        if (
            self.model_name == settings.ollama_model
            and self.ollama_url == settings.ollama_url
            and self.timeout == settings.ollama_timeout_seconds
        ):
            return ask_ollama(messages)
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                self.ollama_url,
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "tools": TOOL_SCHEMAS,
                    "stream": False,
                },
            )
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or not isinstance(body.get("message"), dict):
            raise ValueError("Ollama returned an invalid response structure.")
        return body

    @staticmethod
    def _synthesize_multi_service_results(
        user_message: str,
        orchestrator: Orchestrator,
        collected: list[tuple[str, dict[str, Any]]],
        traces: list[ToolExecutionTrace],
    ) -> None:
        """When multi-service query asks for customer and orders, ensure both are present."""
        called_tools = {name for name, _ in collected}
        if "get_customer_orders" in called_tools and "get_customer" not in called_tools:
            lowered_q = user_message.lower()
            if "customer" in lowered_q and any(w in lowered_q for w in ("show", "detail", "get", "view", "find", "who", "info", "together")):
                for tr in list(traces):
                    if tr.tool_name == "get_customer_orders":
                        cid = tr.arguments.get("customer_id")
                        if cid:
                            c_res, c_trace, _ = orchestrator.execute_tool_call({
                                "function": {"name": "get_customer", "arguments": {"customer_id": cid}}
                            })
                            traces.insert(0, c_trace)
                            collected.insert(0, ("get_customer", c_res))
                        break

    @staticmethod
    def _finish(
        conversation: ConversationManager,
        content: str,
        traces: list[ToolExecutionTrace],
        success: bool,
        pending: dict[str, Any] | None = None,
    ) -> AgentTurnResponse:
        response = AgentTurnResponse(
            content=content,
            traces=traces,
            pending_confirmation=pending,
            success=success,
        )
        conversation.add_assistant_message(
            content,
            traces=traces,
            pending_confirmation=pending,
        )
        return response

    def run_turn(
        self,
        user_message: str,
        conversation: ConversationManager | None = None,
        confirm_callback: ConfirmationHandler | None = None,
        executed_confirmed_tool: dict[str, Any] | None = None,
        operation_callback: OperationHandler | None = None,
    ) -> AgentTurnResponse:
        """Process one user request, optionally continuing an approved action."""
        conv = conversation or ConversationManager()
        traces: list[ToolExecutionTrace] = []
        if not isinstance(user_message, str):
            return self._finish(conv, "Please provide a text request.", traces, False)
        if not user_message.strip() and not executed_confirmed_tool:
            return self._finish(conv, "Please provide a query or instruction.", traces, False)

        orchestrator = Orchestrator(
            confirm_callback=confirm_callback,
            operation_callback=operation_callback,
        )
        if executed_confirmed_tool:
            tool_name = executed_confirmed_tool.get("tool_name")
            raw_call = executed_confirmed_tool.get("tool_call")
            if not isinstance(raw_call, dict):
                call_kwargs = executed_confirmed_tool.get("call_kwargs", {})
                raw_call = {
                    "function": {
                        "name": tool_name,
                        "arguments": call_kwargs.get("payload", call_kwargs),
                    }
                }
            result, trace, _ = orchestrator.execute_tool_call(
                raw_call,
                require_confirmation=False,
            )
            traces.append(trace)
            content = orchestrator.format_result(str(tool_name), result)
            return self._finish(conv, content, traces, bool(result.get("success")))

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        for previous in conv.messages[-10:]:
            messages.append({"role": previous.role, "content": previous.content})
        messages.append({"role": "user", "content": user_message.strip()})
        conv.add_user_message(user_message.strip())

        collected: list[tuple[str, dict[str, Any]]] = []
        for _ in range(self.max_iterations):
            try:
                response_data = self.call_ollama(messages)
            except httpx.TimeoutException:
                if collected:
                    self._synthesize_multi_service_results(user_message, orchestrator, collected, traces)
                    content = "\n\n".join(
                        orchestrator.format_result(name, result)
                        for name, result in collected
                    )
                    return self._finish(
                        conv,
                        content,
                        traces,
                        all(result.get("success", False) for _, result in collected),
                    )
                return self._finish(
                    conv,
                    "Ollama request timed out. Check that the local model is responsive.",
                    traces,
                    False,
                )
            except httpx.InvalidURL as error:
                return self._finish(conv, f"Ollama URL is invalid: {error}", traces, False)
            except httpx.HTTPStatusError as error:
                return self._finish(
                    conv,
                    f"Ollama returned HTTP {error.response.status_code}.",
                    traces,
                    False,
                )
            except httpx.RequestError as error:
                return self._finish(
                    conv,
                    "Ollama Service Unavailable. "
                    f"Cannot connect to Ollama: {error}. Start Ollama and ensure "
                    f"the configured model is available (ollama run {self.model_name}).",
                    traces,
                    False,
                )
            except (ValueError, json.JSONDecodeError) as error:
                return self._finish(
                    conv,
                    f"Ollama returned an invalid response: {error}",
                    traces,
                    False,
                )

            assistant_message = response_data["message"]
            tool_calls = assistant_message.get("tool_calls", [])
            if not isinstance(tool_calls, list):
                return self._finish(
                    conv,
                    "Ollama returned malformed tool calls.",
                    traces,
                    False,
                )
            if not tool_calls:
                if collected:
                    self._synthesize_multi_service_results(user_message, orchestrator, collected, traces)
                    content = "\n\n".join(
                        orchestrator.format_result(name, result)
                        for name, result in collected
                    )
                    return self._finish(
                        conv,
                        content,
                        traces,
                        all(result.get("success", False) for _, result in collected),
                    )
                content = assistant_message.get("content", "")
                if not isinstance(content, str):
                    content = ""
                content = content.strip()
                if _looks_like_business_question(user_message) and not _is_clarification(content):
                    content = (
                        "I couldn't retrieve the requested business information. "
                        "Please clarify the record or provide the required ID."
                    )
                return self._finish(
                    conv,
                    content or "I could not generate a response.",
                    traces,
                    bool(content),
                )

            messages.append(assistant_message)
            for tool_call in tool_calls:
                function = (
                    tool_call.get("function", {})
                    if isinstance(tool_call, dict)
                    else {}
                )
                name = (
                    function.get("name", "unknown")
                    if isinstance(function, dict)
                    else "unknown"
                )
                result, trace, pending = orchestrator.execute_tool_call(tool_call)
                traces.append(trace)
                if pending is not None:
                    return self._finish(
                        conv,
                        pending["prompt"],
                        traces,
                        True,
                        pending,
                    )
                collected.append((name, result))
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": (
                            tool_call.get("id", "")
                            if isinstance(tool_call, dict)
                            else ""
                        ),
                        "content": json.dumps(
                            result,
                            ensure_ascii=False,
                            default=str,
                        ),
                    }
                )

        if collected:
            self._synthesize_multi_service_results(user_message, orchestrator, collected, traces)
            content = "\n\n".join(
                orchestrator.format_result(name, result)
                for name, result in collected
            )
            return self._finish(
                conv,
                content,
                traces,
                all(result.get("success", False) for _, result in collected),
            )
        return self._finish(
            conv,
            f"Iteration Limit Reached: The agent could not complete the request within {self.max_iterations} tool iterations.",
            traces,
            False,
        )


agent_singleton = AIBusinessAgent()


def execute_tool(
    tool_call: dict[str, Any],
    confirm: ConfirmationHandler | None = None,
    attempted_mutations: set[str] | None = None,
) -> dict[str, Any]:
    """Execute one validated tool call through the shared orchestrator."""
    orchestrator = Orchestrator(confirm_callback=confirm)
    if attempted_mutations:
        orchestrator.attempted_mutations.update(attempted_mutations)
    result, _, pending = orchestrator.execute_tool_call(tool_call)
    if attempted_mutations is not None:
        attempted_mutations.update(orchestrator.attempted_mutations)
    if pending is not None:
        return {**result, "prompt": pending["prompt"]}
    return result


def chat(
    user_message: str,
    confirm: ConfirmationHandler | None = None,
    on_tool: OperationHandler | None = None,
) -> str:
    """Compatibility entry point used by the command-line interface."""
    return agent_singleton.run_turn(
        user_message,
        confirm_callback=confirm,
        operation_callback=on_tool,
    ).content


def _looks_like_business_question(message: str) -> bool:
    terms = (
        "customer",
        "product",
        "order",
        "purchase",
        "stock",
        "inventory",
        "sku",
        "price",
        "delete",
        "create",
        "update",
        "change",
        "cancel",
    )
    lowered = message.casefold()
    return any(term in lowered for term in terms)


def _is_clarification(content: str) -> bool:
    lowered = content.strip().casefold()
    return lowered.endswith("?") or lowered.startswith(
        ("please provide ", "could you provide ", "what is ", "which ")
    )


