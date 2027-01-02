#!/usr/bin/env python3
"""A632: the BotBhai page's missed-booking sum in a real browser at 390 px, light and dark, with pictures.

Types three numbers like a shop owner, and checks the result, its working, the same number beside the prices, a wrong
entry, the Telugu button, that nothing runs past the screen edge, that every new control is at least 44 px tall and
that the page sent nothing anywhere while the numbers were typed.

Run:  python3 00-hq/site/tests/test_botbhai_loss.py [--shots DIR]
"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1]
MIN = 44


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def run(pg, base, scheme, shots, bad):
    def check(ok, what):
        if not ok:
            bad.append(f"[{scheme}] {what}")

    def shot(sel, name):
        if not shots:
            return
        # what a phone shows: the part just under the page's own top bar, one screen, bars and all
        pg.locator(sel).evaluate("""el=>{el.scrollIntoView({block:'start',behavior:'instant'});
            const h=document.querySelector('header');scrollBy(0,-((h?h.getBoundingClientRect().height:0)+12))}""")
        pg.wait_for_timeout(450)
        pg.screenshot(path=str(shots / f"{name}-{scheme}.png"))

    def text(sel):   # the page skips drawing sections that are off screen (content-visibility), so look at it first
        el = pg.locator(sel)
        el.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
        pg.wait_for_timeout(150)
        return el.inner_text()

    def tall(sel):
        el = pg.locator(sel)
        el.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
        pg.wait_for_timeout(100)
        bb = el.bounding_box()
        check(bb and bb["height"] >= MIN and bb["x"] >= 0 and bb["x"] + bb["width"] <= 391, f"{sel} is {bb and int(bb['height'])}px tall or off the screen")

    sent = []   # anything the page sends while the owner types
    pg.goto(base + "/botbhai/", wait_until="load", timeout=60000)
    pg.wait_for_timeout(1500)
    pg.on("request", lambda r: sent.append(f"{r.method} {r.url[:80]}") if r.method != "GET" or not r.url.startswith(base) else None)

    check(pg.locator("#lossOut").is_hidden(), "a result shows before any number is typed")
    check(all(pg.locator(i).input_value() == "" for i in ("#lossMiss", "#lossBook", "#lossWorth")), "a box starts with a number in it")
    check("Work it out with your own numbers" in text("#lossBeside"), "the prices block does not point to the sum")
    tall("#lossBeside a")
    shot("#cost", "1-sum-empty")

    pg.fill("#lossMiss", "20"); pg.fill("#lossBook", "5")
    check(pg.locator("#lossOut").is_hidden(), "a result shows with only two numbers")
    pg.fill("#lossWorth", "800")
    check(text("#lossMonth") == "₹17,333", "20 missed, 5 booked, ₹800 each should read ₹17,333 a month")
    check("₹4,000 a week" in text("#lossHow"), "the working is not shown")
    shot("#loss", "2-sum-filled")
    beside = text("#lossBeside")
    check("₹17,333" in beside and "will not win back every one" in beside, "the owner's number is not beside the prices")
    shot("#founding", "3-prices-beside-your-number")
    shot("#lossBeside", "3b-prices-under-your-number")

    pg.fill("#lossBook", "25")
    check(pg.locator("#lossOut").is_hidden() and pg.locator("#loss-err").is_visible(), "more bookings than missed messages is accepted")
    shot("#loss", "4-wrong-entry")
    pg.fill("#lossBook", "5")
    check(pg.locator("#loss-err").is_hidden() and pg.locator("#lossOut").is_visible(), "the result does not come back after the fix")
    check(not sent, f"the page sent something while numbers were typed: {sent[:3]}")

    for k in ("q6", "q7", "q8", "q9", "q10"):
        s = pg.locator(f'summary[data-lk="{k}"]')
        s.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
        s.click()
        check(pg.locator(f'p[data-lk="a{k[1:]}"]').is_visible(), f"answer {k} does not open")
    shot('summary[data-lk="q6"]', "5-plain-answers")
    shot('summary[data-lk="q9"]', "8-meta-and-fees")
    check("not on WhatsApp yet" in text('p[data-lk="a9"]'), "the Meta answer must say WhatsApp is not on yet")
    check("1,000" in text('p[data-lk="a10"]'), "the fees answer must name Meta's 1,000 free replies a month")
    check(pg.locator("#demoSalon").is_hidden(), "the demo salon line shows although no link is set")

    pg.locator('.lang button[data-lang="te"]').first.evaluate("el=>el.click()")
    pg.wait_for_timeout(400)
    check(text("#ch").startswith("మిస్ అయిన"), "the Telugu button leaves the sum in English")
    check("52 వారాలు" in text("#lossHow"), "the working stays in English under Telugu")
    check(text('summary[data-lk="q6"]').startswith("ఇది నా సిబ్బంది"), "the new answers stay in English under Telugu")
    shot("#cost", "6-sum-telugu")
    shot("#loss", "6b-sum-result-telugu")
    shot('summary[data-lk="q6"]', "7-plain-answers-telugu")
    shot('summary[data-lk="q9"]', "9-meta-and-fees-telugu")
    check(text('summary[data-lk="q9"]').startswith("WhatsApp Business యాప్"), "the Meta question stays in English under Telugu")
    over = pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
    check(over <= 1, f"Telugu page runs {over}px past the screen edge")
    pg.locator('.lang button[data-lang="en"]').first.evaluate("el=>el.click()")
    pg.wait_for_timeout(400)
    check(text("#ch") == "What do missed messages cost your shop?", "the English button does not bring English back")

    over = pg.evaluate("document.documentElement.scrollWidth-document.documentElement.clientWidth")
    check(over <= 1, f"page runs {over}px past the screen edge")
    for sel in ("#lossMiss", "#lossBook", "#lossWorth", "#loss a.btn", 'summary[data-lk="q6"]', 'summary[data-lk="q7"]', 'summary[data-lk="q8"]', 'summary[data-lk="q9"]', 'summary[data-lk="q10"]'):
        tall(sel)
    check(pg.evaluate("document.querySelector('#cost').compareDocumentPosition(document.querySelector('#demo'))&4") == 4, "the sum is not before the demo")


def main():
    shots = None
    if "--shots" in sys.argv:
        shots = Path(sys.argv[sys.argv.index("--shots") + 1]); shots.mkdir(parents=True, exist_ok=True)
    srv, base = serve()
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme, device_scale_factor=2)
            pg.on("pageerror", lambda ex, s=scheme: bad.append(f"[{s}] js error: {str(ex)[:120]}"))
            try:
                run(pg, base, scheme, shots, bad)
            except Exception as ex:   # a missing part must read as a failure, with whatever pictures were taken kept
                bad.append(f"[{scheme}] stopped: {str(ex)[:200]}")
            pg.close()
        b.close()
    srv.shutdown()
    for x in bad:
        print("FAIL", x)
    print("PASS botbhai sum at 390 px" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
