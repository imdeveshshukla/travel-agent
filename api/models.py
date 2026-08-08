"""
Pydantic models for the Travel API.
"""

from pydantic import BaseModel
from typing import Optional


class Trip(BaseModel):
    id: str
    operator: str
    origin: str
    destination: str
    date: str
    departure: str
    arrival: str
    duration: str
    price: int
    currency: str
    available_seats: int
    total_seats: int
    bus_type: str
    amenities: list[str]


class Booking(BaseModel):
    id: str
    trip_id: str
    customer_id: str
    status: str                     # confirmed, cancelled, pending
    seats: list[str]
    passenger_count: int
    booking_date: str
    total_amount: int
    payment_status: str             # paid, refunded, pending
    payment_method: str
    contact_email: str
    special_requests: str


class Customer(BaseModel):
    id: str
    name: str
    email: str
    phone: str
    preferred_origin: str
    seat_preference: str
    created_at: str


class TripSearchParams(BaseModel):
    origin: Optional[str] = None
    destination: Optional[str] = None
    date: Optional[str] = None


class BookingSearchParams(BaseModel):
    customer_id: Optional[str] = None
    trip_id: Optional[str] = None
    status: Optional[str] = None
    booking_id: Optional[str] = None
