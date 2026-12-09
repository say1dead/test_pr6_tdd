import pytest

pytestmark = pytest.mark.contract

FIELDS = {
    "userId",
    "bookingId",
    "roomId",
    "startTime",
    "endTime",
}

def sent_payload(sender) -> dict[str, str]:
    sender.assert_called_once()

    args, kwargs = sender.call_args
    payload = args[0] if args else kwargs["payload"]

    assert isinstance(payload, dict)
    return payload

def test_c1_should_include_all_required_notification_fields(
    contract_context,
    notification_validator,
    at
):
    # Arrange
    ctx = contract_context
    start, end = at("10:00"), at("11:00")

    # Act
    ctx.service.create_booking("R1", "U1", start, end)

    # Assert
    payload = sent_payload(ctx.notifications.send_booking_created)
    assert payload.keys() == FIELDS
    notification_validator.validate(payload)

