"""S1-S6: assembled HTTP/service/PostgreSQL with controlled time and notification spy."""

from datetime import datetime

import pytest

pytestmark = pytest.mark.system


def create(ctx, at, *, room="R1", user="U1", start="10:00", end="11:00"):
    response = ctx.client.post("/bookings", json={
        "roomId": room, "userId": user,
        "startTime": at(start).isoformat(), "endTime": at(end).isoformat(),
    })
    assert response.status_code == 201, response.text
    return response.json()


def normalize(data):
    return {
        **data,
        "startTime": datetime.fromisoformat(data["startTime"]),
        "endTime": datetime.fromisoformat(data["endTime"]),
    }


def rows(ctx):
    return ctx.db.execute(
        "SELECT booking_id, room_id, user_id, start_time, end_time, status "
        "FROM bookings ORDER BY booking_id"
    ).fetchall()


def room_list(ctx, room_id):
    response = ctx.client.get(f"/rooms/{room_id}/bookings")
    assert response.status_code == 200, response.text
    result = response.json()
    assert isinstance(result, list)
    return result


def test_s1_full_lifecycle(system_context, at):
    ctx = system_context
    ctx.clock.set(at("10:00"))
    created = create(ctx, at, start="11:00", end="12:00")
    assert created["status"] == "ACTIVE"
    booking_id = created["bookingId"]
    response = ctx.client.get(f"/bookings/{booking_id}")
    assert response.status_code == 200, response.text
    assert normalize(response.json()) == normalize(created)
    listed = room_list(ctx, "R1")
    assert len(listed) == 1
    assert normalize(listed[0]) == normalize(created)
    stored = rows(ctx)
    assert len(stored) == 1
    assert stored[0] == {
        "booking_id": booking_id, "room_id": "R1", "user_id": "U1",
        "start_time": at("11:00"), "end_time": at("12:00"), "status": "ACTIVE",
    }

    cancelled = ctx.client.post(f"/bookings/{booking_id}/cancel", json={"userId": "U1"})
    assert cancelled.status_code == 200, cancelled.text
    assert normalize(cancelled.json()) == normalize({**created, "status": "CANCELLED"})
    response = ctx.client.get(f"/bookings/{booking_id}")
    assert response.status_code == 200, response.text
    assert normalize(response.json()) == normalize(cancelled.json())
    assert rows(ctx) == [{**stored[0], "status": "CANCELLED"}]
    ctx.notifications.send_booking_created.assert_called_once()


def test_s2_cannot_cancel_at_start_time(system_context, at):
    ctx = system_context
    created = create(ctx, at)
    before = rows(ctx)
    ctx.clock.set(at("10:00"))
    response = ctx.client.post(
        f"/bookings/{created['bookingId']}/cancel", json={"userId": "U1"}
    )
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "BOOKING_ALREADY_STARTED"
    assert rows(ctx) == before
    assert before[0]["status"] == "ACTIVE"
    ctx.notifications.send_booking_created.assert_called_once()


def test_s3_overlapping_booking_is_rejected(system_context, at):
    ctx = system_context
    first = create(ctx, at)
    before = rows(ctx)
    response = ctx.client.post("/bookings", json={
        "roomId": "R1", "userId": "U2",
        "startTime": at("10:30").isoformat(), "endTime": at("11:30").isoformat(),
    })
    assert response.status_code == 409, response.text
    assert response.json()["error"]["code"] == "BOOKING_CONFLICT"
    assert rows(ctx) == before
    assert len(before) == 1 and before[0]["status"] == "ACTIVE"
    assert {item["bookingId"] for item in room_list(ctx, "R1")} == {first["bookingId"]}
    ctx.notifications.send_booking_created.assert_called_once()


def test_s4_cancelled_interval_can_be_booked_again(system_context, at):
    ctx = system_context
    first = create(ctx, at)
    response = ctx.client.post(
        f"/bookings/{first['bookingId']}/cancel", json={"userId": "U1"}
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "CANCELLED"
    second = create(ctx, at, user="U2")
    assert second["bookingId"] != first["bookingId"]
    assert second["status"] == "ACTIVE"
    stored = {row["booking_id"]: row for row in rows(ctx)}
    assert len(stored) == 2
    assert stored[first["bookingId"]]["status"] == "CANCELLED"
    assert stored[second["bookingId"]]["status"] == "ACTIVE"
    assert stored[first["bookingId"]]["user_id"] == "U1"
    assert stored[second["bookingId"]]["user_id"] == "U2"
    for row in stored.values():
        assert row["room_id"] == "R1"
        assert row["start_time"] == at("10:00")
        assert row["end_time"] == at("11:00")
    listed = {item["bookingId"]: item for item in room_list(ctx, "R1")}
    assert set(listed) == set(stored)
    assert listed[first["bookingId"]]["status"] == "CANCELLED"
    assert listed[second["bookingId"]]["status"] == "ACTIVE"
    assert ctx.notifications.send_booking_created.call_count == 2


def test_s5_touching_intervals_are_allowed(system_context, at):
    ctx = system_context
    first = create(ctx, at)
    second = create(ctx, at, start="11:00", end="12:00")
    assert first["bookingId"] != second["bookingId"]
    stored = {row["booking_id"]: row for row in rows(ctx)}
    assert len(stored) == 2
    assert all(row["status"] == "ACTIVE" and row["room_id"] == "R1" for row in stored.values())
    assert stored[first["bookingId"]]["start_time"] == at("10:00")
    assert stored[first["bookingId"]]["end_time"] == at("11:00")
    assert stored[second["bookingId"]]["start_time"] == at("11:00")
    assert stored[second["bookingId"]]["end_time"] == at("12:00")
    listed = {item["bookingId"]: item for item in room_list(ctx, "R1")}
    assert set(listed) == set(stored)
    assert all(item["status"] == "ACTIVE" for item in listed.values())
    assert ctx.notifications.send_booking_created.call_count == 2


def test_s6_overlapping_times_in_different_rooms_are_allowed(system_context, at):
    ctx = system_context
    first = create(ctx, at)
    second = create(ctx, at, room="R2", start="10:30", end="11:30")
    assert first["bookingId"] != second["bookingId"]
    assert first["status"] == second["status"] == "ACTIVE"
    listed_r1 = room_list(ctx, "R1")
    listed_r2 = room_list(ctx, "R2")
    assert len(listed_r1) == len(listed_r2) == 1
    assert normalize(listed_r1[0]) == normalize(first)
    assert normalize(listed_r2[0]) == normalize(second)
    stored = {row["booking_id"]: row for row in rows(ctx)}
    assert len(stored) == 2
    assert stored[first["bookingId"]]["room_id"] == "R1"
    assert stored[second["bookingId"]]["room_id"] == "R2"
    assert all(row["status"] == "ACTIVE" for row in stored.values())
    assert ctx.notifications.send_booking_created.call_count == 2
