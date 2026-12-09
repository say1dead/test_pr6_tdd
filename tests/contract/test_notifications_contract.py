from datetime import datetime

import pytest

from meeting_rooms.errors import BookingError, ErrorCode
from meeting_rooms.models import Booking, BookingStatus

pytestmark = pytest.mark.contract


FIELDS = {
    "userId",
    "bookingId",
    "roomId",
    "startTime",
    "endTime",
}


def sent_payload(sender) -> dict[str, str]:
    sender.assert_called_once()

    args, kwargs = sender.call_args
    payload = args[0] if args else kwargs["payload"]

    assert isinstance(payload, dict)
    return payload


def test_c1_should_include_all_required_notification_fields(
    contract_context,
    notification_validator,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    payload = sent_payload(ctx.notifications.send_booking_created)
    assert payload.keys() == FIELDS
    notification_validator.validate(payload)


def test_c2_should_send_one_notification_on_successful_creation(
    contract_context,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    ctx.notifications.send_booking_created.assert_called_once()


def test_c3_should_skip_notification_on_booking_conflict(
    contract_context,
    at
):
    # Arrange
    ctx = contract_context
    existing = Booking(
        booking_id = "B0",
        room_id = "R1",
        user_id = "U1",
        start_time = at("10:00"),
        end_time = at("11:00"),
        status = BookingStatus.ACTIVE,
    )
    ctx.bookings[existing.booking_id] = existing
    start, end = at("10:30"), at("11:30")

    # Act
    with pytest.raises(BookingError) as caught:
        ctx.service.create_booking(existing.room_id, "U2", start, end)

    # Assert
    assert caught.value.code == ErrorCode.BOOKING_CONFLICT
    ctx.notifications.send_booking_created.assert_not_called()
    ctx.repository.add_booking.assert_not_called()
    assert ctx.bookings == { existing.booking_id: existing }


def test_c4_should_send_ordered_timestamps_with_offsets(
    contract_context,
    notification_validator,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    payload = sent_payload(ctx.notifications.send_booking_created)
    notification_validator.validate(payload)

    sent_start = datetime.fromisoformat(payload["startTime"])
    sent_end = datetime.fromisoformat(payload["endTime"])

    assert sent_start.utcoffset() is not None
    assert sent_end.utcoffset() is not None
    assert sent_start < sent_end


def test_c5_should_send_identifiers_as_nonblank_strings(
    contract_context,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    payload = sent_payload(ctx.notifications.send_booking_created)
    for field in ("userId", "bookingId", "roomId"):
        value = payload[field]
        assert isinstance(value, str), field
        assert value.strip(), field


def test_c6_should_send_payload_matching_created_booking(
    contract_context,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    booking = ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    payload = sent_payload(ctx.notifications.send_booking_created)
    sent_start = datetime.fromisoformat(payload["startTime"])
    sent_end = datetime.fromisoformat(payload["endTime"])

    assert payload["bookingId"] == booking.booking_id == "B1"
    assert payload["userId"] == booking.user_id == "U1"
    assert payload["roomId"] == booking.room_id == "R1"
    assert sent_start == booking.start_time == start
    assert sent_end == booking.end_time == end
    assert ctx.bookings[booking.booking_id] == booking
