"""Interval overlap rule; remaining validators await their tests."""

from datetime import datetime, timezone as datetime_timezone, tzinfo

from meeting_rooms.models import Booking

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
    raise NotImplementedError("validate_booking_owner")

def validate_cancellation(booking: Booking, user_id: str, *, now: datetime) -> None:
    """Require owner, ACTIVE and now < start, in that order."""
    raise NotImplementedError("validate_cancellation")

def intervals_overlap(
    first_start: datetime, first_end: datetime,
    second_start: datetime, second_end: datetime,
) -> bool:
    """Compare half-open intervals [start, end); touching endpoints are allowed."""
    return (
        first_start.astimezone(datetime_timezone.utc)
        < second_end.astimezone(datetime_timezone.utc)
        and second_start.astimezone(datetime_timezone.utc)
        < first_end.astimezone(datetime_timezone.utc)
    )
