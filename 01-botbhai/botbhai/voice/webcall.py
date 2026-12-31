"""A call you can speak to from a web page: the owner's private test of the phone agent.

Same instructions, tools, turn-taking and call record as the phone agent (agent.py), but the sound travels
over a web socket from a browser instead of a phone line, bookings are practice only (kept in memory),
and the speech parts are free stand-ins:
  WEBCALL_ENGINE=live  Google's speech-to-speech model (default)
  WEBCALL_ENGINE=trio  Groq speech-to-text + the phone agent's Groq model + Google's voice
  WEBCALL_ENGINE=echo  plays the caller's own sound back (tests only, no keys)
The free Google tier may use what it hears to improve its products, so this is for the owner's own test
voice only, never for customers (same rule as prompt.voice_engine).

Run:  WEBCALL_KEY=<24+ random characters> uvicorn webcall:app --port 8080   then open /?k=<the key>
Limits: one call at a time, WEBCALL_MAX_CALLS calls per start (6), WEBCALL_MAX_SECONDS each (480).
"""
import asyncio
import hmac
import json
import logging
import os
import pathlib
from urllib.parse import urlparse

from fastapi import FastAPI, WebSocket
from fastapi.responses import JSONResponse, Response
from pipecat.adapters.schemas.function_schema import FunctionSchema
from pipecat.adapters.schemas.tools_schema import ToolsSchema
from pipecat.frames.frames import AudioRawFrame, InputAudioRawFrame, InterruptionFrame, LLMRunFrame, OutputAudioRawFrame, OutputTransportMessageFrame, TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.frame_processor import FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport

import calllog as C
import callhooks as K
import prompt as P
import turns as T

HERE = pathlib.Path(__file__).resolve().parent
RATE = 16000  # the page sends and plays 16 kHz, 16-bit, one channel
FILES = {"/": ("webcall.html", "text/html; charset=utf-8"), "/webcall.js": ("webcall.js", "text/javascript; charset=utf-8"),
         "/webcall-worklet.js": ("webcall-worklet.js", "text/javascript; charset=utf-8")}
HEADERS = {"Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; "
                                      "worker-src 'self'; media-src 'self' blob:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
           "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Cache-Control": "no-store",
           "X-Robots-Tag": "noindex, nofollow", "Permissions-Policy": "microphone=(self), camera=(), geolocation=()"}
log = logging.getLogger("botbhai.webcall")
app = FastAPI(title="BotBhai voice test call", docs_url=None, redoc_url=None, openapi_url=None)
state = {"busy": False, "calls": 0, "taken": set(), "last": None}
SEED = "The call has just connected."  # our own first line to the speech-to-speech model; never shown as something the caller said


def key_ok(given: str) -> bool:
    key = os.getenv("WEBCALL_KEY", "")
    return len(key) >= 24 and hmac.compare_digest(key.encode(), str(given or "").encode())


class PcmSerializer(FrameSerializer):
    """Raw sound both ways, and small JSON notes to the page (reply time, bookings, stop playing)."""

    async def serialize(self, frame):
        if isinstance(frame, InterruptionFrame):
            return json.dumps({"type": "interrupt"})
        if isinstance(frame, AudioRawFrame):
            return frame.audio
        if isinstance(frame, OutputTransportMessageFrame):
            return json.dumps(frame.message, ensure_ascii=False)
        return None

    async def deserialize(self, data):
        if isinstance(data, (bytes, bytearray)) and 0 < len(data) <= 32000 and len(data) % 2 == 0:
            return InputAudioRawFrame(audio=bytes(data), sample_rate=RATE, num_channels=1)
        return None  # the page has nothing else to say to us


class Echo(FrameProcessor):
    """Test engine: sound that comes in goes straight back out; silence is not echoed."""

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, InputAudioRawFrame):
            if not any(frame.audio):
                return
            frame = OutputAudioRawFrame(audio=frame.audio, sample_rate=frame.sample_rate, num_channels=frame.num_channels)
        await self.push_frame(frame, direction)


def practice_backend(call: C.CallLog, tell, messages, cfg: dict):
    """Bookings for the test: kept in memory, first come first served, nothing sent to anyone."""
    guard = K.guard(cfg)

    async def book(params):
        a = dict(params.arguments)
        if await K.stopped(guard, a, messages(), call, params):
            return
        slot = (a.get("date"), a.get("slot"))
        if slot in state["taken"]:
            call.event("slot_taken")
            await params.result_callback({"status": "slot_taken", "say": "That time was just taken. Offer the caller another time."})
            return
        state["taken"].add(slot)
        call.event("booked", **{k: v for k, v in a.items()})
        await tell({"type": "booked", "details": a})
        result = {"status": "booked", "confirmation": ", ".join(f"{k}: {v}" for k, v in a.items())}
        guard.record(a, result)
        await params.result_callback(result)

    async def request_callback(params):
        call.event("callback", reason=params.arguments.get("reason"))
        await tell({"type": "callback", "reason": params.arguments.get("reason")})
        await params.result_callback({"status": "team will call back"})

    return {"book": book, "request_callback": request_callback}


def build(transport, cfg: dict, call: C.CallLog, engine: str):
    """(stages, context, llm or None) for the chosen engine."""
    if engine == "echo":
        return [transport.input(), Echo(), transport.output()], LLMContext(messages=[]), None
    schemas = [FunctionSchema(name=t["name"], description=t["description"], properties=t["properties"], required=t["required"]) for t in P.tools(cfg)]
    tools, google = ToolsSchema(standard_tools=schemas), os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY", "")
    if engine == "live":
        from pipecat.services.google.gemini_live.llm import GeminiLiveLLMService
        llm = GeminiLiveLLMService(api_key=google, voice_id=os.getenv("GEMINI_VOICE", "Aoede"), system_instruction=P.system_prompt(cfg), tools=tools)
        context = LLMContext(messages=[{"role": "user", "content": f'{SEED} Greet the caller by saying exactly: "{P.opening(cfg)}"'}], tools=tools)
        agg = LLMContextAggregatorPair(context, user_params=T.user_params())
        return [transport.input(), agg.user(), llm, transport.output(), agg.assistant()], context, llm
    from pipecat.services.google.tts import GeminiTTSService
    from pipecat.services.groq.llm import GroqLLMService
    from pipecat.services.groq.stt import GroqSTTService
    models = json.loads((HERE.parent / "core" / "models.json").read_text())
    stt = GroqSTTService(api_key=os.getenv("GROQ_API_KEY", ""), settings=GroqSTTService.Settings(model=models["groq_speech_to_text"]))
    llm = GroqLLMService(api_key=os.getenv("GROQ_API_KEY", ""), settings=GroqLLMService.Settings(model=models["groq_chat"]))
    tts = GeminiTTSService(api_key=google, settings=GeminiTTSService.Settings(model=os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts"), voice=os.getenv("GEMINI_VOICE", "Kore")))
    context = LLMContext(messages=[{"role": "system", "content": P.system_prompt(cfg)}], tools=tools)
    agg = LLMContextAggregatorPair(context, user_params=T.user_params())
    return [transport.input(), stt, K.LangFollow(call, T.tts_language(cfg)), agg.user(), llm, tts, transport.output(), agg.assistant()], context, llm


def same_origin(websocket: WebSocket) -> bool:
    """A browser says which page opened the socket. Only our own page may; a tool that sends no Origin still needs the key."""
    origin = websocket.headers.get("origin")
    return not origin or urlparse(origin).netloc == websocket.headers.get("host")


@app.websocket("/talk")
async def talk(websocket: WebSocket):
    if not same_origin(websocket) or not key_ok(websocket.query_params.get("k")):  # origin first, then the key (hmac.compare_digest)
        await websocket.close(code=4403)
        return
    await websocket.accept()
    if state["busy"] or state["calls"] >= int(os.getenv("WEBCALL_MAX_CALLS", "6")):
        await websocket.send_text(json.dumps({"type": "busy"}))
        await websocket.close()
        return
    state["busy"], state["calls"] = True, state["calls"] + 1
    setup = websocket.query_params.get("setup", "salon")
    cfg = P.load_setup(setup if setup in P.SETUP_DIRS else "salon")
    engine = os.getenv("WEBCALL_ENGINE", "live")
    call = C.CallLog("web-test", "", T.tts_language(cfg))
    transport = FastAPIWebsocketTransport(websocket, FastAPIWebsocketParams(
        audio_in_enabled=True, audio_out_enabled=True, audio_in_sample_rate=RATE, audio_out_sample_rate=RATE, serializer=PcmSerializer()))
    try:
        stages, context, llm = build(transport, cfg, call, engine)
        obs = K.latency_observer(call)
        task = PipelineWorker(Pipeline(stages), params=PipelineParams(audio_in_sample_rate=RATE, audio_out_sample_rate=RATE, enable_metrics=True), observers=[obs])

        async def tell(message: dict):
            await task.queue_frames([OutputTransportMessageFrame(message=message)])

        @obs.event_handler("on_latency_measured")
        async def show(_obs, seconds):
            await tell({"type": "reply_ms", "ms": int(seconds * 1000)})

        if llm:
            for name, fn in practice_backend(call, tell, context.get_messages, cfg).items():
                llm.register_function(name, fn)

        @transport.event_handler("on_client_connected")
        async def greet(_t, _c):
            if engine == "live":
                await task.queue_frames([LLMRunFrame()])
            elif engine == "trio":
                await task.queue_frames([TTSSpeakFrame(P.opening(cfg))])

        @transport.event_handler("on_client_disconnected")
        async def bye(_t, _c):
            await task.cancel()

        await asyncio.wait_for(PipelineRunner(handle_sigint=False).run(task), timeout=float(os.getenv("WEBCALL_MAX_SECONDS", "480")))
    except asyncio.TimeoutError:
        call.event("failed", reason="the test call reached its time limit")
    except Exception as e:  # shown on the page after the call, never hidden
        log.exception("web call")
        call.event("failed", reason=f"{type(e).__name__}")
    finally:
        try:
            summary = await K.finish(call, context.get_messages() if "context" in locals() else [], cfg["business"])
            state["last"] = {"summary": summary, "transcript": [{"who": w, "text": t} for w, t in call.lines if not t.startswith(SEED)], "events": call.events,
                             "owner_note": call.owner_note(cfg["business"]), "engine": engine, "reply_ms": call.reply_ms}
        finally:
            state["busy"] = False


@app.get("/summary")
async def summary(k: str = ""):
    if not key_ok(k):
        return Response(status_code=404)
    return JSONResponse(state["last"] or {"summary": None}, headers=HEADERS)


@app.get("/health")
async def health():
    return JSONResponse({"status": "ok"})


def _page(path: str):
    async def serve(k: str = ""):
        if path == "/" and not key_ok(k):
            return Response(status_code=404)  # no key, no page: the address alone shows nothing (the scripts hold no secret)
        name, kind = FILES[path]
        return Response(content=(HERE / name).read_bytes(), media_type=kind, headers=HEADERS)
    return serve


for _path in FILES:
    app.get(_path)(_page(_path))
