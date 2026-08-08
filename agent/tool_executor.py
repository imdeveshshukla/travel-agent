"""
Tool Executor — Dispatches tool calls to the appropriate handler.
Uses the database layer directly (no HTTP calls needed for CLI mode).
"""

import json
from typing import Any

from api.database import get_database
from agent.knowledge import KnowledgeBase


class ToolExecutor:
    """Registry and executor for all agent tools."""

    def __init__(self):
        self.db = get_database()
        self._knowledge_base: KnowledgeBase | None = None

        # Map tool names to handler methods
        self._handlers = {
            "search_trips": self._search_trips,
            "get_trip": self._get_trip,
            "search_bookings": self._search_bookings,
            "get_booking": self._get_booking,
            "get_customer": self._get_customer,
            "search_knowledge": self._search_knowledge,
            "create_booking": self._create_booking,
            "cancel_booking": self._cancel_booking,
        }

    @property
    def knowledge_base(self) -> KnowledgeBase:
        """Lazy-load the knowledge base (avoids startup delay if not needed)."""
        if self._knowledge_base is None:
            self._knowledge_base = KnowledgeBase()
        return self._knowledge_base

    def execute(self, tool_name: str, arguments: dict) -> dict:
        """
        Execute a tool by name with the given arguments.

        Args:
            tool_name: Name of the tool to execute.
            arguments: Dictionary of arguments for the tool.

        Returns:
            dict: The tool result.
        """
        handler = self._handlers.get(tool_name)
        if not handler:
            return {"error": f"Unknown tool: {tool_name}"}

        try:
            return handler(**arguments)
        except Exception as e:
            return {"error": f"Tool execution failed: {str(e)}"}

    # ── Tool Handlers ───────────────────────────────────────

    def _search_trips(
        self,
        origin: str = "",
        destination: str = "",
        date: str = "",
    ) -> dict:
        """Search for available trips."""
        results = self.db.search_trips(
            origin=origin or None,
            destination=destination or None,
            date=date or None,
        )

        if not results:
            return {
                "trips": [],
                "count": 0,
                "message": "No trips found matching your criteria.",
            }

        # Return a clean summary for the LLM
        trips_summary = []
        for t in results:
            trips_summary.append({
                "id": t["id"],
                "operator": t["operator"],
                "origin": t["origin"],
                "destination": t["destination"],
                "date": t["date"],
                "departure": t["departure"],
                "arrival": t["arrival"],
                "duration": t["duration"],
                "price": f"₹{t['price']}",
                "available_seats": t["available_seats"],
                "bus_type": t["bus_type"],
            })

        return {"trips": trips_summary, "count": len(trips_summary)}

    def _get_trip(self, trip_id: str = "") -> dict:
        """Get details for a specific trip."""
        trip = self.db.get_trip(trip_id)
        if not trip:
            return {"error": f"Trip '{trip_id}' not found."}
        return trip

    def _search_bookings(
        self,
        customer_id: str = "",
        trip_id: str = "",
        status: str = "",
        booking_id: str = "",
    ) -> dict:
        """Search for bookings."""
        results = self.db.search_bookings(
            customer_id=customer_id or None,
            trip_id=trip_id or None,
            status=status or None,
            booking_id=booking_id or None,
        )

        if not results:
            return {
                "bookings": [],
                "count": 0,
                "message": "No bookings found matching your criteria.",
            }

        return {"bookings": results, "count": len(results)}

    def _get_booking(self, booking_id: str = "") -> dict:
        """Get details for a specific booking."""
        booking = self.db.get_booking(booking_id)
        if not booking:
            return {"error": f"Booking '{booking_id}' not found."}
        return booking

    def _get_customer(self, customer_id: str = "") -> dict:
        """Get customer information."""
        customer = self.db.get_customer(customer_id)
        if not customer:
            return {"error": f"Customer '{customer_id}' not found."}
        return customer

    def _search_knowledge(self, query: str = "") -> dict:
        """Search the knowledge base for policy information."""
        if not query:
            return {"error": "A search query is required."}

        results = self.knowledge_base.search(query)

        if not results:
            return {
                "results": [],
                "message": "No relevant policy information found.",
            }

        return {
            "results": results,
            "count": len(results),
        }

    def _create_booking(
        self,
        trip_id: str = "",
        customer_id: str = "",
        seats: int = 1,
        special_requests: str = "",
    ) -> dict:
        """Create a new booking."""
        return self.db.create_booking(
            trip_id=trip_id,
            customer_id=customer_id,
            seats=int(seats),
            special_requests=special_requests,
        )

    def _cancel_booking(
        self,
        booking_id: str = "",
        reason: str = "",
    ) -> dict:
        """Cancel an existing booking."""
        return self.db.cancel_booking(
            booking_id=booking_id,
            reason=reason,
        )
