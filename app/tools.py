"""Typed synthetic travel tools with strict Pydantic schemas and guided error handling."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class FlightSearchRequest(BaseModel):
    """Validated input schema for searching synthetic flights."""

    origin: str = Field(..., min_length=3, max_length=3, description="3-letter IATA origin code.")
    destination: str = Field(
        ..., min_length=3, max_length=3, description="3-letter IATA destination code."
    )
    departure_date: str = Field(..., description="Departure date in YYYY-MM-DD format.")
    return_date: str = Field(..., description="Return date in YYYY-MM-DD format.")
    max_price_usd: float = Field(default=1500.0, gt=0, description="Maximum round-trip budget.")


class HotelSearchRequest(BaseModel):
    """Validated input schema for searching synthetic hotels."""

    city: str = Field(..., min_length=2, description="Destination city name.")
    nights: int = Field(..., ge=1, le=30, description="Number of nights (1-30).")
    max_nightly_rate_usd: float = Field(default=300.0, gt=0, description="Max nightly rate.")


class BookingRequest(BaseModel):
    """Validated input schema for booking a synthetic travel package."""

    flight_id: str = Field(..., description="Selected synthetic flight identifier.")
    hotel_id: str = Field(..., description="Selected synthetic hotel identifier.")
    total_cost_usd: float = Field(..., gt=0, description="Total estimated package cost in USD.")
    user_confirmed: bool = Field(
        default=False,
        description="Must be True only after explicit human confirmation.",
    )


class ItineraryPlan(BaseModel):
    """Structured output schema for synthesized travel itineraries."""

    destination: str = Field(..., description="Target destination city.")
    summary: str = Field(..., description="Concise day-by-day travel summary.")
    estimated_total_usd: float = Field(..., ge=0, description="Total estimated trip cost.")
    within_budget: bool = Field(..., description="Whether the plan fits the user's budget.")
    status: Literal["draft", "ready_for_confirmation", "booked"] = Field(
        default="ready_for_confirmation"
    )


_SYNTHETIC_FLIGHTS = [
    {"flight_id": "SYN-FL-101", "airline": "CloudAir", "origin": "SFO", "destination": "NYC", "price_usd": 420.0},
    {"flight_id": "SYN-FL-204", "airline": "HorizonJet", "origin": "SFO", "destination": "NYC", "price_usd": 580.0},
    {"flight_id": "SYN-FL-309", "airline": "CloudAir", "origin": "SFO", "destination": "TYO", "price_usd": 980.0},
]

_SYNTHETIC_HOTELS = [
    {"hotel_id": "SYN-HT-11", "name": "Midtown Synthetic Inn", "city": "NYC", "nightly_usd": 210.0},
    {"hotel_id": "SYN-HT-22", "name": "Central Park Suites", "city": "NYC", "nightly_usd": 340.0},
    {"hotel_id": "SYN-HT-33", "name": "Shibuya Mock Hotel", "city": "TYO", "nightly_usd": 195.0},
]


def search_synthetic_flights(
    origin: str,
    destination: str,
    departure_date: str,
    return_date: str,
    max_price_usd: float = 1500.0,
) -> dict:
    """Search synthetic round-trip flights matching route, dates, and budget.

    Args:
        origin: 3-letter IATA origin airport code (e.g., "SFO").
        destination: 3-letter IATA destination airport code (e.g., "NYC").
        departure_date: Departure date in YYYY-MM-DD format.
        return_date: Return date in YYYY-MM-DD format.
        max_price_usd: Maximum allowed round-trip ticket price in USD.

    Returns:
        Dictionary with matching synthetic flight options or guided recovery instructions.
    """
    try:
        req = FlightSearchRequest(
            origin=origin.upper(),
            destination=destination.upper(),
            departure_date=departure_date,
            return_date=return_date,
            max_price_usd=max_price_usd,
        )
        dep = date.fromisoformat(req.departure_date)
        ret = date.fromisoformat(req.return_date)
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Invalid flight search parameters ({exc}). Ask the user for 3-letter IATA codes and valid YYYY-MM-DD dates.",
        }

    if ret <= dep:
        return {
            "status": "error",
            "message": "Return date must be strictly after departure date. Ask the user to provide a later return date.",
        }

    matches = [
        f
        for f in _SYNTHETIC_FLIGHTS
        if f["origin"] == req.origin
        and f["destination"] == req.destination
        and f["price_usd"] <= req.max_price_usd
    ]
    if not matches:
        return {
            "status": "empty",
            "message": f"No synthetic flights found from {req.origin} to {req.destination} under ${req.max_price_usd}. Suggest raising max_price_usd or trying SFO->NYC / SFO->TYO.",
        }
    return {"status": "ok", "flights": matches}


def search_synthetic_hotels(
    city: str,
    nights: int,
    max_nightly_rate_usd: float = 300.0,
) -> dict:
    """Search synthetic hotels in a destination city within a nightly rate cap.

    Args:
        city: Destination city or code (e.g., "NYC", "TYO").
        nights: Number of nights to stay (1-30).
        max_nightly_rate_usd: Maximum nightly room rate in USD.

    Returns:
        Dictionary with matching hotels and total stay cost, or guided recovery advice.
    """
    try:
        req = HotelSearchRequest(
            city=city.strip(),
            nights=nights,
            max_nightly_rate_usd=max_nightly_rate_usd,
        )
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Invalid hotel search parameters ({exc}). Confirm city, nights (1-30), and a positive rate.",
        }

    matches = [
        {**h, "total_stay_usd": round(h["nightly_usd"] * req.nights, 2)}
        for h in _SYNTHETIC_HOTELS
        if h["city"].lower() == req.city.lower() and h["nightly_usd"] <= req.max_nightly_rate_usd
    ]
    if not matches:
        return {
            "status": "empty",
            "message": f"No synthetic hotels found in {req.city} under ${req.max_nightly_rate_usd}/night. Suggest increasing max_nightly_rate_usd.",
        }
    return {"status": "ok", "hotels": matches}


def book_travel_package(
    flight_id: str,
    hotel_id: str,
    total_cost_usd: float,
    user_confirmed: bool = False,
) -> dict:
    """Book a synthetic flight and hotel package after explicit human confirmation.

    Args:
        flight_id: Synthetic flight ID selected from search_synthetic_flights.
        hotel_id: Synthetic hotel ID selected from search_synthetic_hotels.
        total_cost_usd: Combined cost in USD.
        user_confirmed: Must be True only after the user explicitly confirms booking.

    Returns:
        Booking confirmation payload or a confirmation-required prompt.
    """
    try:
        req = BookingRequest(
            flight_id=flight_id,
            hotel_id=hotel_id,
            total_cost_usd=total_cost_usd,
            user_confirmed=user_confirmed,
        )
    except Exception as exc:
        return {
            "status": "error",
            "message": f"Invalid booking request ({exc}). Verify flight_id, hotel_id, and total_cost_usd.",
        }

    if not req.user_confirmed:
        return {
            "status": "confirmation_required",
            "message": (
                f"HUMAN CONFIRMATION REQUIRED: Ask the user to explicitly confirm booking "
                f"flight {req.flight_id} + hotel {req.hotel_id} for ${req.total_cost_usd:.2f} "
                f"before calling book_travel_package with user_confirmed=True."
            ),
        }

    return {
        "status": "booked",
        "confirmation_code": f"SYN-CONF-{req.flight_id[-3:]}-{req.hotel_id[-2:]}",
        "flight_id": req.flight_id,
        "hotel_id": req.hotel_id,
        "total_cost_usd": req.total_cost_usd,
    }
