"""Booking operations with replaceable storage, clock and notifications.

Creation time validators are added at the Unit stage.
"""

from dataclasses import replace
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

from meeting_rooms.errors import BookingError, ErrorCode
from meeting_rooms.models import Booking, BookingStatus
from meeting_rooms.notifications import serialize_booking_notification
from meeting_rooms.ports import BookingRepository, Clock, IdFactory, NotificationService
from meeting_rooms.rules import intervals_overlap, validate_cancellation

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
        """Save ACTIVE without conflicts, then notify after the transaction commits."""
        with self.repository.transaction():
            if self.repository.get_room(room_id) is None:
                raise BookingError(ErrorCode.ROOM_NOT_FOUND)

        Reject conflicting ACTIVE intervals in this room.
        Permit touching intervals and reuse of CANCELLED intervals.
        Rejection must not change storage or call notifications.
        """
        with self.repository.transaction():
            if self.repository.get_room(room_id) is None:
                raise BookingError(ErrorCode.ROOM_NOT_FOUND)

            for existing in self.repository.list_room_bookings(room_id):
                if existing.status == BookingStatus.ACTIVE and intervals_overlap(
                    start_time, end_time, existing.start_time, existing.end_time
                ):
                    raise BookingError(ErrorCode.BOOKING_CONFLICT)

            booking = Booking(
                booking_id=self.id_factory(),
                room_id=room_id,
                user_id=user_id,
                start_time=start_time,
                end_time=end_time,
                status=BookingStatus.ACTIVE,
            )
            self.repository.add_booking(booking)

        self.notifications.send_booking_created(serialize_booking_notification(booking))
        return booking

    def get_booking(self, booking_id: str) -> Booking:
        """Return a stored booking, including CANCELLED, or NOT_FOUND."""
        booking = self.repository.get_booking(booking_id)
        if booking is None:
            raise BookingError(ErrorCode.NOT_FOUND)
        return booking

    def list_room_bookings(self, room_id: str) -> list[Booking]:
        """Return all room records; [] if empty, ROOM_NOT_FOUND if room is absent."""
        if self.repository.get_room(room_id) is None:
            raise BookingError(ErrorCode.ROOM_NOT_FOUND)
        return self.repository.list_room_bookings(room_id)

    def cancel_booking(self, booking_id: str, user_id: str) -> Booking:
        """Validate owner, ACTIVE and clock.now() < start; persist CANCELLED.

        Preserve ID and other fields. Do not delete the record or notify.
        """
        with self.repository.transaction():
            booking = self.get_booking(booking_id)
            validate_cancellation(booking, user_id, now=self.clock.now())
            cancelled = replace(booking, status=BookingStatus.CANCELLED)
            self.repository.update_booking(cancelled)
        return cancelled
