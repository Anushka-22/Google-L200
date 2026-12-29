"""Persistent session storage and async preference memory consolidation."""

from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any

from app.telemetry import get_logger, redact_payload

logger = get_logger("travel_concierge.memory")

DEFAULT_DB_PATH = Path("travel_concierge_state.db")


class PersistentPreferenceStore:
    """SQLite-backed store for cross-turn user preferences and session state."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path
        self._init_schema()

    def _init_schema(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS user_preferences (
                    user_id TEXT PRIMARY KEY,
                    preferences_json TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.commit()

    def get_preferences(self, user_id: str) -> dict[str, Any]:
        """Retrieve stored travel preferences for a user."""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT preferences_json FROM user_preferences WHERE user_id = ?",
                (user_id,),
            ).fetchone()
        return json.loads(row[0]) if row else {}

    def save_preferences(self, user_id: str, preferences: dict[str, Any]) -> None:
        """Persist PII-redacted travel preferences for a user."""
        clean_prefs = redact_payload(preferences)
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO user_preferences (user_id, preferences_json)
                VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET
                    preferences_json = excluded.preferences_json,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, json.dumps(clean_prefs)),
            )
            conn.commit()


async def consolidate_memory_async(
    store: PersistentPreferenceStore,
    user_id: str,
    new_preferences: dict[str, Any],
) -> None:
    """Merge and persist user preferences asynchronously without blocking agent turns."""
    await asyncio.sleep(0)  # Yield control to keep the main event loop responsive.
    existing = store.get_preferences(user_id)
    merged = {**existing, **redact_payload(new_preferences)}
    store.save_preferences(user_id, merged)
    logger.info(
        "Async memory consolidation completed",
        extra={"structured_data": {"user_id": user_id, "keys": list(merged.keys())}},
    )
