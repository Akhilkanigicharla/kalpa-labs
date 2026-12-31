"""A robot caller that phones the web practice call (webcall.py) and records both sides.

It speaks a test call's caller turns with a Google computer voice, sends that sound down the same web
socket a browser uses, waits for the assistant to answer, and saves one sound file with the whole call,
plus the reply gaps it measured from outside (caller stops, first sound of the answer arrives).

What is real: the web call server, turn-taking, tools, call record and the speech engine it is started
with. What is a stand-in: the caller is a computer voice reading invented test text, and the engine's
voice is Google's, not the paid Indian voice of the phone agent. No real person's voice is involved.

Run:  python voice/evals/selfcall.py --url ws://127.0.0.1:8080 --key "$WEBCALL_KEY" --out out --label live 02-te-book
Needs numpy and websockets (both come with the voice packages) and GEMINI_API_KEY for the caller's voice.
"""
from __future__ import annotations

import argparse
import asyncio
import collections
import io
import json
import os
import pathlib
import sys
import time
import urllib.request
import wave

import numpy as np
import websockets

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import listen as LS  # noqa: E402

RATE, FRAME = 16000, 640  # the web call's sound: 16 kHz, 16-bit, one channel; 20 ms per message
QUIET = 2.0               # the assistant has finished a turn when no sound arrived for this long


def to_16k(audio: bytes) -> np.ndarray:
    """Whatever the speech service returned (a WAV file or bare 24 kHz samples) as 16 kHz samples."""
    rate, pcm = 24000, None
    if audio[:4] == b"RIFF":
        with wave.open(io.BytesIO(audio)) as w:
            rate, ch = w.getframerate(), w.getnchannels()
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
            if ch > 1:
                pcm = pcm.reshape(-1, ch).mean(axis=1)
    else:
        pcm = np.frombuffer(audio[:len(audio) // 2 * 2], dtype=np.int16)
    if rate != RATE and len(pcm):
        n = int(len(pcm) * RATE / rate)
        pcm = np.interp(np.linspace(0, len(pcm) - 1, n), np.arange(len(pcm)), pcm)
    return np.asarray(pcm, dtype=np.int16)


def mix(caller: list[tuple[float, np.ndarray]], agent: list[tuple[float, bytes]]) -> np.ndarray:
    """One track with both sides where they happened. Assistant sound is laid end to end, never overlapped."""
    parts, at = [], 0
    for t, chunk in agent:
        pcm = np.frombuffer(chunk[:len(chunk) // 2 * 2], dtype=np.int16)
        at = max(at, int(t * RATE))
        parts.append((at, pcm))
        at += len(pcm)
    parts += [(int(t * RATE), pcm) for t, pcm in caller]
    total = max((start + len(pcm) for start, pcm in parts), default=0)
    track = np.zeros(total, dtype=np.int32)
    for start, pcm in parts:
        track[start:start + len(pcm)] += pcm
    return np.clip(track, -32768, 32767).astype(np.int16)


async def robot(url: str, key: str, setup: str, turns: list[np.ndarray], greet_wait: float = 25.0, reply_wait: float = 30.0) -> dict:
    t0, agent, caller, notes, gaps = time.monotonic(), [], [], [], []
    queue, last = collections.deque(), [time.monotonic()]
    async with websockets.connect(f"{url}/talk?k={key}&setup={setup}", max_size=None) as ws:
        async def mic():  # like a real microphone: sound all the time, silence between turns
            nxt = time.monotonic()
            while True:
                await ws.send(queue.popleft() if queue else bytes(FRAME))
                nxt += 0.02
                await asyncio.sleep(max(0.0, nxt - time.monotonic()))

        async def ear():
            async for m in ws:
                if isinstance(m, (bytes, bytearray)):
                    agent.append((time.monotonic() - t0, bytes(m)))
                    last[0] = time.monotonic()
                else:
                    notes.append(json.loads(m))

        async def answer(limit: float) -> float | None:
            """Wait for the assistant to start, then to go quiet. Returns when its first sound arrived."""
            n, started = len(agent), time.monotonic()
            while len(agent) == n:
                if time.monotonic() - started > limit or ws.state.name != "OPEN":
                    return None
                await asyncio.sleep(0.02)
            first = agent[n][0]
            while time.monotonic() - last[0] < QUIET:
                await asyncio.sleep(0.05)
            return first

        tasks = [asyncio.create_task(mic()), asyncio.create_task(ear())]
        try:
            greeted = await answer(greet_wait)
            for pcm in turns:
                data = pcm.tobytes()
                caller.append((time.monotonic() - t0, pcm))
                queue.extend(data[i:i + FRAME].ljust(FRAME, b"\0") for i in range(0, len(data), FRAME))
                while queue:
                    await asyncio.sleep(0.02)
                ended = time.monotonic() - t0
                first = await answer(reply_wait)
                gaps.append(None if first is None else int((first - ended) * 1000))
            await asyncio.sleep(0.5)
        finally:
            for t in tasks:
                t.cancel()
    return {"agent": agent, "caller": caller, "notes": notes, "gaps_ms": gaps, "greeted": greeted is not None}


def summary(url: str, key: str) -> dict:
    http = url.replace("ws://", "http://").replace("wss://", "https://")
    for _ in range(20):  # the record is written a moment after the line drops
        with urllib.request.urlopen(f"{http}/summary?k={key}", timeout=10) as r:
            data = json.loads(r.read())
        if data.get("summary"):
            return data
        time.sleep(0.5)
    return {}


def main(argv=None, voice=None) -> int:
    ap = argparse.ArgumentParser(description="Phone the web practice call with a robot caller and record it.")
    ap.add_argument("calls", nargs="+")
    ap.add_argument("--url", default="ws://127.0.0.1:8080")
    ap.add_argument("--key", default=os.getenv("WEBCALL_KEY", ""))
    ap.add_argument("--out", required=True)
    ap.add_argument("--label", default="live")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    calls = {c["id"]: c for c in json.loads((HERE / "calls.json").read_text(encoding="utf-8"))["calls"]}
    voice = voice or (lambda text: to_16k(LS.speak([("Caller", text)], os.getenv("GEMINI_API_KEY", ""))))
    lines = []
    for call_id in a.calls:
        name = f"webcall-{a.label}-{call_id}"
        try:
            call = calls[call_id]
            turns = [voice(text) for text in call["turns"]]
            got = asyncio.run(robot(a.url, a.key, call["setup"], turns))
            rec = summary(a.url, a.key)
            track = mix(got["caller"], got["agent"])
            with wave.open(str(out / f"{name}.wav"), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(track.tobytes())
            heard = sum(len(c) for _, c in got["agent"]) / 2 / RATE
            answered = [g for g in got["gaps_ms"] if g is not None]
            (out / f"{name}.json").write_text(json.dumps({"call": call_id, "engine": a.label, "caller_said": call["turns"], "gaps_ms": got["gaps_ms"],
                                                           "greeted": got["greeted"], "assistant_seconds": round(heard, 1), "notes": got["notes"], "record": rec},
                                                          ensure_ascii=False, indent=1), encoding="utf-8")
            s = rec.get("summary") or {}
            lines.append(f"{name}: {len(track) / RATE:.0f} s recorded, the assistant spoke for {heard:.0f} s, greeted: {'yes' if got['greeted'] else 'no'}, "
                         f"answered {len(answered)} of {len(turns)} caller turns, gaps heard from outside {got['gaps_ms']} ms, "
                         f"outcome in its own record: {s.get('outcome', 'no record')}")
            for line in rec.get("transcript") or []:
                lines.append(f"    {line['who']}: {line['text']}")
            for ev in rec.get("events") or []:
                lines.append(f"    record: {json.dumps(ev, ensure_ascii=False)}")
            shown = [n for n in got["notes"] if n.get("type") in ("booked", "callback")]
            lines.append(f"    the page was shown: {json.dumps(shown, ensure_ascii=False) if shown else 'no booking or callback card'}")
        except Exception as e:  # a call that could not be made is reported, never hidden
            lines.append(f"{name}: the robot call could not be made ({type(e).__name__}: {str(e)[:300]})")
    note = "\n".join(lines) + "\nThe caller in these files is a Google computer voice reading invented test text, not a person.\n"
    with open(out / "webcall.txt", "a", encoding="utf-8") as f:
        f.write(note)
    print(note)
    return 0


if __name__ == "__main__":
    sys.exit(main())
