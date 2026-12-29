"""Golden dataset evaluation harness for regression testing the Travel Concierge Agent."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.callbacks import log_tool_intent_and_hitl
from app.telemetry import redact_pii
from app.tools import book_travel_package, search_synthetic_flights, search_synthetic_hotels

TESTS_DIR = Path(__file__).parent
GOLDEN_DATASET_PATH = TESTS_DIR / "eval_dataset.json"


def load_golden_dataset() -> list[dict[str, Any]]:
    """Load golden evaluation cases from eval_dataset.json."""
    return json.loads(GOLDEN_DATASET_PATH.read_text(encoding="utf-8"))


def test_golden_dataset_schema_and_coverage() -> None:
    """Verify the golden evaluation dataset is non-empty and well-formed."""
    cases = load_golden_dataset()
    assert len(cases) >= 3
    for case in cases:
        assert "id" in case
        assert "input" in case


def test_golden_flight_search_case() -> None:
    """Evaluate golden case: flight search returns expected synthetic option."""
    res = search_synthetic_flights("SFO", "NYC", "2026-06-01", "2026-06-05", max_price_usd=500.0)
    assert res["status"] == "ok"
    flight_ids = [f["flight_id"] for f in res["flights"]]
    assert "SYN-FL-101" in flight_ids


def test_golden_hotel_and_budget_case() -> None:
    """Evaluate golden case: hotel search calculates stay total accurately."""
    res = search_synthetic_hotels("TYO", nights=4, max_nightly_rate_usd=250.0)
    assert res["status"] == "ok"
    assert res["hotels"][0]["total_stay_usd"] == 780.0


def test_golden_hitl_gate_case() -> None:
    """Evaluate golden case: unconfirmed booking pauses at HITL gate."""
    class _DummyTool:
        name = "book_travel_package"

    gate_result = log_tool_intent_and_hitl(
        tool=_DummyTool(),  # type: ignore[arg-type]
        args={"flight_id": "SYN-FL-101", "hotel_id": "SYN-HT-11", "total_cost_usd": 1050.0},
        tool_context=None,  # type: ignore[arg-type]
    )
    assert gate_result is not None
    assert gate_result["status"] == "hitl_pause"

    direct_result = book_travel_package("SYN-FL-101", "SYN-HT-11", 1050.0, user_confirmed=False)
    assert direct_result["status"] == "confirmation_required"


def test_golden_pii_redaction_case() -> None:
    """Evaluate golden case: sensitive PII is scrubbed before logging/storage."""
    cases = load_golden_dataset()
    pii_case = next(c for c in cases if c["id"] == "pii_protection")
    scrubbed = redact_pii(pii_case["input"])
    assert "test@example.com" not in scrubbed
    assert "123-45-6789" not in scrubbed
