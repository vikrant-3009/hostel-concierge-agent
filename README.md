# Sunrise Hostel Concierge Agent

[![M8ven Score](https://m8ven.ai/badge/mcp/vikrant-3009-hostel-concierge-agent-vyu68p?v=990bf7f4bd5aa90cf853a992a3ad711d)](https://m8ven.ai/mcp/vikrant-3009-hostel-concierge-agent-vyu68p?s=readme)

## 1. Project Overview

Sunrise Hostel Concierge is a single-agent AI application that helps logged-in hostel guests with booking information, check-in, and checkout requests.

The application uses an OpenAI model to understand guest requests, an MCP server to expose booking operations as tools, and Streamlit to provide a chat interface.

Sensitive booking updates require explicit human approval before execution.

## 2. Features

- **Booking lookup:** Retrieve the logged-in guest's room, check-in date, checkout date, and booking status.
- **Check-in and checkout:** Request booking status changes through the AI agent.
- **Human approval:** Require the guest to approve or reject a proposed booking change.
- **Guest context security:** Restrict booking operations to the guest configured by the application.
- **Session memory:** Retain conversation history during an active application session.
- **Agent loop:** Allow the model to request MCP tools, process their results, and generate a final response.
- **Iteration limit:** Restrict the agent loop to a maximum of five iterations.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| LLM | OpenAI API |
| Agent | Custom Python agent loop |
| Tool integration | Model Context Protocol (MCP) |
| Backend | Python |
| Frontend | Streamlit |
| Mock data storage | JSON |
| Testing | Pytest |

## 4. Project Structure

```text
hostel-concierge-agent/
│
├── backend/
│   └── agent/
│       ├── agent.py
│       └── memory.py
│
├── frontend/
│   └── streamlit_app.py
│
├── mcp_server/
│   ├── booking_service.py
│   └── server.py
│
├── mcp_client/
│   └── client.py
│
├── data/
│   └── bookings.json
│
├── tests/
│   └── test_booking_service.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 5. Prerequisites

- Python 3.10 or later
- OpenAI API key
- Internet connectivity for OpenAI API access

## 6. Setup Instructions

Clone the repository:

```bash
git clone <repository-url>
cd hostel-concierge-agent
```

Create and activate a virtual environment:

```bash
python -m venv venv
```

Windows:

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root using `.env.example`:

```env
OPENAI_API_KEY=your_openai_api_key
OPENAI_MODEL=gpt-4.1-mini
DEMO_GUEST_ID=G001
```

Replace the API key placeholder with a valid OpenAI API key.

## 7. Running the Application

From the project root, execute:

```bash
streamlit run frontend/streamlit_app.py
```

Open the local URL displayed by Streamlit in your browser.

The MCP server is started by the agent when it needs to execute booking tools.

## 8. Demo Scenarios

| Scenario | Expected behavior |
|---|---|
| R1 – Booking lookup | Displays the logged-in guest's booking information |
| R2 – Checkout request | Requests human approval before updating booking status |
| R3 – Unauthorized access | Denies access to another guest's booking |
| R4 – Out-of-scope request | Politely declines unrelated requests |

## 9. Running Tests

Execute the automated tests from the project root:

```bash
pytest -v
```

## 10. Assumptions and Limitations

- The application uses mock booking records stored in a JSON file.
- The demo uses a fixed guest identity configured through `DEMO_GUEST_ID`.
- The assignment uses a fixed demo date of December 4, 2026, for relative-date interpretation.
- Session memory is maintained in application memory and is cleared when the application process restarts.
- The application is a single-agent demonstration and is not intended for production deployment.
- Booking operations are limited to the tools exposed by the MCP server.

## 11. Security and Approval

- The guest identity is supplied by the application rather than requested from the LLM.
- MCP booking tools do not accept a guest ID supplied by the model.
- Booking changes are executed only after explicit approval from the guest.
- Rejected actions do not update booking records.
- The agent loop has a configured maximum iteration count.
