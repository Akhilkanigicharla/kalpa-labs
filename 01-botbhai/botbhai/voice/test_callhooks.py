# Run in a venv with voice/requirements.txt:  cd voice && python test_callhooks.py   (no network, no API keys)
import asyncio
import os

os.environ.setdefault("VOICE_SERVER_KEY", "test-key")
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pipecat.frames.frames import LLMMessagesAppendFrame, TranscriptionFrame, TTSUpdateSettingsFrame
from pipecat.services.sarvam.tts import SarvamTTSService
from pipecat.tests.utils import run_test
from pipecat.transcriptions.language import Language

import calllog as C
import callhooks as K
import handover as H


def heard(text):
    return TranscriptionFrame(text=text, user_id="caller", timestamp="t")


async def follow():
    call = C.CallLog("c-1", "919876543210", "en")
    stage = K.LangFollow(call, "en", SarvamTTSService.Settings)
    down, _ = await run_test(stage, frames_to_send=[heard("I want a haircut tomorrow please"), heard("నాకు రేపు హెయిర్ స్పా కావాలి"), heard("ok")],
                             expected_down_frames=[TranscriptionFrame, TTSUpdateSettingsFrame, LLMMessagesAppendFrame, TranscriptionFrame, TranscriptionFrame])
    switch = down[1]
    assert switch.delta.language == Language.TE, switch.delta
    assert call.lang == "te" and call.langs == ["en", "te"] and call.events == [{"kind": "language", "from": "en", "to": "te"}]
    quiet = K.LangFollow(C.CallLog("c-1"), "te", None)  # speech-to-speech engine: record the switch, send no voice setting
    down, _ = await run_test(quiet, frames_to_send=[heard("मुझे कल बाल कटवाने हैं")], expected_down_frames=[LLMMessagesAppendFrame, TranscriptionFrame])
    assert "Devanagari" in down[0].messages[0]["content"] and down[0].run_llm is False, "the model is told the new language and its script"
    print("  ✓ language follow: a Telugu turn sends the new voice language ahead of the turn; English and 'ok' send nothing")


async def timing_and_finish():
    call = C.CallLog("c-1", "919876543210")
    obs = K.latency_observer(call)
    for seconds in (0.9, 1.4):
        await obs._call_event_handler("on_latency_measured", seconds)
    await asyncio.sleep(0.05)  # handlers run as tasks
    assert call.reply_ms == [900, 1400], call.reply_ms
    sent = []

    async def notify(text):
        sent.append(text)

    ctx = [{"role": "system", "content": "rules"}, {"role": "assistant", "content": "Good morning!"}, {"role": "user", "content": "Price entha?"}]
    summary = await K.finish(call, ctx, "Glow Studio", notify)
    assert summary["outcome"] == "info" and summary["reply_ms_p50"] == 900 and summary["caller"] == "********3210", summary
    assert call.lines == [("agent", "Good morning!"), ("caller", "Price entha?")] and "9876543210" not in sent[0], sent

    async def broken(_text):
        raise RuntimeError("WhatsApp down")

    assert (await K.finish(call, ctx, "Glow Studio", broken))["outcome"] == "info", "a failed owner note never breaks the hang-up"
    print("  ✓ reply time of each turn lands on the call record; the end of a call makes a summary and an owner note")


def routes():
    app = FastAPI()
    clients = {"c-1": {"config": {"transfer_number": "+91 98765 43210", "voice_number": "914012345678"}}, "c-2": {"config": {}}}

    async def load(client_id):
        return clients.get(client_id)

    K.add_routes(app, load)
    web = TestClient(app)
    good = H.sign("test-key", "c-1", "call-9")
    r = web.post(f"/plivo/transfer?client=c-1&call=call-9&why=fault&sig={good}")
    assert r.status_code == 200 and "<Number>919876543210</Number>" in r.text and "Sorry" in r.text, r.text
    assert web.post("/plivo/transfer?client=c-1&call=call-9&sig=wrong").status_code == 403
    assert web.post(f"/plivo/transfer?client=c-2&call=call-9&sig={good}").status_code == 403, "a link signed for one business does not open another"
    assert web.post("/plivo/transfer?client=c-1").status_code == 403
    r2 = web.post(f"/plivo/transfer?client=c-2&call=x1&sig={H.sign('test-key', 'c-2', 'x1')}")
    assert r2.status_code == 200 and "<Hangup/>" in r2.text and "<Number>" not in r2.text, "no number on file: never dial a guess"
    assert K.plivo_caller(b"CallUUID=abc&From=%2B919876543210&To=914012345678") == "919876543210"
    assert K.plivo_caller(b"") == "" and K.plivo_caller(b"\xff\xfe") == "" and len(K.plivo_caller(b"From=" + b"9" * 40)) == 15
    print("  ✓ hand-over link: only our signed link shows the owner's number; caller number read from Plivo's form")


async def no_keys_no_transfer():
    for name in ("PLIVO_AUTH_ID", "PLIVO_AUTH_TOKEN", "PUBLIC_HOST"):
        os.environ.pop(name, None)
    assert await K.transfer(None, "call-9", "c-1") is False, "without phone keys a transfer quietly becomes a callback"
    print("  ✓ no phone keys: the transfer says no and the caller still gets a callback")


asyncio.run(follow())
asyncio.run(timing_and_finish())
routes()
asyncio.run(no_keys_no_transfer())
print("voice call hooks tests passed")
