import asyncio
import json
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("approved", [False, True])
def test_approval_continues_with_active_client(monkeypatch, approved):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    from backend.agent import agent

    calls = []
    model_inputs = []

    class FakeMcpClient:
        def __init__(self, _params):
            self.active = False

        async def __aenter__(self):
            self.active = True
            return self

        async def __aexit__(self, *args):
            self.active = False

        async def list_tools(self):
            if not self.active:
                raise RuntimeError("Client must be used within an async context manager")
            return SimpleNamespace(tools=[
                SimpleNamespace(name=name, description="", inputSchema={"type": "object", "properties": {}})
                for name in ("get_my_booking", "update_booking_status")
            ])

        async def call_tool(self, name, arguments):
            if not self.active:
                raise RuntimeError("Client must be used within an async context manager")
            calls.append((name, arguments))
            return SimpleNamespace(structuredContent={"success": True, "message": "Updated"})

    class FakeOpenAI:
        def __init__(self, **kwargs):
            self.responses = self

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def create(self, **kwargs):
            model_inputs.append(list(kwargs["input"]))
            return SimpleNamespace(output=[], output_text="Finished")

    monkeypatch.setattr(agent, "Client", FakeMcpClient)
    monkeypatch.setattr(agent, "AsyncOpenAI", FakeOpenAI)
    session_id = f"approval-test-{approved}"
    arguments = {"action": "CHECK_IN"}
    monkeypatch.setitem(agent.pending_approvals, session_id, {
        "input_items": [{"role": "user", "content": "Check me in"}],
        "call_id": "call-test",
        "tool_arguments": arguments,
    })

    result = asyncio.run(agent.resolve_pending_approval(session_id, approved))

    assert result == {"status": "completed", "message": "Finished"}
    assert calls == ([("update_booking_status", arguments)] if approved else [])
    output = model_inputs[0][-1]
    assert output["type"] == "function_call_output"
    assert output["call_id"] == "call-test"
    assert json.loads(output["output"])["success"] is approved
    assert session_id not in agent.pending_approvals
