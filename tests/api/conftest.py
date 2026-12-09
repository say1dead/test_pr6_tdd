from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from itertools import count
from types import SimpleNamespace
from unittest.mock import create_autospec

from fastapi.testclient import TestClient
import pytest

from meeting_rooms.api.app import create_app
from meeting_rooms.models import Room
from meeting_rooms.ports import BookingRepository, NotificationService
from meeting_rooms.service import BookingService


@dataclass
class MutableClock:
    current: datetime

    def now(self) -> datetime:
        return self.current

    def set(self, value: datetime) -> None:
        self.current = value


@pytest.fixture
def at():
    return lambda time: datetime.fromisoformat(f"2030-01-15T{time}:00+03:00")


@pytest.fixture
def api_context(at):
    bookings = {}
    rooms = {key: Room(key, key) for key in ("R1", "R2")}
    repository = create_autospec(BookingRepository, instance=True, spec_set=True)
    notifications = create_autospec(NotificationService, instance=True, spec_set=True)

    @contextmanager
    def transaction():
        snapshot = bookings.copy()
        try:
            yield
        except BaseException:
            bookings.clear()
            bookings.update(snapshot)
            raise

    repository.transaction.side_effect = transaction
    repository.add_room.side_effect = lambda room: rooms.__setitem__(room.room_id, room)
    repository.get_room.side_effect = lambda room_id: rooms.get(room_id)
    repository.add_booking.side_effect = lambda booking: bookings.__setitem__(
        booking.booking_id, booking
    )
    repository.get_booking.side_effect = lambda booking_id: bookings.get(booking_id)
    repository.list_room_bookings.side_effect = lambda room_id: [
        booking for booking in bookings.values() if booking.room_id == room_id
    ]
    repository.update_booking.side_effect = lambda booking: bookings.__setitem__(
        booking.booking_id, booking
    )
    clock = MutableClock(at("10:00"))
    sequence = count(1)
    service = BookingService(
        repository, notifications, clock, id_factory=lambda: f"B{next(sequence)}"
    )
    with TestClient(create_app(service)) as client:
        yield SimpleNamespace(
            client=client, repository=repository, notifications=notifications,
            clock=clock, bookings=bookings, rooms=rooms, service=service,
        )
