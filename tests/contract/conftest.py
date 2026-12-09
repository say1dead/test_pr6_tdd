import json
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest
from jsonschema import Draft202012Validator, FormatChecker

from meeting_rooms.models import Booking, Room
from meeting_rooms.ports import BookingRepository, Clock, NotificationService
from meeting_rooms.service import BookingService


@pytest.fixture
def at() -> Callable[[str], datetime]:
    def parse_time(time: str) -> datetime:
        return datetime.fromisoformat(f"2030-01-15T{time}:00+03:00")

    return parse_time


@pytest.fixture
def notification_validator() -> Draft202012Validator:
    project_root = Path(__file__).resolve().parents[2]
    schema_path = project_root / "contracts" / "notification.schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))

    return Draft202012Validator(schema, format_checker=FormatChecker())


@pytest.fixture
def contract_context(at: Callable[[str], datetime]) -> SimpleNamespace:
    room = Room("R1", "Meeting room")
    bookings: dict[str, Booking] = {}

    @contextmanager
    def transaction() -> Iterator[None]:
        snapshot = bookings.copy()
        try:
            yield
        except BaseException:
            bookings.clear()
            bookings.update(snapshot)
            raise

    def get_room(room_id: str) -> Room | None:
        return room if room_id == room.room_id else None

    def get_booking(booking_id: str) -> Booking | None:
        return bookings.get(booking_id)

    def list_room_bookings(room_id: str) -> list[Booking]:
        return [
            booking
            for booking in bookings.values()
            if booking.room_id == room_id
        ]

    def save_booking(booking: Booking) -> None:
        bookings[booking.booking_id] = booking

    repository = create_autospec(
        BookingRepository,
        instance = True,
        spec_set = True
    )

    repository.transaction.side_effect = transaction
    repository.get_room.side_effect = get_room
    repository.get_booking.side_effect = get_booking
    repository.list_room_bookings.side_effect = list_room_bookings
    repository.add_booking.side_effect = save_booking
    repository.update_booking.side_effect = save_booking

    clock = create_autospec(
        Clock,
        instance = True,
        spec_set = True
    )
    clock.now.return_value = at("09:00")

    notifications = create_autospec(
        NotificationService,
        instance = True,
        spec_set = True
    )

    service = BookingService(
        repository,
        notifications,
        clock,
        id_factory = lambda: "B1"
    )

    return SimpleNamespace(
        service=service,
        repository=repository,
        notifications=notifications,
        clock=clock,
        bookings=bookings,
    )