"""A633: the "paste your payment ID" box in a real browser at 390 px, on the three pages a buyer returns to.

With storage that works, the page reloads and opens the purchase. With storage really full, or switched off, it must not
reload: the purchase opens on this page, the message says why and stays on the screen, and a buyer of a made-for-you video
sends the brief without ever seeing the Pay buttons again. The server is faked; nothing leaves this computer.
The fault was found by Google Antigravity's read on 31 Dec 2026; the first version of this test came from the second check.

On the video order page the box is one folded line above the form (found by Google Antigravity, 2 Jan 2027: it sat under the
whole form, where a buyer who had paid never saw it). A new buyer sees the line closed and the form as before; a buyer who
comes from the video's payment page finds it open, with the payment ID field on the first screen.
Run: python3 00-hq/site/tests/test_restore_box.py [--shots DIR]
"""
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0, os.path.dirname(__file__))
from test_tap_sweep import serve  # noqa: E402

SHOTS = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
PHONE = {"width": 390, "height": 844}
ORDER = "map-story/order/"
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
    ctx = browser.new_context(viewport=PHONE)
    page, seen, loads = ctx.new_page(), [], []
    if mode == "off":
        page.add_init_script(OFF)
    page.route("**/api/**", api(item, seen))
    page.goto(base + path, wait_until="networkidle")
    if mode == "full":
        assert page.evaluate(FULL), "the storage was not full"
    page.on("framenavigated", lambda f: loads.append(f.url))
    if path == ORDER:
        page.click("#paidFold summary")
    page.fill("#rbPid", PID)
    page.click("#rbGo")
    page.wait_for_function(OPEN, arg=opened, timeout=8000)
    assert len(loads) == (1 if mode == "works" else 0), f"{path} {mode}: {len(loads)} reloads"
    if mode != "works":
        words = page.locator("#rbMsg")
        assert words.is_visible() and "Your payment is safe" in words.inner_text(), f"{path} {mode}: the message is not on the screen"
        assert page.evaluate("document.documentElement.scrollWidth") <= 391, f"{path} {mode}: sideways scroll"
        if opened == "#save":
            assert not page.locator("#paidFold").is_visible(), "the payment is in hand, and the page still asks whether it was paid"
            lead = page.locator("#lead")
            assert "Step 2: pay" not in lead.inner_text(), "the payment is in hand, and the page still says Step 2: pay"
            shot(page, f"4-paid-{mode}-brief-next")
            page.fill("#topic", "How the river reaches the sea")
            page.check("#agree")
            page.click("#save")
            page.wait_for_function("document.getElementById('bmsg').textContent.includes('The test stops here')", timeout=8000)
            claim = [b for u, b in seen if u == "map-story/api/claim"]
            assert claim and claim[0]["unlock"]["pid"] == PID, "the brief was not sent with the payment"
            assert not page.locator("#pay").is_visible(), "a buyer who paid is asked to pay again"
            assert page.locator("#save").is_visible() and page.input_value("#topic"), "the brief or its button is gone after a failed try"
    ctx.close()


def shot(page, name):
    """One picture of what the phone shows, when pictures are asked for."""
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{name}.png"))


def arrive(browser, base, came_from, scheme="light", phone=PHONE):
    """Open the video order page by tapping a link on `came_from`, or directly when it is None. Out: the page and its context."""
    ctx = browser.new_context(viewport=phone, color_scheme=scheme)
    page = ctx.new_page()
    page.route("**/api/**", api("mapstory-video", []))
    page.route("**/apps/pay/**", lambda r: r.fulfill(status=200, content_type="text/html",
               headers={"referrer-policy": "strict-origin-when-cross-origin"}, body='<a id="next" href="/map-story/order/">Send your video brief</a>'))
    page.goto(base + (came_from or ORDER), wait_until="networkidle")
    if came_from:
        page.evaluate("() => { const a = document.getElementById('next') || document.body.appendChild(Object.assign(document.createElement('a'), { href: '/map-story/order/' })); a.click(); }")
        page.wait_for_url("**/map-story/order/")
        page.wait_for_load_state("networkidle")
    top = {s: round((page.locator(s).bounding_box() or {"y": -1})["y"]) for s in ("#restoreBox", "#rbPid", "#bf", "#topic")}
    print("   from", came_from or "nowhere", "px from the top:", top)
    return ctx, page


def order_page(browser, base):
    """Where the box stands on the video order page, for a new buyer and for one who comes from the payment page."""
    # a new buyer, straight here or from a page that is not this video's checkout: closed, out of the way, the form as before
    for came_from in (None, "map-story/", "apps/pay/chartstory-in/"):
        ctx, page = arrive(browser, base, came_from)
        shot(page, "1-new-buyer") if came_from is None else None
        line = page.locator("#paidFold summary")
        box, form = line.bounding_box(), page.locator("#bf").bounding_box()
        assert line.inner_text().strip() == "Already paid? Bring back your order"
        assert not page.locator("#rbPid").is_visible(), f"from {came_from}: a new buyer gets the payment ID field in the way"
        assert box["height"] >= 44 and box["y"] + box["height"] <= form["y"], "one line to tap, above the form"
        assert form["y"] - box["y"] <= 90, f"more than one line stands above the form: {form['y'] - box['y']} px"
        assert box["y"] + box["height"] <= PHONE["height"] and page.evaluate("scrollY") == 0, "the line is not on the first screen"
        ctx.close()
    # the new buyer's way is the same as before: brief, then the Pay buttons
    ctx, page = arrive(browser, base, None)
    page.fill("#topic", "How the river reaches the sea")
    page.check("#agree")
    page.click("#save")
    page.wait_for_selector("#pay:visible", timeout=8000)
    assert page.locator("#paidFold summary").is_visible() and not page.locator("#rbPid").is_visible()
    ctx.close()
    # a buyer from the payment page: open by itself, the field and its button on the first screen, nothing scrolled
    for came_from, scheme in (("apps/pay/mapstory-video-in/", "light"), ("apps/pay/mapstory-video-intl/", "dark")):
        ctx, page = arrive(browser, base, came_from, scheme)
        shot(page, f"2-from-payment-page-{scheme}")
        go = page.locator("#rbGo").bounding_box()
        assert page.locator("#rbPid").is_visible() and go, f"from {came_from}: the box is closed"
        assert go["y"] + go["height"] <= PHONE["height"] and page.evaluate("scrollY") == 0, f"the box is not on the first screen: button ends at {go['y'] + go['height']} px"
        assert page.locator("#bf").is_visible(), "the form is still there"
        assert page.evaluate("document.documentElement.scrollWidth") <= 391, "sideways scroll"
        ctx.close()
    # a short phone: the box does not fit under the text above it, so the page brings its button onto the screen
    short = {"width": 360, "height": 520}
    ctx, page = arrive(browser, base, "apps/pay/mapstory-video-in/", phone=short)
    shot(page, "3-from-payment-page-short-phone")
    line, go = page.locator("#paidFold summary").bounding_box(), page.locator("#rbGo").bounding_box()
    bar = page.locator("header.top").bounding_box()   # stays on top while the page scrolls
    assert line["y"] >= bar["y"] + bar["height"], f"short phone: the top bar covers the line ({line['y']} px)"
    assert line["height"] <= 50, f"360 px wide: the line breaks in two ({line['height']} px tall)"
    assert go["y"] + go["height"] <= short["height"], f"short phone: line at {line['y']} px, button ends at {go['y'] + go['height']} px"
    ctx.close()


if __name__ == "__main__":
    srv, base = serve()
    with sync_playwright() as p:
        b = p.chromium.launch()
        order_page(b, base)
        print("ok order page: the line above the form, for a new buyer and for one from the payment page")
        for path in PAGES:
            for mode in ("works", "full", "off"):
                play(b, base, path, mode)
                print("ok", path, mode)
        b.close()
    srv.shutdown()
    print("PASS restore box: 3 pages x 3 kinds of storage")
