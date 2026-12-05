
import os
from pathlib import Path

from dotenv import load_dotenv
from mcp.server.mcpserver import MCPServer

from mcp_server.booking_service import (
    get_my_booking as fetch_booking,
    update_booking_status as change_booking_status
)


# Load configuration from the project's .env file
PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Trusted application context for the current demo session
GUEST_ID = os.getenv("DEMO_GUEST_ID")

if not GUEST_ID:
  raise RuntimeError("DEMO_GUEST_ID is missing from the .env file")


# Create MCP server
mcp = MCPServer("Sunrise Hostel Concierge")


@mcp.tool()
def get_my_booking() -> dict:
  """
  Retrieve the booking details of the currently logged-in guest.

  The guest identity comes from trusted server configuration.
  The caller cannot provide another guest's ID.
  """
  booking = fetch_booking(GUEST_ID)

  if booking is None:
    return {
        "success": False,
        "message": "No booking found for the logged-in guest."
    }

  return {
      "success": True,
      "booking": booking
  }


@mcp.tool()
def update_booking_status(
    action: str,
    checkout_date: str = "",
    checkout_time: str = ""
) -> dict:
  """
  Update the current guest's booking status.

  Supported actions: CHECK_IN and CHECK_OUT.

  Checkout requires a date and time in YYYY-MM-DD and HH:MM format.
  The agent application must obtain human approval before calling
  this tool for any status change.
  """
  return change_booking_status(
      guest_id=GUEST_ID,
      action=action,
      checkout_date=checkout_date or None,
      checkout_time=checkout_time or None
  )


if __name__ == "__main__":
  mcp.run(transport="stdio")
