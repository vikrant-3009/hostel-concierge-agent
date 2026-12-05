import json
from pathlib import Path
from datetime import date, time


DEMO_DATE = date(2026, 12, 4)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "bookings.json"


def load_bookings():
  """Read all bookings from the JSON file."""
  with DATA_FILE.open("r", encoding="utf-8") as file:
    data = json.load(file)
  return data["bookings"]


def save_bookings(bookings):
  """Save updated bookings to the JSON file."""
  with DATA_FILE.open("w", encoding="utf-8") as file:
    json.dump({"bookings": bookings}, file, indent=2)


def get_my_booking(guest_id):
  """Return only the booking belonging to the logged-in guest."""
  bookings = load_bookings()

  for booking in bookings:
    if booking["guest_id"] == guest_id:
      return booking

  return None


def update_booking_status(guest_id, action, checkout_date=None, checkout_time=None):
  """
  Validate and update a guest's booking.

  This function performs the update only when called.
  Human approval will be enforced by the agent application
  before this function is invoked.
  """
  bookings = load_bookings()
  booking = next(
      (item for item in bookings if item["guest_id"] == guest_id), None)

  if booking is None:
    return {
        "success": False,
        "message": "No booking found for the logged-in guest.",
    }

  current_status = booking["booking_status"]

  if action == "CHECK_IN":
    if current_status != "BOOKED":
      return {
          "success": False,
          "message": "Check-in is allowed only for booked guests.",
      }

    if date.fromisoformat(booking["check_in_date"]) > DEMO_DATE:
      return {
          "success": False,
          "message": "Your check-in date has not arrived yet.",
      }

    booking["booking_status"] = "CHECKED_IN"
  elif action == "CHECK_OUT":
    if current_status != "CHECKED_IN":
      return {
          "success": False,
          "message": "Check-out is allowed only for checked-in guests."
      }

    if not checkout_date or not checkout_time:
      return {
          "success": False,
          "message": "Checkout date and time are required."
      }

    requested_date = date.fromisoformat(checkout_date)
    requested_time = time.fromisoformat(checkout_time)

    if requested_date < DEMO_DATE:
      return {
          "success": False,
          "message": "Checkout date cannot be before the demo date."
      }

    if requested_date > date.fromisoformat(booking["checkout_date"]):
      return {
          "success": False,
          "message": "Requested checkout cannot be later than the original checkout date."
      }

    booking["booking_status"] = "CHECKED_OUT"
    booking["actual_checkout_date"] = checkout_date
    booking["actual_checkout_time"] = checkout_time

  else:
    return {
        "success": False,
        "message": "Unsupported booking action."
    }

  save_bookings(bookings)

  return {
      "success": True,
      "message": f"Booking successfully updated to {booking['booking_status']}.",
      "booking": booking
  }
