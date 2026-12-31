"""Pipecat and Plivo wiring for the call record, reply times, language follow and hand-over.

Needs pipecat installed (the pure logic lives in calllog.py, langfollow.py and handover.py).
agent.py uses: LangFollow (a pipeline stage), latency_observer, transfer, finish, plivo_caller, add_routes.
"""
import json
import logging
import os
from urllib.parse import parse_qs

import aiohttp
from fastapi import Request
from fastapi.responses import Response
from pipecat.frames.frames import LLMMessagesAppendFrame, TranscriptionFrame, TTSUpdateSettingsFrame
from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.transcriptions.language import Language

import calllog as C
import bookguard as B
import handover as H
import langfollow as L
import prompt as P

PIPECAT_LANG = {"te": Language.TE, "hi": Language.HI, "en": Language.EN}
log = logging.getLogger("botbhai.voice")


class LangFollow(FrameProcessor):
    """Sits right after speech-to-text. On every finished caller turn it asks the follower; on a switch
    it sends the new language to the voice service, ahead of the turn, so the reply is spoken in it."""

    def __init__(self, call: C.CallLog, start: str = "en", settings_cls=None, **kwargs):
        super().__init__(**kwargs)
        self._call, self._follower, self._settings_cls = call, L.LanguageFollower(start), settings_cls

    async def process_frame(self, frame, direction):
        await super().process_frame(frame, direction)
        if isinstance(frame, TranscriptionFrame) and direction == FrameDirection.DOWNSTREAM:
            before = self._follower.lang
            new = self._follower.update(frame.text)
            if new:
                self._call.event("language", **{"from": before, "to": new})
                if self._settings_cls:
                    await self.push_frame(TTSUpdateSettingsFrame(delta=self._settings_cls(language=PIPECAT_LANG[new])), direction)
                await self.push_frame(LLMMessagesAppendFrame(messages=[{"role": "system", "content": L.HINT[new]}], run_llm=False), direction)
        await self.push_frame(frame, direction)


def guard(cfg: dict | None = None, now=None) -> B.BookGuard:
    return B.BookGuard(now, {f["field"]: f["choices"] for f in P.booking_fields(cfg) if f["choices"]} if cfg else None)


async def stopped(guard_: B.BookGuard, args: dict, messages: list, call: C.CallLog, params) -> bool:
    """True when the guard held a booking back; the model has then already been told why."""
    stop = guard_.check(args, B.last_caller(messages))
    if stop:
        call.event("book_stopped", why=stop.get("why") or "same booking sent again")
        await params.result_callback(stop)
    return bool(stop)


def latency_observer(call: C.CallLog) -> UserBotLatencyObserver:
    """Pipecat measures caller-went-quiet to our-first-sound; we keep every value on the call record."""
    obs = UserBotLatencyObserver()

    @obs.event_handler("on_latency_measured")
    async def _measured(_obs, seconds):
        call.replied_in(seconds)

    return obs


def plivo_caller(body: bytes) -> str:
    """The caller's number from Plivo's answer webhook (form field From), digits only, at most 15."""
    try:
        raw = parse_qs(body.decode("utf-8", "replace")).get("From", [""])[0]
    except Exception:  # a broken body must not stop the call from being answered
        raw = ""
    return "".join(ch for ch in raw if ch.isdigit())[:15]


async def transfer(http: aiohttp.ClientSession, call_uuid: str, client_id: str, why: str = "asked") -> bool:
    """Ask Plivo to move the live call to /plivo/transfer (which rings the owner). False if it could not."""
    auth_id, token, host = os.getenv("PLIVO_AUTH_ID", ""), os.getenv("PLIVO_AUTH_TOKEN", ""), os.getenv("PUBLIC_HOST", "")
    try:
        url, body = H.transfer_request(auth_id, call_uuid, host, client_id, os.getenv("VOICE_SERVER_KEY", ""), why)
        async with http.post(url, auth=aiohttp.BasicAuth(auth_id, token), json=body, timeout=aiohttp.ClientTimeout(total=8)) as r:
            return r.status < 300
    except ValueError as e:  # no Plivo keys or an Exotel call: nothing to transfer with, the caller gets a callback
        log.warning("no transfer: %s", e)
        return False
    except Exception:  # a network blip must not break the call either
        log.exception("transfer")
        return False


async def finish(call: C.CallLog, context_messages: list, business: str, notify=None) -> dict:
    """End of call: final transcript from the model's context, summary to the log, short note to the owner.
    `notify(text)` is awaited when given. The log line has no transcript and only a masked number."""
    call.set_lines(C.lines_from_context(context_messages))
    summary = call.summary()
    log.info("call %s", json.dumps(summary, ensure_ascii=False))
    if notify:
        try:
            await notify(call.owner_note(business))
        except Exception:
            log.exception("owner note")
    return summary


def add_routes(app, load_client):
    """/plivo/transfer: Plivo fetches this when a call is handed over. `load_client(id)` returns the row or None."""

    @app.post("/plivo/transfer")
    async def plivo_transfer(request: Request):
        q = request.query_params
        if not H.signed_ok(os.getenv("VOICE_SERVER_KEY", ""), q.get("client", ""), q.get("call", ""), q.get("sig", "")):
            return Response(status_code=403)  # only links we signed may read the owner's number
        client = await load_client(q.get("client", ""))
        cfg = (client or {}).get("config") or {}
        step = H.plan(cfg, str(cfg.get("voice_language") or "en")[:2], request.query_params.get("why", "asked"))
        try:
            xml = H.dial_xml(step["to"], H.SAY["down" if step["reason"] == "fault" else "transfer"]["en"], cfg.get("voice_number", ""))
        except ValueError:  # no owner number on file: say so and end, never dial a guess
            xml = H.fallback_xml({})
        return Response(content=xml, media_type="application/xml")
