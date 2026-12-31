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
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
MODEL = os.getenv("GEMINI_TTS_MODEL", "gemini-3.8-flash-lite-tts")  # ai.google.dev speech-generation page, read 31 Dec 2026
DEFAULT_CALLS = ["02-te-book", "05-hinglish-book", "11-en-slot-taken"]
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
    content, used = [], 0
    for who, text in spoken:
        if used + len(text) > MAX_CHARS:
            break
        used += len(text)
        content.append({"type": "text", "text": text, "annotations": [
            {"type": "speech_metadata", "speaker": who, "style": "warm phone voice" if who == "Agent" else "everyday phone voice"}]})
    return {"model": MODEL, "input": [{"type": "user_input", "content": content}], "response_format": {"type": "audio"},
            "generation_config": {"speech_config": {"mode": "conversational",
                                                    "speakers": [{"speaker": s, "voice": v} for s, v in VOICES.items()]}}}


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
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            audio = find_audio(json.loads(r.read()))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"speech service said {e.code}: {e.read()[:300].decode('utf-8', 'replace')}") from None
    if not audio:
        raise RuntimeError("speech service answered without audio")
    return audio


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
            audio = speak(lines(calls[call_id], records[call_id]), key, post)
            (out / f"call-{call_id}.wav").write_bytes(audio)
            notes.append(f"{call_id}: call-{call_id}.wav, {len(audio)} bytes")
        except RuntimeError as e:  # a missing sound file is reported, never hidden
            notes.append(f"{call_id}: no sound file made ({e})")
    (out / "listen.txt").write_text("\n".join(notes) + "\nBoth voices are Google computer voices. The caller is not a real person.\n", encoding="utf-8")
    print("\n".join(notes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
