# Sunrise Hostel Concierge – Design Note

## 1. Why an AI Agent Instead of a Traditional Chatbot?

A traditional chatbot mainly responds with predefined messages. The Sunrise Hostel Concierge uses an AI agent because it needs to understand guest requests, decide which operation is required, call the appropriate MCP tool, process the tool result, and respond to the guest.

For example, when a guest requests checkout, the agent identifies the required booking operation and its parameters. The application then requests human approval before executing the operation.

## 2. Where Does the Agent Loop Run?

The agent loop runs in the Python backend in `backend/agent/agent.py`.

The application sends the guest's message to the OpenAI model along with the available MCP tool definitions. The model can either generate a response or request a tool call.

When a tool is requested, the application executes it through the MCP client and sends the result back to the model. This process continues until the model produces a final response or the maximum iteration limit is reached.

## 3. How Is Human Approval Enforced?

Booking status changes are treated as sensitive operations.

When the model requests `update_booking_status`, the agent does not immediately execute the MCP tool. Instead, it returns a pending approval request to the Streamlit frontend.

The guest can approve or reject the proposed action. The MCP update tool is called only after approval. If the guest rejects the request, the application returns a rejection result without changing the booking data.

## 4. How Is Guest Context Passed?

The application provides the logged-in guest identity through its configuration. The identity is configured using `DEMO_GUEST_ID`.

The MCP server uses this trusted identity when retrieving or updating booking information. The model does not receive a MCP Tool parameter that allows it to select another guest's ID.

The application also checks requests containing another room number and denies access to bookings outside the guest's own account.

## 5. Session Memory

Conversation history is maintained in application memory using `backend/agent/memory.py`. This allows the agent to refer to earlier messages within the same session.

The memory is temporary and is cleared when the application process restarts.
