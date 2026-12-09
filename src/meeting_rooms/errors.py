"""Error contract for the future business implementation."""

from enum import StrEnum

class ErrorCode(StrEnum):
    INVALID_REQUEST = "INVALID_REQUEST"
    INVALID_TIME_INTERVAL = "INVALID_TIME_INTERVAL"
    INVALID_BOOKING_DURATION = "INVALID_BOOKING_DURATION"
    OUTSIDE_WORKING_HOURS = "OUTSIDE_WORKING_HOURS"
    ROOM_NOT_FOUND = "ROOM_NOT_FOUND"
    NOT_FOUND = "NOT_FOUND"
    BOOKING_CONFLICT = "BOOKING_CONFLICT"
    FORBIDDEN = "FORBIDDEN"
    BOOKING_NOT_ACTIVE = "BOOKING_NOT_ACTIVE"
    BOOKING_ALREADY_STARTED = "BOOKING_ALREADY_STARTED"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"

class BookingError(Exception):
    def __init__(self, code: ErrorCode, message: str = "") -> None:
        self.code = code
        self.message = message or code.value
        super().__init__(self.message)

HTTP_STATUS_BY_ERROR = {
    ErrorCode.INVALID_REQUEST: 422,
    ErrorCode.INVALID_TIME_INTERVAL: 422,
    ErrorCode.INVALID_BOOKING_DURATION: 422,
    ErrorCode.OUTSIDE_WORKING_HOURS: 422,
    ErrorCode.ROOM_NOT_FOUND: 404,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.BOOKING_CONFLICT: 409,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.BOOKING_NOT_ACTIVE: 409,
    ErrorCode.BOOKING_ALREADY_STARTED: 409,
    ErrorCode.NOT_IMPLEMENTED: 501,
}
