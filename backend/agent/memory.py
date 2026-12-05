# Stores conversation history for active sessions.
# Data is cleared when the application restarts.

_sessions = {}


def get_session_history(session_id):
    return _sessions.get(session_id, [])


def save_session_history(session_id, history):
    _sessions[session_id] = history
