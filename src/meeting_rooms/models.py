"""Domain data without business validation."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

class BookingStatus(StrEnum):
    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"

@dataclass(frozen=True, slots=True)
class Room:
    room_id: str
    name: str

@dataclass(frozen=True, slots=True)
class Booking:
    booking_id: str
    room_id: str
    user_id: str
    start_time: datetime
    end_time: datetime
    status: BookingStatus
