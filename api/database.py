"""
JSON-file-backed data layer for the Travel API.
Loads data from JSON files and provides query functions.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from agent.config import TRIPS_FILE, BOOKINGS_FILE, CUSTOMERS_FILE


class TravelDatabase:
    """In-memory database backed by JSON files."""

    def __init__(self):
        self.trips: list[dict] = []
        self.bookings: list[dict] = []
        self.customers: list[dict] = []
        self._load_data()

    def _load_data(self):
        """Load all JSON data files."""
        self.trips = self._load_json(TRIPS_FILE)
        self.bookings = self._load_json(BOOKINGS_FILE)
        self.customers = self._load_json(CUSTOMERS_FILE)

    def _load_json(self, path: Path) -> list[dict]:
        """Load a JSON file, returning empty list if not found."""
        if path.exists():
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def _save_json(self, path: Path, data: list[dict]):
        """Write data back to a JSON file."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    # ── Trips ───────────────────────────────────────────────

    def search_trips(
        self,
        origin: Optional[str] = None,
        destination: Optional[str] = None,
        date: Optional[str] = None,
    ) -> list[dict]:
        """Search trips with optional filters (case-insensitive)."""
        results = self.trips

        if origin:
            results = [
                t for t in results
                if t["origin"].lower() == origin.lower()
            ]
        if destination:
            results = [
                t for t in results
                if t["destination"].lower() == destination.lower()
            ]
        if date:
            results = [t for t in results if t["date"] == date]

        return results

    def get_trip(self, trip_id: str) -> Optional[dict]:
        """Get a single trip by ID (case-insensitive)."""
        for t in self.trips:
            if t["id"].upper() == trip_id.upper():
                return t
        return None

    # ── Bookings ────────────────────────────────────────────

    def search_bookings(
        self,
        customer_id: Optional[str] = None,
        trip_id: Optional[str] = None,
        status: Optional[str] = None,
        booking_id: Optional[str] = None,
    ) -> list[dict]:
        """Search bookings with optional filters."""
        results = self.bookings

        if booking_id:
            results = [
                b for b in results
                if b["id"].upper() == booking_id.upper()
            ]
        if customer_id:
            results = [
                b for b in results
                if b["customer_id"].upper() == customer_id.upper()
            ]
        if trip_id:
            results = [
                b for b in results
                if b["trip_id"].upper() == trip_id.upper()
            ]
        if status:
            results = [
                b for b in results
                if b["status"].lower() == status.lower()
            ]

        return results

    def get_booking(self, booking_id: str) -> Optional[dict]:
        """Get a single booking by ID."""
        for b in self.bookings:
            if b["id"].upper() == booking_id.upper():
                return b
        return None

    # ── Customers ───────────────────────────────────────────

    def get_customer(self, customer_id: str) -> Optional[dict]:
        """Get a single customer by ID."""
        for c in self.customers:
            if c["id"].upper() == customer_id.upper():
                return c
        return None

    # ── Write Operations ────────────────────────────────────

    def create_booking(
        self,
        trip_id: str,
        customer_id: str,
        seats: int,
        special_requests: str = "",
    ) -> dict:
        """Create a new booking. Returns the created booking."""
        trip = self.get_trip(trip_id)
        if not trip:
            return {"error": f"Trip {trip_id} not found"}

        if trip["available_seats"] < seats:
            return {
                "error": (
                    f"Not enough seats. Requested: {seats}, "
                    f"Available: {trip['available_seats']}"
                )
            }

        customer = self.get_customer(customer_id)
        if not customer:
            return {"error": f"Customer {customer_id} not found"}

        # Generate seat assignments
        seat_labels = [
            f"{chr(65 + (i // 4))}{(i % 4) + 1}"
            for i in range(seats)
        ]

        booking_id = f"BKG{str(uuid.uuid4().int)[:3].zfill(3)}"

        new_booking = {
            "id": booking_id,
            "trip_id": trip_id.upper(),
            "customer_id": customer_id.upper(),
            "status": "confirmed",
            "seats": seat_labels,
            "passenger_count": seats,
            "booking_date": datetime.now().strftime("%Y-%m-%d"),
            "total_amount": trip["price"] * seats,
            "payment_status": "paid",
            "payment_method": "UPI",
            "contact_email": customer["email"],
            "special_requests": special_requests,
        }

        # Update available seats
        trip["available_seats"] -= seats

        self.bookings.append(new_booking)
        self._save_json(BOOKINGS_FILE, self.bookings)
        self._save_json(TRIPS_FILE, self.trips)

        return new_booking

    def cancel_booking(self, booking_id: str, reason: str = "") -> dict:
        """Cancel an existing booking. Returns the updated booking."""
        booking = self.get_booking(booking_id)
        if not booking:
            return {"error": f"Booking {booking_id} not found"}

        if booking["status"] == "cancelled":
            return {"error": f"Booking {booking_id} is already cancelled"}

        # Update booking status
        booking["status"] = "cancelled"
        booking["payment_status"] = "refunded"

        # Restore available seats
        trip = self.get_trip(booking["trip_id"])
        if trip:
            trip["available_seats"] += booking["passenger_count"]

        self._save_json(BOOKINGS_FILE, self.bookings)
        self._save_json(TRIPS_FILE, self.trips)

        return {
            "booking_id": booking_id,
            "status": "cancelled",
            "refund_amount": booking["total_amount"],
            "message": f"Booking {booking_id} has been cancelled. Refund of ₹{booking['total_amount']} will be processed.",
        }


# ── Singleton ───────────────────────────────────────────────
_db_instance = None

def get_database() -> TravelDatabase:
    """Get the singleton database instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = TravelDatabase()
    return _db_instance
