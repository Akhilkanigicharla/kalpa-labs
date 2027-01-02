"""Turns a few finished test calls into sound files a person can listen to.

It reads results.json from run_calls.py and asks Google's speech model to speak each call with two
voices. Both voices are computer voices from Google: the caller is NOT a real person, and the agent's
voice here is a stand-in for the paid Indian voice the phone agent uses on real calls. The words the
agent says are the real replies from the test run.

Only invented test text is sent (free allowance; never real callers, see prompt.voice_engine).
Run:  GEMINI_API_KEY=... python voice/evals/listen.py --results out/results.json --out out
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import pathlib
import sys
import time
import wave
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")  # ai.google.dev speech-generation page, read 31 Dec 2026
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
DEFAULT_CALLS = ["02-te-book", "11-en-slot-taken"]  # two, to stay inside the free daily allowance
VOICES = {"Caller": "Puck", "Agent": "Kore"}
MAX_CHARS = 2400


def lines(call: dict, record: dict) -> list[tuple[str, str]]:
    """(speaker, text) in the order they were said, starting with the agent's greeting."""
    out = [("Agent", record.get("opening", ""))]
    for i, said in enumerate(call["turns"]):
        out.append(("Caller", said))
        if i < len(record.get("replies", [])):
            out.append(("Agent", record["replies"][i]))
    return [(who, text.strip()) for who, text in out if text and text.strip()]


def request_body(spoken: list[tuple[str, str]]) -> dict:
    """The request Google's voice models take (the same shape Pipecat 1.13 sends them): one voice for one
    speaker, two named voices for a two-sided call. The first request shape tried here was refused on
    31 Dec 2026 ("Unknown parameter 'mode'"), so this one copies a caller that is known to work."""
    kept, used = [], 0
    for who, text in spoken:
        if used + len(text) > MAX_CHARS:
            break
        used += len(text)
        kept.append((who, text))
    voice = lambda name: {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICES[name]}}}  # noqa: E731
    who_spoke = [w for w in VOICES if any(w == k for k, _ in kept)]
    if len(who_spoke) <= 1:
        parts, speech = [{"text": " ".join(t for _, t in kept)}], voice(who_spoke[0] if who_spoke else "Agent")
    else:  # two voices: the service wants the speaker named on every part (its own error message, 31 Dec 2026)
        parts = [{"text": t, "speechMetadata": {"speaker": w}} for w, t in kept]
        speech = {"multiSpeakerVoiceConfig": {"speakerVoiceConfigs": [{"speaker": w, **voice(w)} for w in who_spoke]}}
    return {"contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": speech}}


def as_wav(audio: bytes, rate: int = 24000) -> bytes:
    """A playable file: the service sends either a WAV file or bare 24 kHz samples."""
    if audio[:4] == b"RIFF":
        return audio
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(audio)
    return buf.getvalue()


def find_audio(node) -> bytes | None:
    """The first audio payload anywhere in the answer (the page does not show the exact response shape)."""
    if isinstance(node, dict):
        mime = str(node.get("mime_type") or node.get("mimeType") or "")
        if mime.startswith("audio") and isinstance(node.get("data"), str):
            return base64.b64decode(node["data"])
        node = list(node.values())
    if isinstance(node, list):
        for child in node:
            found = find_audio(child)
            if found:
                return found
    return None


def speak(spoken: list[tuple[str, str]], key: str, post=None) -> bytes:
    if post:
        return post(request_body(spoken))
    req = urllib.request.Request(URL, data=json.dumps(request_body(spoken)).encode(), method="POST",
                                 headers={"x-goog-api-key": key, "Content-Type": "application/json", "User-Agent": "voice-test-calls/1.0"})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                audio = find_audio(json.loads(r.read()))
            break
        except urllib.error.HTTPError as e:
            said = e.read()[:300].decode("utf-8", "replace")
            if e.code == 429 and attempt == 1:  # the free allowance is per minute: wait once, then try again
                time.sleep(float(os.getenv("VOICE_TTS_WAIT", "25")))
                continue
            raise RuntimeError(f"speech service said {e.code}: {said}") from None
    if not audio:
        raise RuntimeError("speech service answered without audio")
    return as_wav(audio)


def main(argv=None, post=None) -> int:
    ap = argparse.ArgumentParser(description="Make listenable sound files from finished test calls.")
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--calls", nargs="*", default=DEFAULT_CALLS)
    a = ap.parse_args(argv)
    key = os.getenv("GEMINI_API_KEY", "")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    calls = {c["id"]: c for c in json.loads((HERE / "calls.json").read_text(encoding="utf-8"))["calls"]}
    results = pathlib.Path(a.results)
    records = {r["id"]: r for r in json.loads(results.read_text(encoding="utf-8"))["records"]} if results.exists() else {}
    notes = []
    for call_id in a.calls:
        if call_id not in records or call_id not in calls:
            notes.append(f"{call_id}: not in this run")
            continue
        try:
            if not key and not post:
                raise RuntimeError("GEMINI_API_KEY is not set")
            audio = as_wav(speak(lines(calls[call_id], records[call_id]), key, post))
            (out / f"call-{call_id}.wav").write_bytes(audio)
            notes.append(f"{call_id}: call-{call_id}.wav, {len(audio)} bytes")
        except RuntimeError as e:  # a missing sound file is reported, never hidden
            notes.append(f"{call_id}: no sound file made ({e})")
    (out / "listen.txt").write_text("\n".join(notes) + "\nBoth voices are Google computer voices. The caller is not a real person.\n", encoding="utf-8")
    print("\n".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
