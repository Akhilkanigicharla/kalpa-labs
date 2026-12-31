"""Web practice call: key gate, sound format, and one whole call through the echo engine.
Needs the voice packages (pip install -r requirements.txt). Run: python3 test_webcall.py"""
import asyncio
import json
import os

os.environ["WEBCALL_KEY"] = "k" * 32
os.environ["WEBCALL_ENGINE"] = "echo"
os.environ["WEBCALL_MAX_CALLS"] = "2"

from fastapi.testclient import TestClient
from pipecat.frames.frames import InputAudioRawFrame, InterruptionFrame, OutputAudioRawFrame, OutputTransportMessageFrame

import webcall as W

KEY = os.environ["WEBCALL_KEY"]


def test_wrong_short_or_missing_key_is_refused():
    assert W.key_ok(KEY) and not W.key_ok("") and not W.key_ok(KEY[:-1]) and not W.key_ok(None)
    os.environ["WEBCALL_KEY"] = "short"
    assert not W.key_ok("short"), "a short key must never open the page"
    os.environ["WEBCALL_KEY"] = ""
    assert not W.key_ok(""), "no key set means the page is closed"
    os.environ["WEBCALL_KEY"] = KEY


def test_sound_format_and_odd_messages_are_rejected():
    s = W.PcmSerializer()
    run = asyncio.new_event_loop().run_until_complete
    assert json.loads(run(s.serialize(InterruptionFrame()))) == {"type": "interrupt"}
    assert run(s.serialize(OutputAudioRawFrame(audio=b"\x01\x00" * 4, sample_rate=16000, num_channels=1))) == b"\x01\x00" * 4
    assert json.loads(run(s.serialize(OutputTransportMessageFrame(message={"type": "reply_ms", "ms": 640})))) == {"type": "reply_ms", "ms": 640}
    f = run(s.deserialize(b"\x02\x00" * 320))
    assert isinstance(f, InputAudioRawFrame) and f.sample_rate == 16000 and len(f.audio) == 640
    for bad in (b"", b"\x00" * 3, b"\x00" * 40000, '{"type":"anything"}', "hello"):
        assert run(s.deserialize(bad)) is None, bad[:10]


def test_closed_without_key_then_echo_call_then_call_limit():
    c = TestClient(W.app)
    assert c.get("/").status_code == 404 and c.get("/?k=wrong").status_code == 404
    page = c.get(f"/?k={KEY}")
    assert page.status_code == 200 and "You are talking to an AI" in page.text and "practice only" in page.text
    assert "default-src 'none'" in page.headers["content-security-policy"] and page.headers["x-robots-tag"].startswith("noindex")
    assert page.headers["cache-control"] == "no-store" and page.headers["referrer-policy"] == "no-referrer"
    assert c.get("/webcall.js").status_code == 200 and "registerProcessor" in c.get("/webcall-worklet.js").text
    assert c.get("/summary").status_code == 404 and c.get(f"/summary?k={KEY}").json() == {"summary": None}
    assert c.get("/health").json() == {"status": "ok"} and c.get("/docs").status_code == 404

    try:  # wrong key: the socket is refused before anything runs
        with c.websocket_connect("/talk?k=nope"):
            raise AssertionError("opened without the key")
    except AssertionError:
        raise
    except Exception:
        pass
    assert W.state["calls"] == 0
    try:  # right key, but opened by a page on another site: refused
        with c.websocket_connect(f"/talk?k={KEY}", headers={"origin": "https://elsewhere.example"}):
            raise AssertionError("opened from another site")
    except AssertionError:
        raise
    except Exception:
        pass
    assert W.state["calls"] == 0, "a refused socket must not use up a call"

    sound = b"\x10\x20" * 320  # 20 ms of sound
    with c.websocket_connect(f"/talk?k={KEY}&setup=salon") as ws:
        for _ in range(10):
            ws.send_bytes(sound)
        got = b""
        while len(got) < 3200:
            m = ws.receive()
            got += m.get("bytes") or b""
        assert set(got[0::2]) == {0x10} and set(got[1::2]) == {0x20}, "the echo must return our own sound unchanged"
    for _ in range(50):  # the record is written just after the line drops
        last = c.get(f"/summary?k={KEY}").json()
        if last.get("summary") and not W.state["busy"]:
            break
        import time; time.sleep(0.1)
    assert last["summary"]["outcome"] == "info" and last["engine"] == "echo" and last["transcript"] == []
    assert W.state["calls"] == 1 and W.state["busy"] is False

    with c.websocket_connect(f"/talk?k={KEY}&setup=not-a-setup") as ws:  # unknown business falls back to the salon
        ws.send_bytes(sound)
    for _ in range(50):
        if not W.state["busy"]:
            break
        import time; time.sleep(0.1)
    with c.websocket_connect(f"/talk?k={KEY}") as ws:  # third call: over the limit for this start
        assert json.loads(ws.receive_text()) == {"type": "busy"}


def test_robot_parts_resample_and_never_overlap_the_assistant():
    import io, sys, wave
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "evals"))
    import selfcall as SC
    raw24 = (np.ones(24000) * 1000).astype(np.int16).tobytes()  # one second of bare 24 kHz samples
    assert len(SC.to_16k(raw24)) == 16000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.ones(96000) * 500).astype(np.int16).tobytes())
    assert len(SC.to_16k(buf.getvalue())) == 16000, "a stereo 48 kHz file becomes one second at 16 kHz"
    one = np.full(1600, 100, dtype=np.int16)
    track = SC.mix([(0.0, one)], [(0.05, one.tobytes()), (0.05, one.tobytes())])  # two assistant chunks that arrived together
    assert len(track) == 800 + 3200 and track[0] == 100 and track[900] == 200 and track[2000] == 100, "assistant chunks are laid end to end"


if __name__ == "__main__":
    test_wrong_short_or_missing_key_is_refused(); test_sound_format_and_odd_messages_are_rejected()
    test_closed_without_key_then_echo_call_then_call_limit(); test_robot_parts_resample_and_never_overlap_the_assistant()
    print("PASS web practice call: key gate, sound format, echo call, limits")
