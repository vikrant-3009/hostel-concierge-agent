
from mcp_server.booking_service import (
    get_my_booking,
    update_booking_status
)


def test_get_my_booking():
    booking = get_my_booking("G001")

    assert booking is not None
    assert booking["guest_name"] == "Rahul Sharma"
    assert booking["room_number"] == "305"


def test_guest_cannot_access_another_booking():
    booking = get_my_booking("G999")

    assert booking is None


def test_checkout_updates_booking():
    result = update_booking_status(
        guest_id="G001",
        action="CHECK_OUT",
        checkout_date="2026-12-05",
        checkout_time="07:00"
    )

    assert result["success"] is True
    assert result["booking"]["booking_status"] == "CHECKED_OUT"


def test_already_checked_out_guest_cannot_checkout_again():
    result = update_booking_status(
        guest_id="G003",
        action="CHECK_OUT",
        checkout_date="2026-12-04",
        checkout_time="07:00"
    )

    assert result["success"] is False
    assert result["message"] == "Check-out is allowed only for checked-in guests."
