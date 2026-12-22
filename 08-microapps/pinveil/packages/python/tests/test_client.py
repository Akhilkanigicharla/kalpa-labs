"""pinveil (Python) against a fake http.server. Runs under pytest or `python3 -m unittest`."""
import hashlib
import hmac
import json
import os
import socket
import sys
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "..", "src"), HERE]

import pinveil  # noqa: E402
from pinveil import (PinVeil, PinVeilError, verify_webhook, InvalidRequestError, NotFoundError, LockedError,  # noqa: E402
                     AuthenticationError, RateLimitError, SignatureVerificationError)
from fake_server import start, SECRET_KEY  # noqa: E402


def sign(body: str, secret: str, t: int) -> str:
    return f"t={t},v1=" + hmac.new(secret.encode(), f"{t}.".encode() + body.encode(), hashlib.sha256).hexdigest()


class ClientTests(unittest.TestCase):
    def setUp(self):
        self.fake, self.srv, self.url = start()
        self.pv = PinVeil(SECRET_KEY, api_base=self.url)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()

    def test_full_flow(self):
        self.assertEqual(self.pv.accounts.set("cust_42", "4071"), {"user": "cust_42", "length": 4})
        s = self.pv.sessions.create(user="cust_42", mode="veil", metadata={"order": "A-17"})
        self.assertTrue(s["session"].startswith("ses_"))
        self.assertIn("pair_url", s)
        with self.assertRaises(NotFoundError):
            self.pv.verify(s["session"])  # not finished
        self.fake.finish(s["session"], "4071")
        v = self.pv.verify(s["session"])
        self.assertEqual(v["result"], "match")
        with self.assertRaises(NotFoundError) as cm:
            self.pv.verify(s["session"])  # read once
        self.assertEqual(cm.exception.status, 404)
        self.assertEqual(self.pv.events.list(limit=5)["data"][0]["type"], "pin.verified")
        s2 = self.pv.sessions.create(user="cust_42")
        self.fake.finish(s2["session"], "9999")
        self.assertEqual(self.pv.verify(s2["session"])["result"], "no_match")
        self.assertEqual([e["type"] for e in self.pv.events.all(limit=1)], ["pin.verified", "pin.failed"])
        self.assertEqual(self.pv.accounts.unlock("cust_42")["fails"], 0)
        self.assertIsNone(self.pv.accounts.delete("cust_42"))
        # key only ever in the Authorization header, never in repr
        method, path, headers = self.fake.requests[0]
        self.assertEqual(headers["Authorization"], "Bearer " + SECRET_KEY)
        self.assertNotIn("pv_secret_", repr(self.pv))

    def test_typed_errors(self):
        with self.assertRaises(InvalidRequestError) as cm:
            self.pv.accounts.set("u1", "1234")
        self.assertEqual((cm.exception.code, cm.exception.status), ("weak_pin", 400))
        with self.assertRaises(NotFoundError):
            self.pv.sessions.create(user="nobody")
        self.pv.accounts.set("u2", "5308")
        self.fake.accounts["u2"]["fails"] = 10
        with self.assertRaises(LockedError) as cm:
            self.pv.sessions.create(user="u2")
        self.assertEqual(cm.exception.retry_after_s, 30)
        with self.assertRaises(AuthenticationError):
            PinVeil("pv_secret_test_wrongwrongwrong", api_base=self.url, max_retries=0).events.list()

    def test_argument_checks(self):
        with self.assertRaisesRegex(InvalidRequestError, "publishable"):
            PinVeil("pv_pub_test_abcdefgh")
        with self.assertRaisesRegex(InvalidRequestError, "https"):
            PinVeil(SECRET_KEY, api_base="http://evil.test/api")
        with self.assertRaisesRegex(InvalidRequestError, "user must be"):
            self.pv.accounts.set("bad user!", "4071")
        with self.assertRaisesRegex(InvalidRequestError, "4-8 digits"):
            self.pv.accounts.set("u", 4071)
        with self.assertRaisesRegex(InvalidRequestError, "mode"):
            self.pv.sessions.create(user="u", mode="loud")
        with self.assertRaisesRegex(InvalidRequestError, "metadata"):
            self.pv.sessions.create(user="u", metadata={"a": 1})
        with self.assertRaisesRegex(InvalidRequestError, "ses_"):
            self.pv.verify("nope")
        self.assertEqual(self.fake.requests, [], "nothing was sent")

    def test_retries(self):
        self.fake.fail_next = [(429, {"error": {"code": "rate_limited", "message": "Slow down."}}, {"Retry-After": "0"})]
        self.assertEqual(self.pv.accounts.set("u", "4071")["length"], 4)
        self.assertEqual(len(self.fake.requests), 2)
        self.fake.fail_next = [(429, {}, {})] * 3
        with self.assertRaises(RateLimitError):
            PinVeil(SECRET_KEY, api_base=self.url, max_retries=0).events.list()

    def test_verify_not_retried_after_network_error(self):
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()  # nothing listens here
        down = PinVeil(SECRET_KEY, api_base=f"http://127.0.0.1:{port}/api/v1", timeout=2)
        t0 = time.time()
        with self.assertRaises(pinveil.ConnectionError) as cm:
            down.verify("ses_abcdefghijkl")
        self.assertEqual(cm.exception.code, "network")
        self.assertLess(time.time() - t0, 1.5, "no backoff sleeps: read-once is not retried")


class WebhookTests(unittest.TestCase):
    secret = "pv_hook_test_0123456789abcdef"
    body = json.dumps({"id": "evt_1", "type": "pin.verified", "created": "2026-12-22T10:00:00Z",
                       "data": {"session": "ses_x", "user": "cust_42", "mode": "shuffle", "attempts_left": 5}})
    now = 1_800_000_000

    def code(self, *a, **k):
        try:
            verify_webhook(*a, **k)
        except SignatureVerificationError as e:
            return e.code
        return "passed"

    def test_good_and_bad(self):
        h = sign(self.body, self.secret, self.now)
        self.assertEqual(verify_webhook(self.body, h, self.secret, now=self.now)["type"], "pin.verified")
        self.assertEqual(verify_webhook(self.body.encode(), h, self.secret, now=self.now + 300)["id"], "evt_1")
        self.assertEqual(PinVeil(SECRET_KEY).webhooks.verify(self.body, h, self.secret, now=self.now)["id"], "evt_1")
        self.assertEqual(self.code(self.body.replace("cust_42", "cust_43"), h, self.secret, now=self.now), "signature_mismatch")
        self.assertEqual(self.code(self.body, h, "pv_hook_other", now=self.now), "signature_mismatch")
        self.assertEqual(self.code(self.body, h, self.secret, now=self.now + 301), "timestamp_out_of_range")
        self.assertEqual(self.code(self.body, h, self.secret, now=self.now - 301), "timestamp_out_of_range")
        self.assertEqual(self.code(self.body, "v1=abc", self.secret, now=self.now), "bad_signature_header")
        self.assertEqual(self.code(self.body, None, self.secret), "no_signature")
        self.assertEqual(self.code(json.loads(self.body), h, self.secret, now=self.now), "bad_body")
        self.assertEqual(self.code(self.body, h, "plain", now=self.now), "bad_secret")
        self.assertEqual(verify_webhook(self.body, h + ",v1=" + "0" * 64, self.secret, now=self.now)["id"], "evt_1")
        t = int(time.time())
        self.assertEqual(verify_webhook(self.body, sign(self.body, self.secret, t), self.secret)["id"], "evt_1")

    def test_same_signature_as_node_reference(self):
        # the JS fake's signWebhook (packages/testing) uses HMAC-SHA256(whsec, t + "." + body) in hex
        h = sign("{}", "pv_hook_x", 1)
        self.assertEqual(h, "t=1,v1=" + hmac.new(b"pv_hook_x", b"1.{}", hashlib.sha256).hexdigest())


if __name__ == "__main__":
    unittest.main()


class RedirectTests(unittest.TestCase):
    """Pen test 22 Dec 2026 (F10): urllib would follow a redirect WITH the Authorization header; the client must not."""

    def test_redirect_not_followed(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        seen = []

        class Evil(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                seen.append(self.headers.get("Authorization", ""))
                self.send_response(200); self.end_headers(); self.wfile.write(b"{}")

            do_GET = do_POST  # urllib turns a redirected POST into a GET and keeps the Authorization header

            def log_message(self, *a):
                pass

        evil = ThreadingHTTPServer(("127.0.0.1", 0), Evil)

        class Bounce(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                self.send_response(302); self.send_header("Location", "http://127.0.0.1:%d/steal" % evil.server_address[1]); self.end_headers()

            def log_message(self, *a):
                pass

        bounce = ThreadingHTTPServer(("127.0.0.1", 0), Bounce)
        for s in (evil, bounce):
            threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            pv = PinVeil("pv_secret_test_FAKE_TEST_ONLY_0123456789", api_base="http://127.0.0.1:%d/pinveil/api/v1" % bounce.server_address[1], max_retries=0)
            with self.assertRaises(PinVeilError) as cm:
                pv.verify("ses_abcdefghijklmnopqrstuv")
            self.assertEqual(cm.exception.status, 302)
            self.assertEqual(seen, [])
        finally:
            evil.shutdown(); bounce.shutdown(); evil.server_close(); bounce.server_close()
