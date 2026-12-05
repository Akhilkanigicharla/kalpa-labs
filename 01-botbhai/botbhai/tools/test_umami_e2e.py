"""A103 end-to-end check against a REAL local Umami (runs in .github/workflows/umami-check.yml).

Needs Umami on UMAMI_URL (default http://localhost:3000) with its first-boot admin (a throwaway test container).
Steps: log in, create a test website, serve the A103 test page, open it twice in a 390 px phone browser,
then read Umami's own stats: 2 page views from 1 visitor (the "who comes back" count), no cookies set,
privacy note visible. Run: python3 tools/test_umami_e2e.py
"""
import json, os, subprocess, sys, threading, time, urllib.request
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

UMAMI = os.environ.get("UMAMI_URL", "http://localhost:3000").rstrip("/")
ROOT = Path(__file__).resolve().parent.parent
UA = ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/131.0.0.0 Mobile Safari/537.36")


def call(method, path, body=None, token=None):
    req = urllib.request.Request(UMAMI + path, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read() or b"null")


def num(v):
    return v.get("value", 0) if isinstance(v, dict) else int(v or 0)


def main():
    login = call("POST", "/api/auth/login", {"username": "admin", "password": os.environ.get("UMAMI_TEST_PASSWORD", "umami")})
    token = login["token"]
    site = call("POST", "/api/websites", {"name": "A103 test listing", "domain": "localhost"}, token)
    wid = site["id"]
    page = subprocess.run(["node", str(ROOT / "core/whocomesback.js"), UMAMI, wid, "localhost"],
                          check=True, capture_output=True, text=True).stdout
    with TemporaryDirectory() as d:
        Path(d, "index.html").write_text(page)
        srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=d))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        url = f"http://localhost:{srv.server_address[1]}/index.html?phone=9000000000"
        sent = []
        with sync_playwright() as p:
            b = p.chromium.launch()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, user_agent=UA)
            pg = ctx.new_page()
            pg.on("request", lambda r: sent.append(r) if r.url.endswith("/api/send") else None)
            for _ in range(2):  # same visitor comes back
                with pg.expect_response(lambda r: r.url.endswith("/api/send")) as resp:
                    pg.goto(url)
                assert resp.value.status == 200, f"Umami /api/send answered {resp.value.status}"
            note = pg.locator("#kl-privacy")
            assert note.is_visible() and "No cookies" in note.inner_text(), "privacy note not shown"
            box = note.bounding_box()
            assert box and box["x"] >= 0 and box["x"] + box["width"] <= 390, "note off-screen at 390 px"
            cookies = ctx.cookies()
            assert cookies == [], f"cookies were set: {cookies}"
            body = json.loads(sent[0].post_data)
            assert body["type"] == "event" and body["payload"]["website"] == wid
            assert "9000000000" not in sent[0].post_data, "query string (phone) leaked to analytics"
            b.close()
        srv.shutdown()
    now = int(time.time() * 1000)
    for _ in range(10):  # Umami writes are async; give it a moment
        s = call("GET", f"/api/websites/{wid}/stats?startAt={now - 3600_000}&endAt={now + 60_000}", token=token)
        if num(s.get("pageviews")) >= 2:
            break
        time.sleep(1)
    pv, vis = num(s.get("pageviews")), num(s.get("visitors"))
    print(f"Umami stats: pageviews={pv} visitors={vis}")
    assert pv >= 2 and vis == 1, "expected 2 page views from 1 returning visitor"
    print("A103 Umami e2e PASS: pageviews reached local Umami, 1 visitor came back, no cookies, note shown at 390 px")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as e:
        sys.exit(f"FAIL: {e}")
