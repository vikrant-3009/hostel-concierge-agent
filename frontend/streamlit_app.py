import asyncio
import sys
import uuid
from pathlib import Path

import streamlit as st

PROJECT_ROOT = str(Path(__file__).resolve().parents[1])
if PROJECT_ROOT not in sys.path:
  sys.path.insert(0, PROJECT_ROOT)

from backend.agent.agent import (
    run_agent,
    resolve_pending_approval
)


# --------------------------------------------------
# Page configuration
# --------------------------------------------------

st.set_page_config(
    page_title="Sunrise Hostel Concierge",
    page_icon="🏨",
    layout="centered"
)

st.title("🏨 Sunrise Hostel Concierge")
st.caption("Your personal hostel assistant")


# --------------------------------------------------
# Session initialization
# --------------------------------------------------

if "session_id" not in st.session_state:
  st.session_state.session_id = str(uuid.uuid4())

if "messages" not in st.session_state:
  st.session_state.messages = []

if "pending_approval" not in st.session_state:
  st.session_state.pending_approval = None


# --------------------------------------------------
# Guest information
# --------------------------------------------------

with st.sidebar:
  st.subheader("Guest Information")
  st.write("**Name:** Rahul Sharma")
  st.write("**Guest ID:** G001")
  st.write("**Room:** 305")
  st.caption("Demo guest account")


# --------------------------------------------------
# Process agent response
# --------------------------------------------------


def handle_agent_result(result):
  if result["status"] == "approval_required":
    st.session_state.pending_approval = result["approval"]
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["message"]
    })
  else:
    st.session_state.pending_approval = None
    st.session_state.messages.append({
        "role": "assistant",
        "content": result["message"]
    })


# --------------------------------------------------
# Display conversation
# --------------------------------------------------


for message in st.session_state.messages:
  with st.chat_message(message["role"]):
    st.write(message["content"])

# --------------------------------------------------
# Human approval interface
# --------------------------------------------------

pending = st.session_state.pending_approval

if pending:
  st.divider()
  st.subheader("Booking Change Approval Required")

  action = pending["action"]

  if action == "CHECK_OUT":
    st.write("**Proposed action:** Check out")
    st.write(f"**Checkout date:** {pending['checkout_date']}")
    st.write(f"**Checkout time:** {pending['checkout_time']}")

  elif action == "CHECK_IN":
    st.write("**Proposed action:** Check in")

  st.warning(
      "Please review this action. Your booking will only be "
      "updated if you approve it."
  )

  col1, col2 = st.columns(2)

  with col1:
    approve_clicked = st.button(
        "Approve",
        type="primary",
        use_container_width=True
    )

  with col2:
    reject_clicked = st.button(
        "Reject",
        use_container_width=True
    )

  if approve_clicked or reject_clicked:
    approved = approve_clicked
    with st.spinner("Processing your decision..."):
      result = asyncio.run(
          resolve_pending_approval(
              session_id=st.session_state.session_id,
              approved=approved
          )
      )
      handle_agent_result(result)
    st.rerun()

# --------------------------------------------------
# Chat input
# --------------------------------------------------

user_message = st.chat_input(
    "Ask me about your booking...",
    disabled=st.session_state.pending_approval is not None
)

if user_message:
  st.session_state.messages.append({
      "role": "user",
      "content": user_message
  })

  with st.spinner("Thinking..."):
    result = asyncio.run(
        run_agent(
            user_message=user_message,
            session_id=st.session_state.session_id
        )
    )
    handle_agent_result(result)

  st.rerun()
