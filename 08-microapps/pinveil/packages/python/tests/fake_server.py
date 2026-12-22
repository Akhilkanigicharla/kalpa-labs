"""A tiny fake of the PinVeil business routes (spec/API.md) on http.server, for tests only."""
from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

SECRET_KEY = "pv_secret_test_fakekey_0123456789abcdef"


class Fake:
    def __init__(self):
        self.accounts, self.sessions, self.events, self.requests = {}, {}, [], []
        self.fail_next = []  # list of (status, body, headers) to answer before normal handling

    def finish(self, session_id: str, pin: str):
        """What the browser's taps would do: complete the session with this PIN."""
        s = self.sessions[session_id]
        a = self.accounts[s["user"]]
        s["done"], s["result"] = True, ("match" if pin == a["pin"] else "no_match")
        if s["result"] == "match":
            a["fails"] = 0
        else:
            a["fails"] += 1
        self._event("pin.verified" if s["result"] == "match" else "pin.failed", s)

    def _event(self, typ, s):
        self.events.append({"id": "evt_" + str(len(self.events) + 1).zfill(22), "type": typ, "created": "2026-12-22T10:00:00Z",
                            "data": {"session": s.get("id"), "user": s["user"], "mode": s.get("mode"), "attempts_left": 5}})

    def handle(self, method, raw_path, headers, body_bytes):
        self.requests.append((method, raw_path, dict(headers)))
        if self.fail_next:
            return self.fail_next.pop(0)
        if headers.get("Authorization") != "Bearer " + SECRET_KEY:
            return 401, {"error": {"code": "unauthorized", "message": "Bad secret key."}}, {}
        u = urlsplit(raw_path)
        path = u.path.split("/api/v1", 1)[-1]
        body = json.loads(body_bytes) if body_bytes else {}
        err = lambda st, code, extra=None: (st, {"error": dict({"code": code, "message": code}, **(extra or {}))}, {})
        if method == "POST" and path == "/accounts":
            if body.get("pin") in ("1234", "0000"):
                return err(400, "weak_pin")
            self.accounts[body["user"]] = {"pin": body["pin"], "fails": 0}
            return 200, {"user": body["user"], "length": len(body["pin"])}, {}
        parts = path.split("/")
        if len(parts) >= 3 and parts[1] == "accounts":
            user = unquote(parts[2])
            if user not in self.accounts:
                return err(404, "not_found")
            if method == "DELETE" and len(parts) == 3:
                del self.accounts[user]
                return 204, None, {}
            if method == "POST" and parts[3:] == ["unlock"]:
                self.accounts[user]["fails"] = 0
                return 200, {"user": user, "fails": 0}, {}
        if method == "POST" and path == "/sessions":
            a = self.accounts.get(body.get("user"))
            if not a:
                return err(404, "not_found")
            if a["fails"] >= 10:
                return err(423, "locked", {"retry_after_s": 30})
            sid = "ses_" + secrets.token_urlsafe(16)
            self.sessions[sid] = {"id": sid, "user": body["user"], "mode": body["mode"], "metadata": body.get("metadata"), "done": False, "read": False}
            out = {"session": sid, "token": secrets.token_urlsafe(24), "length": len(a["pin"]), "mode": body["mode"], "expires_at": "2026-12-22T10:03:00Z"}
            if body["mode"] == "veil":
                out["pair_url"] = "https://kalpalabs.test/pinveil/phone#s=" + sid + "&p=abcdefghijkl"
            return 200, out, {}
        if method == "POST" and path == "/verify":
            s = self.sessions.get(body.get("session"))
            if not s or not s["done"] or s["read"]:
                return err(404, "not_found")
            s["read"] = True
            return 200, {"session": s["id"], "user": s["user"], "result": s["result"], "attempts_left": 5, "retry_after_s": 0, "mode": s["mode"], "completed_at": "2026-12-22T10:01:00Z"}, {}
        if method == "GET" and path == "/events":
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            limit = int(q.get("limit", 50))
            start = 0
            if "starting_after" in q:
                start = [e["id"] for e in self.events].index(q["starting_after"]) + 1
            return 200, {"data": self.events[start:start + limit], "has_more": start + limit < len(self.events)}, {}
        return err(404, "no_route")


def start():
    fake = Fake()

    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _go(self):
            n = int(self.headers.get("Content-Length") or 0)
            status, body, extra = fake.handle(self.command, self.path, self.headers, self.rfile.read(n) if n else b"")
            payload = b"" if body is None else (body if isinstance(body, bytes) else json.dumps(body).encode())
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            for k, v in extra.items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        do_GET = do_POST = do_DELETE = _go

    srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return fake, srv, f"http://127.0.0.1:{srv.server_address[1]}/pinveil/api/v1"
