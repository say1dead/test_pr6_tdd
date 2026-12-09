"""Real PostgreSQL and HTTP. One temporary schema per test, no production fallback."""

from dataclasses import dataclass
from datetime import datetime
from itertools import count
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import create_autospec
from uuid import uuid4

from fastapi.testclient import TestClient
import psycopg
from psycopg import sql
from psycopg.rows import dict_row
import pytest

from meeting_rooms.api.app import create_app
from meeting_rooms.ports import NotificationService
from meeting_rooms.postgres import PostgresBookingRepository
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


@pytest.fixture(scope="session")
def test_database_url():
    return os.environ.get(
        "TEST_DATABASE_URL",
        "postgresql://booking:booking@localhost:5433/booking_test",
    )


@pytest.fixture
def database_schema(test_database_url):
    schema = f"test_{uuid4().hex}"
    ddl = (Path(__file__).resolve().parents[2] / "db" / "schema.sql").read_text(
        encoding="utf-8"
    )
    with psycopg.connect(test_database_url, autocommit=True, connect_timeout=5) as connection:
        connection.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            connection.execute(
                sql.SQL("SET search_path TO {}").format(sql.Identifier(schema))
            )
            connection.execute(ddl)
            yield schema
        finally:
            connection.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema))
            )


@pytest.fixture
def db_connection(test_database_url, database_schema):
    with psycopg.connect(
        test_database_url, autocommit=True, connect_timeout=5, row_factory=dict_row
    ) as connection:
        connection.execute(
            sql.SQL("SET search_path TO {}").format(sql.Identifier(database_schema))
        )
        connection.execute(
            "INSERT INTO rooms (room_id, name) VALUES (%s, %s), (%s, %s)",
            ("R1", "First room", "R2", "Second room"),
        )
        yield connection


@pytest.fixture
def system_context(at, test_database_url, database_schema, db_connection):
    clock = MutableClock(at("09:00"))
    notifications = create_autospec(NotificationService, instance=True, spec_set=True)
    repository = PostgresBookingRepository(test_database_url, schema=database_schema)
    sequence = count(1)
    service = BookingService(
        repository, notifications, clock, id_factory=lambda: f"B{next(sequence)}"
    )
    with TestClient(create_app(service)) as client:
        yield SimpleNamespace(
            client=client, db=db_connection, clock=clock,
            notifications=notifications, repository=repository, schema=database_schema,
        )
