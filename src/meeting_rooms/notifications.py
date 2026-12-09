"""Booking-created payload serialization and the replaceable delivery boundary."""

from meeting_rooms.models import Booking
from meeting_rooms.ports import BookingCreatedPayload


def serialize_booking_notification(booking: Booking) -> BookingCreatedPayload:
    """Map the booking to the five agreed camelCase fields."""
    return {
        "userId": booking.user_id,
        "bookingId": booking.booking_id,
        "roomId": booking.room_id,
        "startTime": booking.start_time.isoformat(),
        "endTime": booking.end_time.isoformat(),
    }


class UnconfiguredNotificationService:
    def send_booking_created(self, payload: BookingCreatedPayload) -> None:
        raise NotImplementedError("Inject a NotificationService adapter")
