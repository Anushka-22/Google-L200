"""Unit tests for synthetic travel tools, guided errors, HITL gating, and PII redaction."""

from __future__ import annotations

from pathlib import Path

from app.memory import PersistentPreferenceStore
from app.telemetry import redact_pii
from app.tools import (
    book_travel_package,
    search_synthetic_flights,
    search_synthetic_hotels,
)


def test_search_synthetic_flights_success() -> None:
    res = search_synthetic_flights("SFO", "NYC", "2026-06-01", "2026-06-05", max_price_usd=600.0)
    assert res["status"] == "ok"
    assert len(res["flights"]) == 2


def test_search_synthetic_flights_guided_error_on_dates() -> None:
    res = search_synthetic_flights("SFO", "NYC", "2026-06-05", "2026-06-01")
    assert res["status"] == "error"
    assert "Return date must be strictly after departure date" in res["message"]


def test_search_synthetic_hotels_success() -> None:
    res = search_synthetic_hotels("NYC", nights=3, max_nightly_rate_usd=250.0)
    assert res["status"] == "ok"
    assert res["hotels"][0]["total_stay_usd"] == 630.0


def test_book_travel_package_requires_confirmation() -> None:
    res = book_travel_package("SYN-FL-101", "SYN-HT-11", 1050.0, user_confirmed=False)
    assert res["status"] == "confirmation_required"


def test_book_travel_package_confirmed() -> None:
    res = book_travel_package("SYN-FL-101", "SYN-HT-11", 1050.0, user_confirmed=True)
    assert res["status"] == "booked"
    assert res["confirmation_code"].startswith("SYN-CONF-")


def test_pii_redaction() -> None:
    raw = "User alice@example.com SSN 123-45-6789 card 4111-2222-3333-4444"
    scrubbed = redact_pii(raw)
    assert "alice@example.com" not in scrubbed
    assert "123-45-6789" not in scrubbed
    assert "4111-2222-3333-4444" not in scrubbed


def test_persistent_preference_store(tmp_path: Path) -> None:
    store = PersistentPreferenceStore(db_path=tmp_path / "test_prefs.db")
    store.save_preferences("u1", {"preferred_destination": "NYC", "email": "alice@example.com"})
    loaded = store.get_preferences("u1")
    assert loaded["preferred_destination"] == "NYC"
    assert loaded["email"] == "[REDACTED_EMAIL]"
