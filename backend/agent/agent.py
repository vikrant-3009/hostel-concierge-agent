
import os
import sys
import json
import asyncio
import traceback
import re
from pathlib import Path
from backend.agent.memory import (
    get_session_history,
    save_session_history
)
from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp import Client, StdioServerParameters


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

load_dotenv(PROJECT_ROOT / ".env")

OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not OPENAI_API_KEY:
  raise RuntimeError("OPENAI_API_KEY is missing from .env")

MAX_ITERATIONS = 5

# Holds actions waiting for approval, separately for each session.
pending_approvals = {}


# --------------------------------------------------
# Agent instructions
# --------------------------------------------------

SYSTEM_PROMPT = """
You are the Sunrise Hostel Concierge Agent.

The fixed demo date is "2026-12-04".

Your responsibilities:
1. Help guests with their own booking information.
2. Help with check-in and checkout questions.
3. Politely decline unrelated requests.

Rules:
- The application provides the logged-in guest identity.
- Use get_my_booking to retrieve booking information.
- Never ask the guest for their guest ID or room number.
- Never invent booking details.
- Do not access another guest's booking.
- Use update_booking_status only when the guest explicitly requests a check-in or checkout action.
- For checkout requests, resolve relative dates using the fixed demo date, not the computer's current date.
- If checkout date or time is missing, ask the guest to clarify.
- Never claim an action is completed before the application confirms it.
- Keep responses short and easy to understand.
"""


# --------------------------------------------------
# MCP tool handling
# --------------------------------------------------

def convert_mcp_tool_to_openai(tool):
  """Convert an MCP tool definition into an OpenAI function tool."""

  schema = (
      getattr(tool, "inputSchema", None)
      or getattr(tool, "input_schema", None)
      or {
          "type": "object",
          "properties": {}
      }
  )

  return {
      "type": "function",
      "name": tool.name,
      "description": tool.description or "",
      "parameters": schema
  }


def get_tool_result_text(result):
  """Convert an MCP tool result into text for OpenAI."""

  structured = (
      getattr(result, "structuredContent", None)
      or getattr(result, "structured_content", None)
  )

  if structured is not None:
    return json.dumps(structured, default=str)

  content_parts = []

  for item in getattr(result, "content", []):
    item_text = getattr(item, "text", None)
    if item_text:
      content_parts.append(item_text)

  if content_parts:
    return "\n".join(content_parts)

  return json.dumps(
      result.model_dump(mode="json"),
      default=str
  )


def extract_requested_room(message):
  """
  Extract the requested room number from a message.
  Args:
      message (str): The user message to parse.
  Returns:
      str or None: The extracted room number if found, otherwise None.
  """
  match = re.search(
      r"\broom\s+(\d{3})\b",
      message,
      re.IGNORECASE
  )
  return match.group(1) if match else None


def create_mcp_server_parameters() -> StdioServerParameters:
  """
  Creates the MCP server parameters for the client.
  Returns:
      StdioServerParameters: The parameters required to start the MCP server.
  """
  return StdioServerParameters(
      command=sys.executable,
      args=["-m", "mcp_server.server"],
      cwd=str(PROJECT_ROOT)
  )


async def get_openai_tools(mcp_client):
  """
  Retrieves the OpenAI-compatible tools from the MCP client.
  Args:
      mcp_client: The MCP client instance.
  Returns:
      list: A list of OpenAI-compatible tools.
  """
  tools_result = await mcp_client.list_tools()

  available_tools = [
      tool for tool in tools_result.tools
      if tool.name in (
          "get_my_booking",
          "update_booking_status"
      )
  ]

  if len(available_tools) != 2:
    raise RuntimeError(
        "Expected both booking tools from the MCP server."
    )

  return [
      convert_mcp_tool_to_openai(tool)
      for tool in available_tools
  ]


# --------------------------------------------------
# Agent loop
# --------------------------------------------------

async def continue_agent(input_items, session_id, mcp_client):
  """Continue the agent loop for handling user input and tool execution.

  Args:
      input_items (list): The list of input items for the agent.
      session_id (str): The session ID for tracking the conversation.
      mcp_client: The client for interacting with the MCP service.

  Returns:
      dict: The result of the agent loop, including status and messages.
  """
  openai_tools = await get_openai_tools(mcp_client)

  for _ in range(MAX_ITERATIONS):
    async with AsyncOpenAI(api_key=OPENAI_API_KEY) as openai_client:
      response = await openai_client.responses.create(
          model=OPENAI_MODEL,
          instructions=SYSTEM_PROMPT,
          input=input_items,
          tools=openai_tools,
          tool_choice="auto"
      )

    function_calls = [
        item for item in response.output
        if item.type == "function_call"
    ]

    # The model has produced its final answer.
    if not function_calls:
      input_items.extend(response.output)
      save_session_history(session_id, input_items)
      return {
          "status": "completed",
          "message": (
              response.output_text
              or "I couldn't generate a response. Please try again."
          )
      }

    # Preserve the model's function-call output.
    input_items.extend(response.output)

    for function_call in function_calls:

      tool_name = function_call.name
      tool_arguments = json.loads(
          function_call.arguments or "{}"
      )

      # Pause here and wait for frontend approval.
      if tool_name == "update_booking_status":

        action = tool_arguments.get("action")
        checkout_date = tool_arguments.get("checkout_date")
        checkout_time = tool_arguments.get("checkout_time")

        if action not in ("CHECK_IN", "CHECK_OUT"):
          tool_output = json.dumps({
              "success": False,
              "message": "Invalid booking action."
          })

        elif action == "CHECK_OUT" and (
            not checkout_date or not checkout_time
        ):
          tool_output = json.dumps({
              "success": False,
              "message": "Checkout date and time are required."
          })

        else:
          pending_approvals[session_id] = {
              "input_items": input_items,
              "call_id": function_call.call_id,
              "tool_arguments": tool_arguments
          }

          return {
              "status": "approval_required",
              "message": "Please review and approve this booking change.",
              "approval": {
                  "action": action,
                  "checkout_date": checkout_date,
                  "checkout_time": checkout_time
              }
          }

      elif tool_name == "get_my_booking":
        tool_result = await mcp_client.call_tool(
            "get_my_booking",
            {}
        )
        tool_output = get_tool_result_text(tool_result)

      else:
        tool_output = json.dumps({
            "success": False,
            "message": "This tool is not available."
        })

      input_items.append({
          "type": "function_call_output",
          "call_id": function_call.call_id,
          "output": tool_output
      })

  return {
      "status": "completed",
      "message": (
          "I reached the maximum number of agent iterations. "
          "Please try a simpler request."
      )
  }


# --------------------------------------------------
# Start agent request
# --------------------------------------------------


async def run_agent(user_message: str, session_id: str = "demo-session"):
  """
  Runs the agent with the given user message and session ID.
  Args:
      user_message (str): The message from the user.
      session_id (str, optional): The session ID for tracking conversation history. Defaults to "demo-session".
  Returns:
      dict: The agent's response, including status and message.
  """
  server_parameters = create_mcp_server_parameters()

  async with Client(server_parameters) as mcp_client:

      # Check requests containing a specific room number.
    requested_room = extract_requested_room(user_message)

    if requested_room:
      result = await mcp_client.call_tool(
          "get_my_booking",
          {}
      )

      booking_data = json.loads(get_tool_result_text(result))
      own_booking = booking_data.get("booking")

      if not own_booking:
        return {
            "status": "completed",
            "message": "I couldn't find a booking for your account."
        }

      if requested_room != own_booking["room_number"]:
        return {
            "status": "completed",
            "message": (
                "Sorry, I can only access the booking associated "
                "with your logged-in account."
            )
        }

    history = get_session_history(session_id)
    input_items = list(history)

    input_items.append({
        "role": "user",
        "content": user_message
    })

    return await continue_agent(
        input_items,
        session_id,
        mcp_client
    )


# --------------------------------------------------
# Resolve frontend approval
# --------------------------------------------------


async def resolve_pending_approval(session_id: str, approved: bool):
  """
  Resolves a pending approval request for a given session.

  Args:
      session_id (str): The session ID associated with the approval request.
      approved (bool): Whether the approval was granted or not.

  Returns:
      dict: The result of the approval resolution.
  """

  pending = pending_approvals.pop(session_id, None)

  if not pending:
    return {
        "status": "completed",
        "message": "There is no pending booking approval."
    }

  async with Client(create_mcp_server_parameters()) as mcp_client:
    if approved:
      tool_result = await mcp_client.call_tool("update_booking_status", pending["tool_arguments"])
      tool_output = get_tool_result_text(tool_result)
    else:
      tool_output = json.dumps({
          "success": False,
          "message": (
              "The guest rejected the proposed action. "
              "No booking changes were made."
          )
      })
    input_items = pending["input_items"]
    input_items.append({
        "type": "function_call_output",
        "call_id": pending["call_id"],
        "output": tool_output
    })

    return await continue_agent(
        input_items,
        session_id,
        mcp_client
    )

# --------------------------------------------------
# Optional terminal testing
# --------------------------------------------------


async def main():
  print("Sunrise Hostel Concierge Agent")
  print("--------------------------------")
  print("Type 'exit' to end the conversation.\n")

  session_id = "demo-session"

  while True:
    user_message = input("\nGuest: ").strip()

    if user_message.lower() == "exit":
      print("Conversation ended.")
      break

    if not user_message:
      continue

    try:
      answer = await run_agent(user_message, session_id=session_id)

      if answer["status"] == "approval_required":
        print("\nApproval required:", answer["approval"])
        decision = input("Approve? (yes/no): ").strip().lower()
        answer = await resolve_pending_approval(session_id, approved=(decision == "yes"))

      print("\nAgent:", answer, "\n")

    except Exception as error:
      print("\nAgent error:")
      traceback.print_exception(type(error), error, error.__traceback__)


if __name__ == "__main__":
  asyncio.run(main())
