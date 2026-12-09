"""Replaceable dependency interfaces."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import datetime
from typing import Protocol, TypedDict

from meeting_rooms.models import Booking, Room

class BookingCreatedPayload(TypedDict):
    userId: str
    bookingId: str
    roomId: str
    startTime: str
    endTime: str

class Clock(Protocol):
    def now(self) -> datetime:
        """Return an aware datetime."""
        ...

IdFactory = Callable[[], str]

class NotificationService(Protocol):
    def send_booking_created(self, payload: BookingCreatedPayload) -> None:
        """Request one notification after successful creation."""
        ...

class BookingRepository(Protocol):
    def transaction(self) -> AbstractContextManager[None]:
        """Atomic read/check/write boundary; rollback on failure."""
        ...

    def add_room(self, room: Room) -> None: ...

    def get_room(self, room_id: str) -> Room | None: ...

    def add_booking(self, booking: Booking) -> None: ...

    def get_booking(self, booking_id: str) -> Booking | None: ...

    def list_room_bookings(self, room_id: str) -> list[Booking]:
        """Include ACTIVE and CANCELLED for this room."""
        ...

    def update_booking(self, booking: Booking) -> None: ...
