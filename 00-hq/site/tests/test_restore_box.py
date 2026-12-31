"""A633: the "paste your payment ID" box in a real browser at 390 px, on the three pages a buyer returns to.

With storage that works, the page reloads and opens the purchase. With storage really full, or switched off, it must not
reload: the purchase opens on this page, the message says why and stays on the screen, and a buyer of a made-for-you video
sends the brief without ever seeing the Pay buttons again. The server is faked; nothing leaves this computer.
The fault was found by Google Antigravity's read on 31 Dec 2026; the first version of this test came from the second check.
Run: python3 00-hq/site/tests/test_restore_box.py
"""
import json
import os
import sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
from test_tap_sweep import serve  # noqa: E402

PID = "pay_ABC1234567"
# page -> (what was bought, what must be on the screen once the purchase is open)
PAGES = {"agent-team/download/": ("agentteam", "#have"), "map-story/download/": ("mapstory", "#have-map"), "map-story/order/": ("mapstory-video", "#save")}
FULL = """() => { let s = 'x'.repeat(1 << 20), n = 0; while (s) { try { localStorage.setItem('fill' + n++, s); } catch (e) { s = s.slice(0, s.length >> 1); } }
  try { localStorage.setItem('kalpa-unlock:test', 'x'.repeat(100)); return false; } catch (e) { return true; } }"""
OFF = "Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('denied', 'SecurityError'); } })"
OPEN = "(s) => { const e = document.querySelector(s); return !!e && !!e.offsetParent && (s !== '#save' || e.textContent === 'Send my brief'); }"


def api(item, seen):
    """This site's own answers, faked: the payment is real for `item` only; a claimed brief stops with a busy server."""
    def answer(route):
        url, body = route.request.url.split("/", 3)[3].split("?")[0], json.loads(route.request.post_data or "{}")
        seen.append((url, body))
        reply = lambda s, j: route.fulfill(status=s, content_type="application/json", body=json.dumps(j))  # noqa: E731
        if url == "apps/api/restore":
            good = body["unlocks"] == item
            return reply(200, {"paid": True, "unlock": {"item": item, "pid": PID, "exp": 0, "sig": "s" * 64}}) if good else reply(409, {"error": "not for this app"})
        if url == "map-story/api/brief":
            return reply(200, {"ok": True, "id": "b1"})
        if url == "map-story/api/link":
            return reply(200, {"ok": True})
        return reply(503, {"error": "The test stops here."})
    return answer


def play(browser, base, path, mode):
    """One buyer on one page with one kind of browser storage: works, full or off."""
    item, opened = PAGES[path]
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page, seen, loads = ctx.new_page(), [], []
    if mode == "off":
        page.add_init_script(OFF)
    page.route("**/api/**", api(item, seen))
    page.goto(base + path, wait_until="networkidle")
    if mode == "full":
        assert page.evaluate(FULL), "the storage was not full"
    page.on("framenavigated", lambda f: loads.append(f.url))
    page.fill("#rbPid", PID)
    page.click("#rbGo")
    page.wait_for_function(OPEN, arg=opened, timeout=8000)
    assert len(loads) == (1 if mode == "works" else 0), f"{path} {mode}: {len(loads)} reloads"
    if mode != "works":
        words = page.locator("#rbMsg")
        assert words.is_visible() and "Your payment is safe" in words.inner_text(), f"{path} {mode}: the message is not on the screen"
        assert page.evaluate("document.documentElement.scrollWidth") <= 391, f"{path} {mode}: sideways scroll"
        if opened == "#save":
            page.fill("#topic", "How the river reaches the sea")
            page.check("#agree")
            page.click("#save")
            page.wait_for_function("document.getElementById('bmsg').textContent.includes('The test stops here')", timeout=8000)
            claim = [b for u, b in seen if u == "map-story/api/claim"]
            assert claim and claim[0]["unlock"]["pid"] == PID, "the brief was not sent with the payment"
            assert not page.locator("#pay").is_visible(), "a buyer who paid is asked to pay again"
            assert page.locator("#save").is_visible() and page.input_value("#topic"), "the brief or its button is gone after a failed try"
    ctx.close()


if __name__ == "__main__":
    srv, base = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for path in PAGES:
            for mode in ("works", "full", "off"):
                play(b, base, path, mode)
                print("ok", path, mode)
        b.close()
    srv.shutdown()
    print("PASS restore box: 3 pages x 3 kinds of storage")
