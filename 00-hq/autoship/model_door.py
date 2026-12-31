#!/usr/bin/env python3
"""A counting door between a coding agent and the free model. It holds the key, so the agent never sees one; it always uses the one
free model it was started with, whatever the agent asks for; it waits on a per-minute limit, stops after MAX_CALLS, and writes
down every call (never the text or the key). Used by second_try.py. Listens on this machine only.
Run: UPSTREAM=https://.../v1 UPSTREAM_KEY=... MODEL=... LOG=calls.jsonl MAX_CALLS=16 python3 model_door.py 9000"""
import json, os, re, sys, threading, time, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UP, KEY, MODEL, LOG = os.environ["UPSTREAM"].rstrip("/"), os.environ.get("UPSTREAM_KEY") or "local", os.environ["MODEL"], os.environ["LOG"]
MAX_CALLS = int(os.environ.get("MAX_CALLS", "40"))
LOCK, N = threading.Lock(), {"n": 0}


def note(**k):
    with LOCK, open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"t": round(time.time()), **k}) + "\n")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def log_message(self, *a):
        pass

    def answer(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.answer(200, json.dumps({"object": "list", "data": [{"id": MODEL, "object": "model"}]}).encode())

    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        if not self.path.endswith("/chat/completions"):
            return self.answer(404, b"{}")
        with LOCK:
            N["n"] += 1
            n = N["n"]
        if n > MAX_CALLS:
            note(call=n, status="over the call limit")
            return self.answer(400, b'{"error":{"message":"call limit reached"}}')
        body = json.loads(raw)
        body["model"] = MODEL
        for attempt in range(4):
            t0 = time.time()
            req = urllib.request.Request(UP + "/chat/completions", data=json.dumps(body).encode(), headers={
                "Content-Type": "application/json", "Authorization": f"Bearer {KEY}", "User-Agent": "kalpa-builder"})
            try:
                with urllib.request.urlopen(req, timeout=3000) as r:
                    self.send_response(200)
                    self.send_header("Content-Type", r.headers.get("Content-Type", "application/json"))
                    self.end_headers()
                    size = 0
                    while chunk := r.read1(65536):
                        size += len(chunk)
                        self.wfile.write(chunk)
                        self.wfile.flush()
                note(call=n, status=200, attempt=attempt, seconds=round(time.time() - t0), sent=len(raw), got=size)
                return None
            except urllib.error.HTTPError as e:
                text = e.read(2000).decode("utf-8", "replace")
                note(call=n, status=e.code, attempt=attempt, error=re.sub(r"\s+", " ", text)[:300])
                if e.code not in (429, 503) or attempt == 3 or re.search(r"per.?day|daily", text, re.I):
                    return self.answer(e.code, text.encode())
                time.sleep(35)
            except OSError as e:
                note(call=n, status=type(e).__name__, attempt=attempt)
                return None
        return None


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
