"""Time and ownership rules; cancellation and overlap await their tests."""

from datetime import datetime, time, timedelta, timezone as datetime_timezone, tzinfo

from meeting_rooms.errors import BookingError, ErrorCode
from meeting_rooms.models import Booking

def validate_time_interval(start_time: datetime, end_time: datetime) -> None:
    """Require start < end; otherwise INVALID_TIME_INTERVAL."""
    if start_time.astimezone(datetime_timezone.utc) >= end_time.astimezone(
        datetime_timezone.utc
    ):
        raise BookingError(ErrorCode.INVALID_TIME_INTERVAL)

def validate_booking_duration(start_time: datetime, end_time: datetime) -> None:
    """Require inclusive 30-120 minutes; otherwise INVALID_BOOKING_DURATION."""
    duration = end_time.astimezone(datetime_timezone.utc) - start_time.astimezone(
        datetime_timezone.utc
    )
    if not timedelta(minutes=30) <= duration <= timedelta(hours=2):
        raise BookingError(ErrorCode.INVALID_BOOKING_DURATION)

def validate_working_hours(
    start_time: datetime, end_time: datetime, *, timezone: tzinfo
) -> None:
    """Require one local day within 08:00-20:00; otherwise OUTSIDE_WORKING_HOURS."""
    local_start = start_time.astimezone(timezone)
    local_end = end_time.astimezone(timezone)
    if (
        local_start.date() != local_end.date()
        or local_start.time() < time(8)
        or local_end.time() > time(20)
    ):
        raise BookingError(ErrorCode.OUTSIDE_WORKING_HOURS)

def validate_booking_owner(booking: Booking, user_id: str) -> None:
    """Require matching owner; otherwise FORBIDDEN."""
    if booking.user_id != user_id:
        raise BookingError(ErrorCode.FORBIDDEN)

def validate_cancellation(booking: Booking, user_id: str, *, now: datetime) -> None:
    """Require owner, ACTIVE and now < start, in that order."""
    raise NotImplementedError("validate_cancellation")

def intervals_overlap(
    first_start: datetime, first_end: datetime,
    second_start: datetime, second_end: datetime,
) -> bool:
    """Compare half-open intervals [start, end); touching endpoints are allowed."""
    raise NotImplementedError("intervals_overlap")
