"""PostgreSQL repository signatures. Construction never connects to the DB."""

from contextlib import AbstractContextManager

from meeting_rooms.models import Booking, Room

class PostgresBookingRepository:
    def __init__(self, dsn: str, *, schema: str = "public") -> None:
        self.dsn = dsn
        self.schema = schema

    def transaction(self) -> AbstractContextManager[None]:
        raise NotImplementedError("PostgresBookingRepository.transaction")

    def add_room(self, room: Room) -> None:
        raise NotImplementedError("PostgresBookingRepository.add_room")

    def get_room(self, room_id: str) -> Room | None:
        raise NotImplementedError("PostgresBookingRepository.get_room")

    def add_booking(self, booking: Booking) -> None:
        raise NotImplementedError("PostgresBookingRepository.add_booking")

    def get_booking(self, booking_id: str) -> Booking | None:
        raise NotImplementedError("PostgresBookingRepository.get_booking")

    def list_room_bookings(self, room_id: str) -> list[Booking]:
        raise NotImplementedError("PostgresBookingRepository.list_room_bookings")

    def update_booking(self, booking: Booking) -> None:
        raise NotImplementedError("PostgresBookingRepository.update_booking")
