from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from meeting_rooms import rules
from meeting_rooms.errors import BookingError, ErrorCode
from meeting_rooms.models import Booking, BookingStatus

pytestmark = pytest.mark.unit


def at(value: str) -> datetime:
    return datetime.fromisoformat(f"2030-01-15T{value}:00+03:00")


@pytest.mark.parametrize(
    ("start", "end", "error"),
    [
        ("10:00", "11:00", None),
        ("11:00", "10:00", ErrorCode.INVALID_TIME_INTERVAL),
        ("10:00", "10:00", ErrorCode.INVALID_TIME_INTERVAL),
    ],
    ids=["ordered", "reversed", "equal"],
)
def test_u1_interval_order(start, end, error):
    if error is None:
        assert rules.validate_time_interval(at(start), at(end)) is None
    else:
        with pytest.raises(BookingError) as caught:
            rules.validate_time_interval(at(start), at(end))
        assert caught.value.code == error


@pytest.mark.parametrize("caller", ["U1", "U2"], ids=["owner", "other-user"])
def test_u2_booking_owner(caller):
    booking = Booking("B1", "R1", "U1", at("11:00"), at("12:00"), BookingStatus.ACTIVE)
    if caller == "U1":
        assert rules.validate_booking_owner(booking, caller) is None
    else:
        with pytest.raises(BookingError) as caught:
            rules.validate_booking_owner(booking, caller)
        assert caught.value.code == ErrorCode.FORBIDDEN


@pytest.mark.parametrize("end", ["10:30", "12:00"], ids=["30-minutes", "2-hours"])
def test_u3_duration_inclusive_limits(end):
    assert rules.validate_booking_duration(at("10:00"), at(end)) is None


@pytest.mark.parametrize("end", ["12:01", "10:29"], ids=["too-long", "too-short"])
def test_u4_duration_outside_limits(end):
    with pytest.raises(BookingError) as caught:
        rules.validate_booking_duration(at("10:00"), at(end))
    assert caught.value.code == ErrorCode.INVALID_BOOKING_DURATION


@pytest.mark.parametrize(
    ("start", "end"),
    [("10:00", "10:30"), ("08:00", "08:30"), ("19:30", "20:00")],
    ids=["inside-day", "opening-boundary", "closing-boundary"],
)
def test_u5_within_working_hours(start, end):
    assert rules.validate_working_hours(
        at(start), at(end), timezone=ZoneInfo("Europe/Moscow")
    ) is None


@pytest.mark.parametrize(
    ("start", "end"),
    [("07:59", "09:00"), ("19:00", "20:01")],
    ids=["before-opening", "after-closing"],
)
def test_u6_outside_working_hours(start, end):
    with pytest.raises(BookingError) as caught:
        rules.validate_working_hours(
            at(start), at(end), timezone=ZoneInfo("Europe/Moscow")
        )
    assert caught.value.code == ErrorCode.OUTSIDE_WORKING_HOURS
