"""Runner entrypoint wiring persistent DatabaseSessionService and OpenTelemetry."""

from __future__ import annotations

import asyncio
import os

from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from app.agent import app
from app.telemetry import get_logger, init_tracer

logger = get_logger("travel_concierge.runner")
tracer = init_tracer()

DEFAULT_SESSION_DB_URL = os.getenv("SESSION_DB_URL", "sqlite:///./travel_concierge_sessions.db")


def create_runner(db_url: str = DEFAULT_SESSION_DB_URL) -> Runner:
    """Create an ADK Runner backed by a persistent DatabaseSessionService."""
    session_service = DatabaseSessionService(db_url=db_url)
    return Runner(app=app, session_service=session_service)


async def run_once(user_id: str, session_id: str, prompt: str) -> str:
    """Execute a single user turn with distributed tracing and persistent session state."""
    runner = create_runner()
    with tracer.start_as_current_span("agent.run_once") as span:
        span.set_attribute("user.id", user_id)
        span.set_attribute("session.id", session_id)
        content = types.Content(role="user", parts=[types.Part.from_text(text=prompt)])
        final_text = ""
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session_id,
            new_message=content,
        ):
            if event.is_final_response() and event.content and event.content.parts:
                final_text = event.content.parts[0].text or ""
        logger.info(
            "Turn completed",
            extra={"structured_data": {"user_id": user_id, "session_id": session_id}},
        )
        return final_text


if __name__ == "__main__":
    reply = asyncio.run(
        run_once(
            user_id="demo-user",
            session_id="demo-session-1",
            prompt="Find flights from SFO to NYC from 2026-06-01 to 2026-06-05 under $500.",
        )
    )
    logger.info("Runner output", extra={"structured_data": {"reply": reply}})
