"""PostgreSQL storage with schema isolation and transaction-local connections."""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

import psycopg
from psycopg import Connection, sql
from psycopg.rows import dict_row

from meeting_rooms.models import Booking, BookingStatus, Room


def _booking_from_row(row: dict[str, Any]) -> Booking:
    return Booking(
        booking_id=row["booking_id"],
        room_id=row["room_id"],
        user_id=row["user_id"],
        start_time=row["start_time"],
        end_time=row["end_time"],
        status=BookingStatus(row["status"]),
    )


class PostgresBookingRepository:
    def __init__(self, dsn: str, *, schema: str = "public") -> None:
        self.dsn = dsn
        self.schema = schema
        self._connection: ContextVar[Connection | None] = ContextVar(
            f"booking_connection_{id(self)}", default=None
        )

    @contextmanager
    def _connect(self) -> Iterator[Connection]:
        active = self._connection.get()
        if active is not None:
            yield active
        else:
            with psycopg.connect(
                self.dsn, autocommit=True, row_factory=dict_row, connect_timeout=5
            ) as connection:
                yield connection

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self._connect() as connection:
            token = self._connection.set(connection)
            try:
                with connection.transaction():
                    yield
            finally:
                self._connection.reset(token)

    def _table(self, name: str) -> sql.Identifier:
        return sql.Identifier(self.schema, name)

    def _lock_clause(self) -> sql.SQL:
        return sql.SQL(" FOR UPDATE" if self._connection.get() is not None else "")

    def add_room(self, room: Room) -> None:
        with self._connect() as connection:
            connection.execute(
                sql.SQL("INSERT INTO {} (room_id, name) VALUES (%s, %s)").format(
                    self._table("rooms")
                ),
                (room.room_id, room.name),
            )

    def get_room(self, room_id: str) -> Room | None:
        # A room lock serializes conflict checks and inserts in that room.
        query = sql.SQL(
            "SELECT room_id, name FROM {} WHERE room_id = %s"
        ).format(self._table("rooms")) + self._lock_clause()
        with self._connect() as connection:
            row = connection.execute(query, (room_id,)).fetchone()
        return Room(**row) if row is not None else None

    def add_booking(self, booking: Booking) -> None:
        with self._connect() as connection:
            connection.execute(
                sql.SQL(
                    "INSERT INTO {} "
                    "(booking_id, room_id, user_id, start_time, end_time, status) "
                    "VALUES (%s, %s, %s, %s, %s, %s)"
                ).format(self._table("bookings")),
                (
                    booking.booking_id, booking.room_id, booking.user_id,
                    booking.start_time, booking.end_time, booking.status.value,
                ),
            )

    def get_booking(self, booking_id: str) -> Booking | None:
        # Hold the booking lock until cancellation commits or rolls back.
        query = sql.SQL(
            "SELECT booking_id, room_id, user_id, start_time, end_time, status "
            "FROM {} WHERE booking_id = %s"
        ).format(self._table("bookings")) + self._lock_clause()
        with self._connect() as connection:
            row = connection.execute(query, (booking_id,)).fetchone()
        return _booking_from_row(row) if row is not None else None

    def list_room_bookings(self, room_id: str) -> list[Booking]:
        with self._connect() as connection:
            rows = connection.execute(
                sql.SQL(
                    "SELECT booking_id, room_id, user_id, start_time, end_time, status "
                    "FROM {} WHERE room_id = %s ORDER BY start_time, booking_id"
                ).format(self._table("bookings")),
                (room_id,),
            ).fetchall()
        return [_booking_from_row(row) for row in rows]

    def update_booking(self, booking: Booking) -> None:
        with self._connect() as connection:
            connection.execute(
                sql.SQL(
                    "UPDATE {} SET room_id = %s, user_id = %s, start_time = %s, "
                    "end_time = %s, status = %s WHERE booking_id = %s"
                ).format(self._table("bookings")),
                (
                    booking.room_id, booking.user_id, booking.start_time,
                    booking.end_time, booking.status.value, booking.booking_id,
                ),
            )
