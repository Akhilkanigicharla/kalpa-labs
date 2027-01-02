# Run: python3 voice/test_agent.py  (no network, no keys)
import asyncio
import json
import os
import sys
import unittest
from unittest.mock import patch

# Stub heavy optional dependencies so this module imports with stdlib only.
import types as _types


def _stub(name, attrs=None):
    if name in sys.modules:
        return sys.modules[name]
    mod = _types.ModuleType(name)
    if attrs:
        for k, v in attrs.items():
            setattr(mod, k, v)
    sys.modules[name] = mod
    return mod


_stub("aiohttp", {
    "ClientSession": object,
    "BasicAuth": object,
    "FormData": object,
})

for _mod, _attrs in {
    "pipecat": {},
    "pipecat.adapters": {},
    "pipecat.adapters.schemas": {},
    "pipecat.adapters.schemas.function_schema": {"FunctionSchema": object},
    "pipecat.adapters.schemas.tools_schema": {"ToolsSchema": object},
    "pipecat.frames.frames": {"TTSSpeakFrame": object},
    "pipecat.pipeline.pipeline": {"Pipeline": object},
    "pipecat.pipeline.runner": {"PipelineRunner": object},
    "pipecat.pipeline.worker": {"PipelineParams": object, "PipelineWorker": object},
    "pipecat.processors.aggregators.llm_context": {"LLMContext": object},
    "pipecat.processors.aggregators.llm_response_universal": {"LLMContextAggregatorPair": object},
    "pipecat.runner.utils": {"_create_telephony_transport": object, "parse_telephony_websocket": object},
    "pipecat.services.groq.llm": {"GroqLLMService": object},
    "pipecat.services.sarvam.stt": {"SarvamSTTService": object},
    "pipecat.services.sarvam.tts": {"SarvamTTSService": object},
    "pipecat.transports.websocket.fastapi": {"FastAPIWebsocketParams": object},
    "recorded_tts": {},
    "callhooks": {"add_routes": lambda *a, **k: None},  # needs pipecat; its own tests are test_callhooks.py
}.items():
    _stub(_mod, _attrs)

# fastapi: real if available, otherwise a minimal fake sufficient for unit tests.
try:
    import fastapi  # noqa: F401
    from fastapi import responses as _fastapi_responses  # noqa: F401
except Exception:
    class _FakeResponse:
        def __init__(self, content=None, status_code=200, media_type=None):
            self.content = content
            self.status_code = status_code
            self.media_type = media_type

    class _FakeJSONResponse(_FakeResponse):
        def __init__(self, content, status_code=200):
            super().__init__(content=content, status_code=status_code)

        def json(self):
            return self.content

    class _FakeFastAPI:
        def __init__(self, **kwargs):
            self.routes = {}

        def get(self, path):
            def _decorator(fn):
                self.routes[("GET", path)] = fn
                return fn
            return _decorator

        def post(self, path):
            def _decorator(fn):
                self.routes[("POST", path)] = fn
                return fn
            return _decorator

        def websocket(self, path):
            def _decorator(fn):
                self.routes[("WS", path)] = fn
                return fn
            return _decorator

        def on_event(self, event):
            def _decorator(fn):
                return fn
            return _decorator

    _stub("fastapi", {
        "FastAPI": _FakeFastAPI,
        "Request": object,
        "WebSocket": object,
        "Response": _FakeResponse,
        "JSONResponse": _FakeJSONResponse,
    })
    _stub("fastapi.responses", {
        "Response": _FakeResponse,
        "JSONResponse": _FakeJSONResponse,
    })

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import agent  # noqa: E402


def _body(resp):
    if hasattr(resp, "json"):
        return resp.json()
    return json.loads(resp.body)


class TestHealth(unittest.TestCase):
    def test_healthy_ping_returns_200_ok(self):
        async def ping():
            return None

        status, body = asyncio.run(agent.check_health(db_ping_fn=ping, timeout_sec=3.0))
        self.assertEqual(status, 200)
        self.assertEqual(body, {"status": "ok"})

    def test_probe_exception_returns_503(self):
        async def ping():
            raise RuntimeError("connection refused")

        status, body = asyncio.run(agent.check_health(db_ping_fn=ping, timeout_sec=3.0))
        self.assertEqual(status, 503)
        self.assertEqual(body["status"], "unhealthy")
        self.assertIn("connection refused", body["error"])

    def test_probe_timeout_returns_503(self):
        async def ping():
            await asyncio.sleep(4)  # exceeds the 3.0 s timeout

        status, body = asyncio.run(agent.check_health(db_ping_fn=ping, timeout_sec=3.0))
        self.assertEqual(status, 503)
        self.assertEqual(body["status"], "unhealthy")
        self.assertIn("Timeout", body["error"])

    def test_endpoint_healthy(self):
        async def ping():
            return None

        with patch.object(agent, "db_ping", new=ping):
            resp = asyncio.run(agent.health())
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(_body(resp), {"status": "ok"})

    def test_endpoint_probe_failure(self):
        async def ping():
            raise RuntimeError("down")

        with patch.object(agent, "db_ping", new=ping):
            resp = asyncio.run(agent.health())
        self.assertEqual(resp.status_code, 503)
        body = _body(resp)
        self.assertEqual(body["status"], "unhealthy")
        self.assertIn("down", body["error"])

    def test_endpoint_probe_timeout(self):
        async def ping():
            await asyncio.sleep(4)  # exceeds the 3.0 s timeout

        with patch.object(agent, "db_ping", new=ping):
            resp = asyncio.run(agent.health())
        self.assertEqual(resp.status_code, 503)
        body = _body(resp)
        self.assertEqual(body["status"], "unhealthy")
        self.assertIn("Timeout", body["error"])


if __name__ == "__main__":
    unittest.main()
