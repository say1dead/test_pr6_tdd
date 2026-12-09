"""Public booking operations. All four are intentionally unimplemented."""

from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from meeting_rooms.models import Booking
from meeting_rooms.ports import BookingRepository, Clock, IdFactory, NotificationService

def new_booking_id() -> str:
    return str(uuid4())

class BookingService:
    def __init__(
        self,
        repository: BookingRepository,
        notifications: NotificationService,
        clock: Clock,
        *,
        id_factory: IdFactory = new_booking_id,
        booking_timezone: str = "Europe/Moscow",
    ) -> None:
        self.repository = repository
        self.notifications = notifications
        self.clock = clock
        self.id_factory = id_factory
        self.timezone = ZoneInfo(booking_timezone)

    def create_booking(
        self, room_id: str, user_id: str, start_time: datetime, end_time: datetime
    ) -> Booking:
        """Validate, persist ACTIVE, then request one notification.

        Reject conflicting ACTIVE intervals in this room.
        Permit touching intervals and reuse of CANCELLED intervals.
        Rejection must not change storage or call notifications.
        """
        raise NotImplementedError("create_booking")

    def get_booking(self, booking_id: str) -> Booking:
        """Return any saved status, or raise BookingError(NOT_FOUND)."""
        raise NotImplementedError("get_booking")

    def list_room_bookings(self, room_id: str) -> list[Booking]:
        """Return all room records; [] if empty, ROOM_NOT_FOUND if room is absent."""
        raise NotImplementedError("list_room_bookings")

    def cancel_booking(self, booking_id: str, user_id: str) -> Booking:
        """Validate owner, ACTIVE and clock.now() < start; persist CANCELLED.

        Preserve ID and other fields. Do not delete the record or notify.
        """
        raise NotImplementedError("cancel_booking")
