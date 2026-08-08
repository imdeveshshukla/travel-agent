"""
Travel Agent Tool Definitions
Provider-agnostic tool schemas using standard JSON Schema format.
Each LLM adapter converts these to its native format.
"""

# ── Tool Metadata ───────────────────────────────────────────
# Tools that modify data require human approval
TOOLS_REQUIRING_APPROVAL = {"create_booking", "cancel_booking"}


# ── Tool Definitions (Universal JSON Schema) ───────────────

TOOL_DEFINITIONS = [
    {
        "name": "search_trips",
        "description": (
            "Search for available bus trips between two cities. "
            "Can filter by origin, destination, and travel date. "
            "Returns a list of matching trips with schedules, prices, and availability."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "origin": {
                    "type": "string",
                    "description": "Departure city (e.g., 'Mumbai', 'Delhi', 'Bangalore')",
                },
                "destination": {
                    "type": "string",
                    "description": "Arrival city (e.g., 'Goa', 'Jaipur', 'Mysore')",
                },
                "date": {
                    "type": "string",
                    "description": "Travel date in YYYY-MM-DD format (e.g., '2026-08-10')",
                },
            },
            "required": ["origin", "destination"],
        },
    },
    {
        "name": "get_trip",
        "description": (
            "Get detailed information about a specific trip by its trip ID. "
            "Returns full trip details including operator, schedule, price, "
            "available seats, bus type, and amenities."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "trip_id": {
                    "type": "string",
                    "description": "The unique trip identifier (e.g., 'TRIP001')",
                },
            },
            "required": ["trip_id"],
        },
    },
    {
        "name": "search_bookings",
        "description": (
            "Search for bookings. Can filter by customer ID, trip ID, or booking status. "
            "Returns a list of matching bookings with their details."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Customer ID to search bookings for (e.g., 'CUST001')",
                },
                "trip_id": {
                    "type": "string",
                    "description": "Trip ID to find bookings on (e.g., 'TRIP001')",
                },
                "status": {
                    "type": "string",
                    "description": "Booking status filter: 'confirmed', 'cancelled', or 'pending'",
                },
                "booking_id": {
                    "type": "string",
                    "description": "Search by booking ID (e.g., 'BKG001')",
                },
            },
            "required": [],
        },
    },
    {
        "name": "get_booking",
        "description": (
            "Get full details of a specific booking by booking ID. "
            "Returns booking status, trip info, passenger details, and payment info."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "booking_id": {
                    "type": "string",
                    "description": "The unique booking identifier (e.g., 'BKG001')",
                },
            },
            "required": ["booking_id"],
        },
    },
    {
        "name": "get_customer",
        "description": (
            "Look up a customer by their customer ID. "
            "Returns customer name, contact info, and preferences."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "The unique customer identifier (e.g., 'CUST001')",
                },
            },
            "required": ["customer_id"],
        },
    },
    {
        "name": "search_knowledge",
        "description": (
            "Search the company knowledge base for policy information. "
            "Use this for questions about refund policy, cancellation rules, "
            "luggage allowance, travel rules, boarding requirements, etc. "
            "Returns relevant policy excerpts."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query describing what policy information is needed",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "create_booking",
        "description": (
            "Create a new booking for a trip. REQUIRES USER CONFIRMATION before execution. "
            "Provide the trip ID, customer ID, number of seats, and any special requests."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "trip_id": {
                    "type": "string",
                    "description": "The trip to book (e.g., 'TRIP001')",
                },
                "customer_id": {
                    "type": "string",
                    "description": "The customer making the booking (e.g., 'CUST001')",
                },
                "seats": {
                    "type": "integer",
                    "description": "Number of seats to book",
                },
                "special_requests": {
                    "type": "string",
                    "description": "Any special requests (e.g., 'window seat', 'extra blanket')",
                },
            },
            "required": ["trip_id", "customer_id", "seats"],
        },
    },
    {
        "name": "cancel_booking",
        "description": (
            "Cancel an existing booking. REQUIRES USER CONFIRMATION before execution. "
            "Provide the booking ID to cancel."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "booking_id": {
                    "type": "string",
                    "description": "The booking to cancel (e.g., 'BKG001')",
                },
                "reason": {
                    "type": "string",
                    "description": "Reason for cancellation",
                },
            },
            "required": ["booking_id"],
        },
    },
]
