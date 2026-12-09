"""Ownership, cancellation and overlap rules for booking operations.

Creation interval, duration and working hours await the Unit test stage.
"""

from datetime import UTC, datetime, tzinfo

from meeting_rooms.errors import BookingError, ErrorCode
from meeting_rooms.models import Booking, BookingStatus


def validate_time_interval(start_time: datetime, end_time: datetime) -> None:
    """Require start < end; otherwise INVALID_TIME_INTERVAL."""
    raise NotImplementedError("validate_time_interval")


def validate_booking_duration(start_time: datetime, end_time: datetime) -> None:
    """Require inclusive 30-120 minutes; otherwise INVALID_BOOKING_DURATION."""
    raise NotImplementedError("validate_booking_duration")


def validate_working_hours(
    start_time: datetime, end_time: datetime, *, timezone: tzinfo
) -> None:
    """Require one local day within 08:00-20:00; otherwise OUTSIDE_WORKING_HOURS."""
    raise NotImplementedError("validate_working_hours")


def validate_booking_owner(booking: Booking, user_id: str) -> None:
    """Require matching owner; otherwise FORBIDDEN."""
    if booking.user_id != user_id:
        raise BookingError(ErrorCode.FORBIDDEN)


def validate_cancellation(booking: Booking, user_id: str, *, now: datetime) -> None:
    """Require owner, ACTIVE and now < start, in that order."""
    validate_booking_owner(booking, user_id)
    if booking.status != BookingStatus.ACTIVE:
        raise BookingError(ErrorCode.BOOKING_NOT_ACTIVE)
    if now.astimezone(UTC) >= booking.start_time.astimezone(UTC):
        raise BookingError(ErrorCode.BOOKING_ALREADY_STARTED)


def intervals_overlap(
    first_start: datetime, first_end: datetime,
    second_start: datetime, second_end: datetime,
) -> bool:
    """Compare half-open intervals [start, end); touching endpoints are allowed."""
    return (
        first_start.astimezone(UTC) < second_end.astimezone(UTC)
        and second_start.astimezone(UTC) < first_end.astimezone(UTC)
    )
