"""Multi-agent ADK orchestration with Flash/Pro routing, compaction, and HITL."""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.adk.apps import App
from google.adk.apps.app import EventsCompactionConfig
from google.adk.models import Gemini
from google.genai import types

from app.callbacks import (
    guardrail_before_model,
    log_tool_intent_and_hitl,
    log_tool_outcome,
    schedule_async_memory_update,
)
from app.tools import (
    ItineraryPlan,
    book_travel_package,
    search_synthetic_flights,
    search_synthetic_hotels,
)

_RETRY = types.HttpRetryOptions(attempts=3)

# Fast model (Flash) for structured search & lookup tasks.
research_agent = LlmAgent(
    name="research_agent",
    model=Gemini(model="gemini-2.5-flash", retry_options=_RETRY),
    description="Searches synthetic flights and hotels matching dates and budget.",
    instruction=(
        "You are a fast travel researcher. Use search_synthetic_flights and "
        "search_synthetic_hotels to gather options. Never invent flight or hotel IDs."
    ),
    tools=[search_synthetic_flights, search_synthetic_hotels],
    before_tool_callback=log_tool_intent_and_hitl,
    after_tool_callback=log_tool_outcome,
)

# Reasoning model (Pro) for budget verification and itinerary synthesis.
planner_agent = LlmAgent(
    name="planner_agent",
    model=Gemini(model="gemini-2.5-pro", retry_options=_RETRY),
    description="Synthesizes a budget-checked itinerary from research results.",
    instruction=(
        "You are a senior travel planner. Combine researched flight and hotel options "
        "into a concise itinerary, verify total cost against the user's budget, and "
        "output a structured ItineraryPlan."
    ),
    output_schema=ItineraryPlan,
)

# Fast model (Flash) for gated booking execution.
booking_agent = LlmAgent(
    name="booking_agent",
    model=Gemini(model="gemini-2.5-flash", retry_options=_RETRY),
    description="Executes travel package bookings after explicit human confirmation.",
    instruction=(
        "You handle final bookings. Never call book_travel_package with "
        "user_confirmed=True unless the user has explicitly confirmed the exact price and IDs."
    ),
    tools=[book_travel_package],
    before_tool_callback=log_tool_intent_and_hitl,
    after_tool_callback=log_tool_outcome,
)

# Coordinator agent with constitutional system instructions.
root_agent = LlmAgent(
    name="travel_concierge_coordinator",
    model=Gemini(model="gemini-2.5-pro", retry_options=_RETRY),
    instruction=(
        "CONSTITUTION & CONSTRAINTS:\n"
        "1. You are the Travel & Budget Concierge for synthetic trip planning.\n"
        "2. Delegate flight/hotel lookups to research_agent, itinerary synthesis to "
        "planner_agent, and confirmed bookings to booking_agent.\n"
        "3. Never fabricate prices, confirmation codes, or tool results.\n"
        "4. Always ask for explicit human confirmation before any booking action.\n"
        "5. Never echo raw PII (SSNs, credit cards, passport numbers) in responses."
    ),
    sub_agents=[research_agent, planner_agent, booking_agent],
    before_model_callback=guardrail_before_model,
    after_agent_callback=schedule_async_memory_update,
)

# App with event history compaction to prevent context bloat across long conversations.
app = App(
    name="travel_concierge_app",
    root_agent=root_agent,
    events_compaction_config=EventsCompactionConfig(
        compaction_interval=5,
        overlap_size=1,
    ),
)
