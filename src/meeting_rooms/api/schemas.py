"""Transport format validation only; booking rules belong to the business layer."""

from datetime import datetime
from typing import Annotated

from pydantic import (
    AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, StrictStr,
)

from meeting_rooms.errors import ErrorCode
from meeting_rooms.models import BookingStatus

Identifier = Annotated[StrictStr, Field(min_length=1, pattern=r"\S")]

def _iso_datetime(value: object) -> datetime:
    if isinstance(value, datetime):
        return value
    if not isinstance(value, str):
        raise ValueError("Expected an ISO 8601 timestamp with an offset")
    return datetime.fromisoformat(value)

Timestamp = Annotated[AwareDatetime, BeforeValidator(_iso_datetime)]

class WireModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid", populate_by_name=True, from_attributes=True
    )

class CreateBookingRequest(WireModel):
    room_id: Identifier = Field(alias="roomId")
    user_id: Identifier = Field(alias="userId")
    start_time: Timestamp = Field(alias="startTime")
    end_time: Timestamp = Field(alias="endTime")

class CancelBookingRequest(WireModel):
    user_id: Identifier = Field(alias="userId")

class BookingResponse(CreateBookingRequest):
    booking_id: Identifier = Field(alias="bookingId")
    status: BookingStatus

class ErrorDetail(WireModel):
    code: ErrorCode
    message: str

class ErrorResponse(WireModel):
    error: ErrorDetail