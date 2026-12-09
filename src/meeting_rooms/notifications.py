"""Notification boundary. No serialization or delivery is implemented."""

from meeting_rooms.models import Booking
from meeting_rooms.ports import BookingCreatedPayload

def serialize_booking_notification(booking: Booking) -> BookingCreatedPayload:
    """Map the booking to the five agreed camelCase fields."""
    raise NotImplementedError("serialize_booking_notification")

class UnconfiguredNotificationService:
    def send_booking_created(self, payload: BookingCreatedPayload) -> None:
        raise NotImplementedError("Inject a NotificationService adapter")
