from datetime import datetime

import pytest

from meeting_rooms.models import Booking, BookingStatus

pytestmark = pytest.mark.api


def body(at, *, room="R1", user="U1", start="11:00", end="12:00"):
    return {
        "roomId": room, "userId": user,
        "startTime": at(start).isoformat(), "endTime": at(end).isoformat(),
    }


def assert_wire_booking(data, booking):
    assert data["bookingId"] == booking.booking_id
    assert data["roomId"] == booking.room_id
    assert data["userId"] == booking.user_id
    assert datetime.fromisoformat(data["startTime"]) == booking.start_time
    assert datetime.fromisoformat(data["endTime"]) == booking.end_time
    assert data["status"] == booking.status.value


def test_a1_create_active_and_notify_once(api_context, at):
    ctx = api_context
    response = ctx.client.post("/bookings", json=body(at))
    assert response.status_code == 201, response.text
    data = response.json()
    assert isinstance(data["bookingId"], str) and data["bookingId"].strip()
    assert data["roomId"] == "R1" and data["userId"] == "U1"
    assert datetime.fromisoformat(data["startTime"]) == at("11:00")
    assert datetime.fromisoformat(data["endTime"]) == at("12:00")
    assert data["status"] == "ACTIVE"
    assert set(ctx.bookings) == {data["bookingId"]}
    assert_wire_booking(data, ctx.bookings[data["bookingId"]])
    ctx.repository.add_booking.assert_called_once()
    ctx.notifications.send_booking_created.assert_called_once()


@pytest.mark.parametrize("booking_id", ["B1", "B67"], ids=["existing", "missing"])
def test_a2_get_booking_or_not_found(api_context, at, booking_id):
    ctx = api_context
    original = Booking("B1", "R1", "U1", at("11:00"), at("12:00"), BookingStatus.ACTIVE)
    ctx.bookings["B1"] = original
    response = ctx.client.get(f"/bookings/{booking_id}")
    if booking_id == "B1":
        assert response.status_code == 200, response.text
        assert_wire_booking(response.json(), original)
    else:
        assert response.status_code == 404, response.text
        assert response.json()["error"]["code"] == "NOT_FOUND"
    assert ctx.bookings == {"B1": original}
    ctx.repository.add_booking.assert_not_called()
    ctx.repository.update_booking.assert_not_called()
    ctx.notifications.send_booking_created.assert_not_called()


@pytest.mark.parametrize("caller", ["U1", "U2"], ids=["owner", "other-user"])
def test_a3_cancel_only_by_owner(api_context, at, caller):
    ctx = api_context
    original = Booking("B1", "R1", "U1", at("11:00"), at("12:00"), BookingStatus.ACTIVE)
    ctx.bookings["B1"] = original
    response = ctx.client.post("/bookings/B1/cancel", json={"userId": caller})
    if caller == "U1":
        assert response.status_code == 200, response.text
        cancelled = ctx.bookings["B1"]
        assert cancelled.status == BookingStatus.CANCELLED
        assert cancelled.booking_id == original.booking_id
        assert cancelled.room_id == original.room_id
        assert cancelled.user_id == original.user_id
        assert cancelled.start_time == original.start_time
        assert cancelled.end_time == original.end_time
        assert_wire_booking(response.json(), cancelled)
        ctx.repository.update_booking.assert_called_once()
    else:
        assert response.status_code == 403, response.text
        assert response.json()["error"]["code"] == "FORBIDDEN"
        assert ctx.bookings["B1"] == original
        ctx.repository.update_booking.assert_not_called()
    assert set(ctx.bookings) == {"B1"}
    ctx.repository.add_booking.assert_not_called()
    ctx.notifications.send_booking_created.assert_not_called()


def test_a4_list_only_requested_room(api_context, at):
    ctx = api_context
    originals = {
        "B1": Booking("B1", "R1", "U1", at("10:00"), at("11:00"), BookingStatus.ACTIVE),
        "B2": Booking("B2", "R1", "U2", at("11:00"), at("12:00"), BookingStatus.ACTIVE),
        "B3": Booking("B3", "R2", "U1", at("10:00"), at("11:00"), BookingStatus.ACTIVE),
    }
    ctx.bookings.update(originals)
    response = ctx.client.get("/rooms/R1/bookings")
    assert response.status_code == 200, response.text
    items = response.json()
    assert isinstance(items, list)
    assert len(items) == 2
    assert {item["bookingId"] for item in items} == {"B1", "B2"}
    for item in items:
        assert_wire_booking(item, originals[item["bookingId"]])
    assert ctx.bookings == originals
    ctx.notifications.send_booking_created.assert_not_called()


def test_a5_overlap_rejected_without_side_effects(api_context, at):
    ctx = api_context
    original = Booking("B0", "R1", "U1", at("10:00"), at("11:00"), BookingStatus.ACTIVE)
    ctx.bookings["B0"] = original
    response = ctx.client.post(
        "/bookings", json=body(at, user="U2", start="10:30", end="11:30")
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "BOOKING_CONFLICT"
    assert ctx.bookings == {"B0": original}
    ctx.repository.add_booking.assert_not_called()
    ctx.repository.update_booking.assert_not_called()
    ctx.notifications.send_booking_created.assert_not_called()


def test_a6_repeated_cancel_preserves_cancelled_record(api_context, at):
    ctx = api_context
    original = Booking("B1", "R1", "U1", at("11:00"), at("12:00"), BookingStatus.CANCELLED)
    ctx.bookings["B1"] = original
    response = ctx.client.post("/bookings/B1/cancel", json={"userId": "U1"})
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "BOOKING_NOT_ACTIVE"
    assert ctx.bookings == {"B1": original}
    ctx.repository.add_booking.assert_not_called()
    ctx.repository.update_booking.assert_not_called()
    ctx.notifications.send_booking_created.assert_not_called()
