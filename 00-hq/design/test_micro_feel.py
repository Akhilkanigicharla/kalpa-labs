"""Kalpa micro-interactions kit in a real browser: a 390 px phone, light + dark, motion on and reduced.

  python 00-hq/design/test_micro_feel.py            # serves 00-hq/design locally, opens micro-demo.html
  python 00-hq/design/test_micro_feel.py --shots DIR

On each of the 4 runs: no console, page or CSP error; nothing wider than the screen; every visible control is 44 px+;
the accordion keeps one answer open; the bell updates its count and label; Undo really undoes and the countdown really
commits; slide to confirm fires once (keyboard End); the streak counts up; a row swipe and the keyboard Delete both go
through the undo toast. With reduced motion the countdown bar is hidden and nothing flickers, but every state changes.
Needs Playwright (pip install playwright==1.56.0 && python -m playwright install chromium), as test_motion_feel.py.
"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent

shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
fails = []


def serve(root=HERE):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    h.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def run(pw, base, scheme, motion):
    tag = f"{scheme}/{motion}"
    bad = lambda what: fails.append(f"{tag}: {what}")
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                        color_scheme=scheme, reduced_motion=motion)
    page = ctx.new_page()
    errs = []
    page.on("console", lambda m: m.type == "error" and errs.append(m.text))
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(base + "/micro-demo.html", wait_until="networkidle")
    page.wait_for_function("window.KlMicro")
    page.evaluate("window.__confirms = 0; document.addEventListener('kl:confirm', () => window.__confirms++)")

    if page.evaluate("document.documentElement.scrollWidth") > 390:
        bad("page is wider than 390 px")
    small = page.evaluate("""() => [...document.querySelectorAll('button,summary,input[type=range]')]
      .filter(e => { const r = e.getBoundingClientRect(); return r.width && !e.closest('[hidden]') && (r.width < 44 || r.height < 44); })
      .map(e => (e.id || e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height))""")
    if small:
        bad(f"controls under 44 px: {small}")

    # 1 accordion: opening the second closes the first (shared name)
    page.locator(".kl-i-acc summary").nth(0).tap()
    page.locator(".kl-i-acc summary").nth(1).tap()
    if page.evaluate("[...document.querySelectorAll('.kl-i-acc')].map(d => d.open).join()") != "false,true,false":
        bad("accordion does not keep exactly one answer open")

    # 2 bell
    page.locator("#bell-add").tap()
    if page.text_content("#bell .kl-i-count") != "1" or page.get_attribute("#bell", "aria-label") != "Notifications: 1 new":
        bad("bell count or label did not update")

    # 12 undo: undo first, then let one run out
    page.locator("#undo-demo").tap()
    btn = page.locator(".kl-i-toast button").last
    if not (btn.text_content() or "").startswith("Undo ("):
        bad("undo toast has no countdown label")
    btn.tap()
    page.wait_for_timeout(300)
    if page.text_content("#undo-log") != "The note is back.":
        bad("Undo did not undo")
    page.locator("#undo-demo").tap()
    page.wait_for_timeout(5600)
    if page.text_content("#undo-log") != "The note is gone for good.":
        bad("the countdown did not commit after 5 s")
    if motion == "reduce" and page.evaluate("[...document.querySelectorAll('.kl-i-toast>i')].some(i => getComputedStyle(i).display !== 'none')"):
        bad("countdown bar still shows under reduced motion")

    # 13 slide to confirm: keyboard End, then again (must not fire twice)
    rng = page.locator(".kl-i-slide input")
    rng.focus()
    page.keyboard.press("End")
    page.keyboard.press("End")
    page.wait_for_timeout(200)
    if page.evaluate("window.__confirms") != 1 or "is-done" not in (page.get_attribute(".kl-i-slide", "class") or ""):
        bad(f"slide to confirm fired {page.evaluate('window.__confirms')} times (want exactly 1)")

    # 18 streak
    page.locator("#streak-up").tap()
    if page.text_content("#streak b") != "5" or page.get_attribute("#streak", "aria-label") != "5 day streak":
        bad("streak did not count up to 5")
    if motion == "reduce" and page.evaluate("getComputedStyle(document.querySelector('.kl-i-flame')).animationName") != "none":
        bad("flame still flickers under reduced motion")

    # 20 swipe: drag the first row left past 40%, then Undo; keyboard Delete on the second, let it commit
    row = page.locator(".kl-i-swipe .kl-i-row").first
    row.scroll_into_view_if_needed()
    box = row.bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + box["width"] - 10, y)
    page.mouse.down()
    for dx in range(20, 260, 20):
        page.mouse.move(box["x"] + box["width"] - 10 - dx, y)
    page.mouse.up()
    page.wait_for_timeout(400)
    if page.locator(".kl-i-swipe").first.is_visible():
        bad("a long swipe did not delete the row")
    page.locator(".kl-i-toast button").last.tap()
    page.wait_for_timeout(300)
    if page.locator(".kl-i-swipe").count() != 3 or not page.locator(".kl-i-swipe").first.is_visible():
        bad("Undo did not bring the swiped row back")
    page.locator(".kl-i-swipe .kl-i-del").nth(1).focus()
    page.keyboard.press("Enter")
    page.wait_for_timeout(5600)
    if page.locator(".kl-i-swipe").count() != 2:
        bad("keyboard Delete did not remove the row after the countdown")

    if errs:
        bad(f"console/page errors: {errs[:3]}")
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(shots / f"micro-{scheme}-{motion}.png"), full_page=True)
    b.close()


if __name__ == "__main__":
    srv = serve()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    with sync_playwright() as pw:
        for scheme in ("light", "dark"):
            for motion in ("no-preference", "reduce"):
                run(pw, base, scheme, motion)
    srv.shutdown()
    if fails:
        print("\n".join("FAIL " + f for f in fails))
        raise SystemExit(1)
    print("PASS micro kit feel: 4 runs (light/dark x motion/reduced)")
