"""HTTP routes and dependency wiring; no booking logic."""

import os
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from meeting_rooms.api.schemas import (
    BookingResponse, CancelBookingRequest, CreateBookingRequest, ErrorResponse,
)
from meeting_rooms.clock import SystemClock
from meeting_rooms.errors import BookingError, ErrorCode, HTTP_STATUS_BY_ERROR
from meeting_rooms.models import Booking
from meeting_rooms.notifications import UnconfiguredNotificationService
from meeting_rooms.postgres import PostgresBookingRepository
from meeting_rooms.service import BookingService

def get_service(request: Request) -> BookingService:
    return request.app.state.booking_service

ServiceDependency = Annotated[BookingService, Depends(get_service)]
PathIdentifier = Annotated[str, Path(min_length=1, pattern=r"\S")]
ERROR_RESPONSES = {
    code: {"model": ErrorResponse} for code in (403, 404, 409, 422, 501)
}

def create_app(service: BookingService | None = None) -> FastAPI:
    """Create an independent app; an injected service overrides default dependencies."""
    app = FastAPI(
        title="Meeting Rooms",
        version="0.1.0",
        description="Scaffold before Red. Booking operations return HTTP 501.",
    )
    if service is None:
        service = BookingService(
            repository=PostgresBookingRepository(os.getenv(
                "DATABASE_URL", "postgresql://booking:booking@localhost:5432/booking"
            )),
            notifications=UnconfiguredNotificationService(),
            clock=SystemClock(),
            booking_timezone=os.getenv("BOOKING_TIMEZONE", "Europe/Moscow"),
        )
    app.state.booking_service = service

    @app.exception_handler(BookingError)
    async def booking_error_handler(request: Request, exc: BookingError) -> JSONResponse:
        return JSONResponse(
            status_code=HTTP_STATUS_BY_ERROR[exc.code],
            content={"error": {"code": exc.code.value, "message": exc.message}},
        )

    @app.exception_handler(NotImplementedError)
    async def scaffold_handler(
        request: Request, exc: NotImplementedError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=501,
            content={"error": {"code": "NOT_IMPLEMENTED", "message": str(exc)}},
        )

    @app.exception_handler(RequestValidationError)
    async def request_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {
                "code": ErrorCode.INVALID_REQUEST.value,
                "message": "Request does not match the transport schema",
            }},
        )

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok", "stage": "scaffold"}

    @app.post(
        "/bookings", response_model=BookingResponse, status_code=201,
        operation_id="createBooking", responses=ERROR_RESPONSES,
    )
    def create_booking(body: CreateBookingRequest, service: ServiceDependency) -> Booking:
        return service.create_booking(
            body.room_id, body.user_id, body.start_time, body.end_time
        )

    @app.get(
        "/bookings/{booking_id}", response_model=BookingResponse,
        operation_id="getBooking", responses=ERROR_RESPONSES,
    )
    def get_booking(booking_id: PathIdentifier, service: ServiceDependency) -> Booking:
        return service.get_booking(booking_id)

    @app.get(
        "/rooms/{room_id}/bookings", response_model=list[BookingResponse],
        operation_id="listRoomBookings", responses=ERROR_RESPONSES,
    )
    def list_room_bookings(room_id: PathIdentifier, service: ServiceDependency) -> list[Booking]:
        return service.list_room_bookings(room_id)

    @app.post(
        "/bookings/{booking_id}/cancel", response_model=BookingResponse,
        operation_id="cancelBooking", responses=ERROR_RESPONSES,
    )
    def cancel_booking(
        booking_id: PathIdentifier, body: CancelBookingRequest, service: ServiceDependency
    ) -> Booking:
        return service.cancel_booking(booking_id, body.user_id)

    return app
