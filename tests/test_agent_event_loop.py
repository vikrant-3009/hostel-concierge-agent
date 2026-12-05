import asyncio
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
from types import SimpleNamespace


def test_agent_handles_separate_event_loops(monkeypatch):
    class ResponseHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            body = json.dumps({
                "id": "resp_test",
                "object": "response",
                "created_at": 0,
                "status": "completed",
                "model": "test",
                "output": [{
                    "id": "msg_test",
                    "type": "message",
                    "role": "assistant",
                    "status": "completed",
                    "content": [{"type": "output_text", "text": "Hello", "annotations": []}],
                }],
            }).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            pass

    class FakeMcpClient:
        def __init__(self, _params):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def list_tools(self):
            return SimpleNamespace(tools=[
                SimpleNamespace(name=name, description="", inputSchema={"type": "object", "properties": {}})
                for name in ("get_my_booking", "update_booking_status")
            ])

    server = ThreadingHTTPServer(("127.0.0.1", 0), ResponseHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        monkeypatch.setenv("OPENAI_API_KEY", "test-key")
        monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1")
        from backend.agent import agent
        monkeypatch.setattr(agent, "OPENAI_API_KEY", "test-key")
        monkeypatch.setattr(agent, "Client", FakeMcpClient)

        first = asyncio.run(agent.run_agent("Hello", "event-loop-test"))
        second = asyncio.run(agent.run_agent("Another question", "event-loop-test"))
        assert first["message"] == "Hello"
        assert second["message"] == "Hello"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
