"""
FastAPI Travel API Server
REST endpoints wrapping the database layer.
"""

from fastapi import FastAPI, HTTPException, Query
from typing import Optional

from api.database import get_database
from api.models import TripSearchParams, BookingSearchParams

app = FastAPI(
    title="TravelWay India API",
    description="Internal API for trip, booking, and customer data",
    version="1.0.0",
)


@app.get("/")
def root():
    return {"service": "TravelWay India API", "status": "running"}


# ── Trips ───────────────────────────────────────────────────

@app.get("/trips")
def search_trips(
    origin: Optional[str] = Query(None),
    destination: Optional[str] = Query(None),
    date: Optional[str] = Query(None),
):
    db = get_database()
    results = db.search_trips(origin=origin, destination=destination, date=date)
    return {"trips": results, "count": len(results)}


@app.get("/trips/{trip_id}")
def get_trip(trip_id: str):
    db = get_database()
    trip = db.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail=f"Trip {trip_id} not found")
    return trip


# ── Bookings ────────────────────────────────────────────────

@app.get("/bookings")
def search_bookings(
    customer_id: Optional[str] = Query(None),
    trip_id: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    booking_id: Optional[str] = Query(None),
):
    db = get_database()
    results = db.search_bookings(
        customer_id=customer_id,
        trip_id=trip_id,
        status=status,
        booking_id=booking_id,
    )
    return {"bookings": results, "count": len(results)}


@app.get("/bookings/{booking_id}")
def get_booking(booking_id: str):
    db = get_database()
    booking = db.get_booking(booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail=f"Booking {booking_id} not found")
    return booking


# ── Customers ───────────────────────────────────────────────

@app.get("/customers/{customer_id}")
def get_customer(customer_id: str):
    db = get_database()
    customer = db.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail=f"Customer {customer_id} not found")
    return customer


# ── Write Operations ────────────────────────────────────────

@app.post("/bookings")
def create_booking(
    trip_id: str,
    customer_id: str,
    seats: int = 1,
    special_requests: str = "",
):
    db = get_database()
    result = db.create_booking(trip_id, customer_id, seats, special_requests)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.delete("/bookings/{booking_id}")
def cancel_booking(booking_id: str, reason: str = ""):
    db = get_database()
    result = db.cancel_booking(booking_id, reason)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


# ── Run ─────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    from agent.config import API_HOST, API_PORT

    uvicorn.run(app, host=API_HOST, port=API_PORT)
