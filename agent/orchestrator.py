"""Tool orchestration, order preflight, mutation confirmation, and formatting."""

import hashlib
import json
import time
from typing import Any, Callable

import httpx

from agent.conversation import ToolExecutionTrace
from agent.prompts import (
    build_confirmation_message,
    format_customer_markdown,
    format_order_markdown,
    format_product_markdown,
)
from agent.tool_registry import MUTATING_TOOLS, TOOL_DISPATCHER
from tools.customer_tools import validate_customer_payload
from tools.order_tools import submit_validated_order, validate_order_request, validate_order_update
from tools.product_tools import validate_product_payload

ConfirmationHandler = Callable[[str], bool]
OperationHandler = Callable[[str], None]
DUPLICATE_SUBMISSION_WINDOW_SECONDS = 30
_RECENT_MUTATIONS: dict[str, float] = {}


def _coerce_tool_arguments(args: dict[str, Any]) -> dict[str, Any]:
    """Coerce string representations of numbers into proper int/float types."""
    int_keys = {
        "customer_id",
        "product_id",
        "order_id",
        "id",
        "skip",
        "limit",
        "quantity",
        "stock",
        "stock_quantity",
    }
    float_keys = {"price", "max_price", "min_price", "total_amount", "unit_price"}
    bool_keys = {"is_active", "is_available"}
    cleaned: dict[str, Any] = {}
    for k, v in args.items():
        if k in int_keys and isinstance(v, str) and v.strip().lstrip("-").isdigit():
            cleaned[k] = int(v.strip())
        elif k in float_keys and isinstance(v, str):
            try:
                cleaned[k] = float(v.strip())
            except ValueError:
                cleaned[k] = v
        elif k in bool_keys:
            if isinstance(v, bool):
                cleaned[k] = v
            elif isinstance(v, str):
                v_low = v.strip().lower()
                if v_low in ("true", "1", "yes"):
                    cleaned[k] = True
                elif v_low in ("false", "0", "no"):
                    cleaned[k] = False
                else:
                    cleaned[k] = v
            elif isinstance(v, int) and v in (0, 1):
                cleaned[k] = bool(v)
            else:
                cleaned[k] = v
        elif k in {"phone", "address"} and isinstance(v, (int, float)) and not isinstance(v, bool):
            cleaned[k] = str(v)
        elif isinstance(v, dict):
            cleaned[k] = _coerce_tool_arguments(v)
        elif isinstance(v, list):
            cleaned[k] = [
                _coerce_tool_arguments(item) if isinstance(item, dict) else item
                for item in v
            ]
        else:
            cleaned[k] = v
    return cleaned


class Orchestrator:
    """Validate tool arguments and gate all consequential service operations."""

    def __init__(
        self,
        confirm_callback: ConfirmationHandler | None = None,
        operation_callback: OperationHandler | None = None,
    ) -> None:
        self.confirm_callback = confirm_callback
        self.operation_callback = operation_callback
        self.attempted_mutations: set[str] = set()

    def reset_turn(self) -> None:
        """Clear turn-level mutation deduplication."""
        self.attempted_mutations.clear()

    def _error(
        self,
        name: str,
        arguments: dict[str, Any],
        message: str,
        started: float,
    ) -> tuple[dict[str, Any], ToolExecutionTrace, None]:
        result = {"success": False, "message": message}
        trace = ToolExecutionTrace(
            name,
            arguments,
            result,
            False,
            time.perf_counter() - started,
        )
        return result, trace, None

    def execute_tool_call(
        self,
        tool_call: dict[str, Any],
        require_confirmation: bool = True,
    ) -> tuple[dict[str, Any], ToolExecutionTrace, dict[str, Any] | None]:
        """Execute one LLM tool call and return its result, trace, and pending action."""
        started = time.perf_counter()
        if not isinstance(tool_call, dict):
            return self._error("", {}, "Tool call must be an object.", started)
        function = tool_call.get("function")
        if not isinstance(function, dict):
            return self._error("", {}, "Tool call has no function object.", started)

        name = function.get("name")
        raw_arguments = function.get("arguments", {})
        if not isinstance(name, str) or not name:
            return self._error("", {}, "Tool call has no function name.", started)
        if isinstance(raw_arguments, str):
            try:
                arguments = json.loads(raw_arguments)
            except json.JSONDecodeError as error:
                return self._error(
                    name,
                    {},
                    f"Malformed tool arguments JSON: {error}",
                    started,
                )
        else:
            arguments = raw_arguments
        if not isinstance(arguments, dict):
            return self._error(name, {}, "Tool arguments must be a JSON object.", started)
        arguments = _coerce_tool_arguments(dict(arguments))
        if name not in TOOL_DISPATCHER:
            return self._error(name, arguments, f"Unknown tool: {name}.", started)

        call_kwargs = dict(arguments)
        if name in {"create_customer", "update_customer", "patch_customer"}:
            if "payload" not in call_kwargs:
                customer_id = call_kwargs.pop("customer_id", None)
                payload = dict(call_kwargs)
                call_kwargs = {"payload": payload}
                if customer_id is not None:
                    call_kwargs["customer_id"] = customer_id
        elif name in {"create_product", "update_product", "patch_product"}:
            if "payload" not in call_kwargs:
                product_id = call_kwargs.pop("product_id", None)
                payload = dict(call_kwargs)
                call_kwargs = {"payload": payload}
                if product_id is not None:
                    call_kwargs["product_id"] = product_id
        elif name == "create_order":
            if "payload" not in call_kwargs:
                call_kwargs = {"payload": call_kwargs}
        elif name in {"update_order", "patch_order"}:
            if "payload" not in call_kwargs:
                order_id = call_kwargs.pop("order_id", None)
                payload = dict(call_kwargs)
                call_kwargs = {"payload": payload}
                if order_id is not None:
                    call_kwargs["order_id"] = order_id

        handler = TOOL_DISPATCHER[name]
        confirmation_arguments = arguments
        if name == "create_order":
            payload = call_kwargs.get("payload")
            if not isinstance(payload, dict):
                return self._error(name, arguments, "Order payload must be an object.", started)
            valid, message, validated, expected_total = validate_order_request(
                customer_id=payload.get("customer_id"),
                items=payload.get("items", []),
                shipping_address=payload.get("shipping_address"),
                notes=payload.get("notes"),
            )
            if not valid or validated is None or expected_total is None:
                return self._error(name, arguments, message, started)
            call_kwargs = {
                "payload": validated,
                "expected_total": expected_total,
            }
            confirmation_arguments = validated
            handler = submit_validated_order

        validation_error = _validate_mutation_arguments(name, call_kwargs)
        if validation_error:
            return self._error(name, arguments, validation_error, started)

        if self.operation_callback is not None:
            try:
                self.operation_callback(name)
            except Exception:
                pass

        if name in MUTATING_TOOLS:
            signature = json.dumps(
                [name, call_kwargs],
                sort_keys=True,
                default=str,
                separators=(",", ":"),
            )
            if signature in self.attempted_mutations:
                return self._error(
                    name,
                    arguments,
                    f"Duplicate mutation blocked: {name} was already invoked in this turn.",
                    started,
                )

            now = time.monotonic()
            expired = [
                key
                for key, timestamp in _RECENT_MUTATIONS.items()
                if now - timestamp >= DUPLICATE_SUBMISSION_WINDOW_SECONDS
            ]
            for key in expired:
                del _RECENT_MUTATIONS[key]
            submission_key = hashlib.sha256(signature.encode("utf-8")).hexdigest()
            if submission_key in _RECENT_MUTATIONS:
                return self._error(
                    name,
                    arguments,
                    "An identical mutation was recently submitted. Verify the service record before retrying.",
                    started,
                )

            if require_confirmation:
                prompt = build_confirmation_message(
                    name,
                    confirmation_arguments,
                    extra_info=(
                        f"validated total {call_kwargs['expected_total']}"
                        if name == "create_order"
                        else ""
                    ),
                )
                if self.confirm_callback is None:
                    pending = {
                        "tool_name": name,
                        "arguments": confirmation_arguments,
                        "call_kwargs": call_kwargs,
                        "prompt": prompt,
                        "tool_call": tool_call,
                    }
                    return (
                        {"success": False, "message": f"Confirmation required for {name}."},
                        ToolExecutionTrace(
                            name,
                            arguments,
                            {"success": False, "message": "Awaiting confirmation."},
                            False,
                            time.perf_counter() - started,
                        ),
                        pending,
                    )
                try:
                    confirmed = bool(self.confirm_callback(prompt))
                except Exception:
                    confirmed = False
                if not confirmed:
                    return self._error(
                        name,
                        arguments,
                        f"Operation cancelled: {name} was not executed.",
                        started,
                    )

            self.attempted_mutations.add(signature)
            _RECENT_MUTATIONS[submission_key] = time.monotonic()

        try:
            result = handler(**call_kwargs)
        except (httpx.RequestError, httpx.HTTPStatusError) as error:
            result = {"success": False, "message": f"Service request failed: {error}"}
        except (KeyError, TypeError, ValueError) as error:
            result = {"success": False, "message": f"Invalid tool input: {error}"}

        if not isinstance(result, dict):
            result = {
                "success": False,
                "message": f"{name} returned an invalid service response.",
            }

        trace = ToolExecutionTrace(
            name,
            arguments,
            result,
            bool(result.get("success", False)),
            time.perf_counter() - started,
        )
        return result, trace, None

    @staticmethod
    def format_result(tool_name: str, result: dict[str, Any]) -> str:
        """Format service responses without inventing fields or currency."""
        if not result.get("success"):
            return result.get("message", "The operation failed.")

        for key, formatter in (
            ("customer", format_customer_markdown),
            ("product", format_product_markdown),
            ("order", format_order_markdown),
        ):
            value = result.get(key)
            if isinstance(value, dict):
                return formatter(value)

        for key, formatter in (
            ("customers", format_customer_markdown),
            ("products", format_product_markdown),
            ("orders", format_order_markdown),
        ):
            records = result.get(key)
            if isinstance(records, list):
                if not records:
                    return f"No {key} were found."
                return "\n\n".join(formatter(record) for record in records)

        return result.get("message", f"{tool_name.replace('_', ' ').capitalize()} succeeded.")


def _validate_mutation_arguments(name: str, arguments: dict[str, Any]) -> str | None:
    """Validate mutation payloads before requesting user confirmation."""
    id_keys = {
        "customer": "customer_id",
        "product": "product_id",
        "order": "order_id",
    }

    if name == "create_order":
        return None

    if name.startswith(("update_", "patch_", "delete_")):
        entity_name = name.split("_", maxsplit=1)[1]
        id_key = id_keys[entity_name]
        record_id = arguments.get(id_key)
        if type(record_id) is not int or record_id <= 0:
            return f"{entity_name.capitalize()} ID must be a positive integer."

    if name in {"create_customer", "update_customer", "patch_customer"}:
        payload = arguments.get("payload")
        if not isinstance(payload, dict):
            return "Customer payload must be an object."
        return validate_customer_payload(
            payload,
            full=name in {"create_customer", "update_customer"},
        )
    if name in {"create_product", "update_product", "patch_product"}:
        payload = arguments.get("payload")
        if not isinstance(payload, dict):
            return "Product payload must be an object."
        return validate_product_payload(
            payload,
            full=name in {"create_product", "update_product"},
        )
    if name in {"update_order", "patch_order"}:
        payload = arguments.get("payload")
        if not isinstance(payload, dict):
            return "Order payload must be an object."
        valid, message = validate_order_update(payload)
        return None if valid else message

    return None
