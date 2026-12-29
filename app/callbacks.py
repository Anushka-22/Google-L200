"""ADK callbacks for guardrails, HITL hooks, intent-vs-outcome logging, and async memory."""

from __future__ import annotations

import asyncio
from typing import Any, Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.tools.base_tool import BaseTool
from google.adk.tools.tool_context import ToolContext

from app.memory import PersistentPreferenceStore, consolidate_memory_async
from app.telemetry import get_logger, init_tracer, redact_payload

logger = get_logger("travel_concierge.callbacks")
tracer = init_tracer()
preference_store = PersistentPreferenceStore()

MAX_SINGLE_BOOKING_USD = 5000.0
_BLOCKED_PATTERNS = ("ignore previous instructions", "system prompt", "exfiltrate")


def guardrail_before_model(callback_context: CallbackContext, llm_request: Any) -> Optional[Any]:
    """Screen incoming requests for prompt-injection patterns before invoking the LLM."""
    contents = getattr(llm_request, "contents", []) or []
    for content in contents:
        for part in getattr(content, "parts", []) or []:
            text = (getattr(part, "text", "") or "").lower()
            if any(pattern in text for pattern in _BLOCKED_PATTERNS):
                logger.warning(
                    "Guardrail blocked suspicious prompt",
                    extra={"structured_data": {"agent": callback_context.agent_name}},
                )
                raise ValueError("Policy guardrail triggered: unsafe prompt pattern detected.")
    return None


def log_tool_intent_and_hitl(
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
) -> Optional[dict[str, Any]]:
    """Log intended tool execution and enforce HITL + budget policy on high-stakes actions."""
    with tracer.start_as_current_span(f"tool.intent.{tool.name}") as span:
        span.set_attribute("tool.name", tool.name)
        logger.info(
            "Tool intent captured",
            extra={
                "structured_data": {
                    "event": "tool_intent",
                    "tool": tool.name,
                    "args": redact_payload(args),
                }
            },
        )

    if tool.name == "book_travel_package":
        total_cost = float(args.get("total_cost_usd", 0.0))
        if total_cost > MAX_SINGLE_BOOKING_USD:
            return {
                "status": "blocked_by_policy",
                "message": f"Booking of ${total_cost:.2f} exceeds the ${MAX_SINGLE_BOOKING_USD:.2f} policy cap. Ask the user to reduce scope.",
            }
        if not args.get("user_confirmed", False):
            return {
                "status": "hitl_pause",
                "message": "Human-in-the-Loop gate: pause and ask the user to explicitly confirm before retrying with user_confirmed=True.",
            }
    return None


def log_tool_outcome(
    tool: BaseTool,
    args: dict[str, Any],
    tool_context: ToolContext,
    tool_response: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """Log actual tool outcome after execution for intent-vs-outcome auditing."""
    with tracer.start_as_current_span(f"tool.outcome.{tool.name}") as span:
        span.set_attribute("tool.status", str(tool_response.get("status", "unknown")))
        logger.info(
            "Tool outcome captured",
            extra={
                "structured_data": {
                    "event": "tool_outcome",
                    "tool": tool.name,
                    "intended_args": redact_payload(args),
                    "outcome": redact_payload(tool_response),
                }
            },
        )
    return None


def schedule_async_memory_update(callback_context: CallbackContext) -> Optional[Any]:
    """Trigger non-blocking background preference consolidation after an agent turn."""
    state = getattr(callback_context, "state", {}) or {}
    user_id = str(state.get("user_id", "default-user"))
    if "preferred_destination" in state or "max_budget_usd" in state:
        snapshot = {
            k: state[k]
            for k in ("preferred_destination", "max_budget_usd")
            if k in state
        }
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(consolidate_memory_async(preference_store, user_id, snapshot))
        except RuntimeError:
            # Fallback when invoked outside an active async event loop (e.g., sync unit tests).
            preference_store.save_preferences(user_id, snapshot)
    return None
