"""Kalpa grove kit in a real browser: a 390 px phone with touch, motion on and reduced (GROVE-10.md).

  node 00-hq/design/render_pay_pages.mjs                     # writes the checkout pages the site serves from a function
  python 00-hq/design/test_grove_feel.py [--shots DIR]

The demo page: every part does its job by touch, nothing is wider than the screen, controls are 44 px or more, and with
less motion asked for, every part shows its finished state. Then the real pages: home, a kit page and the checkout, with
no console error, the buy bar only after the price card has gone, and the checkout step moving on after a payment.
Needs Playwright (pip install playwright==1.56.0 && python -m playwright install chromium).
"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
SHOTS = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
fails = []


def serve(root):
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    http.server.SimpleHTTPRequestHandler.log_message = lambda *a: None
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def until(page, js, arg=None, timeout=5000):
    """page.wait_for_function runs its text inside the page, which our security rule forbids; ask from outside instead."""
    for _ in range(timeout // 100):
        if page.evaluate(js, arg):
            return
        page.wait_for_timeout(100)
    fails.append(f"{page.url.rsplit('/', 2)[-2:]}: never became true: {js[:90]} {arg or ''}")


def shot(page, name):
    if SHOTS:
        SHOTS.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(SHOTS / f"{name}.png"))


def opened(browser, url, motion, tag):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, reduced_motion=motion)
    page, errs = ctx.new_page(), []
    page.on("console", lambda m: m.type == "error" and errs.append(m.text + " " + (m.location or {}).get("url", "")))
    page.on("pageerror", lambda e: errs.append(str(e)))
    # the static test server has no Netlify functions: answer the public reviews call the way reviews.mjs does before any
    # review exists (200, empty list), as 03-kits/shop/test_shop.py does, so a kit page is swept as a buyer sees it today
    page.route("**/reviews/api/**", lambda r: r.fulfill(status=200, content_type="application/json",
                                                         body='{"count":0,"average":null,"reviews":[]}'))
    page.goto(url, wait_until="load")
    until(page, "!!window.KlGrove")
    bad = lambda ok, what: ok or fails.append(f"{tag}/{motion}: {what}")
    bad(page.evaluate("document.documentElement.scrollWidth") <= 390, "wider than the screen")
    small = page.evaluate("""() => [...document.querySelectorAll('[class*=kl-g-] button,.kl-g-buybar a')].map(e => [e.textContent || e.ariaLabel, e.getBoundingClientRect()])
      .filter(([, r]) => r.width && (r.width < 44 || r.height < 44)).map(([t, r]) => t + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))""")
    bad(not small, f"controls under 44 px: {small}")
    return ctx, page, errs, bad


def into_view(page, sel):
    page.evaluate("s => document.querySelector(s).scrollIntoView({block: 'center', behavior: 'instant'})", sel)


def gallery(page, bad):
    into_view(page, ".kl-g-gallery")
    out = page.locator(".kl-g-nav output")
    n = page.locator(".kl-g-track > li").count()
    bad(out.inner_text() == f"1 of {n}", f"gallery starts at {out.inner_text()}")
    for i in range(2, n + 1):
        page.get_by_role("button", name="Next screen").tap()
        until(page, "t => document.querySelector('.kl-g-nav output').textContent === t", f"{i} of {n}")
    bad(page.get_by_role("button", name="Next screen").get_attribute("aria-disabled") == "true", "Next stays on at the last picture")
    page.get_by_role("button", name="Previous screen").tap()
    until(page, "t => document.querySelector('.kl-g-nav output').textContent === t", f"{n - 1} of {n}")
    until(page, "() => [...document.querySelectorAll('.kl-g-track img')].every(i => i.complete && i.naturalWidth)")


def buybar(page, bad):
    page.evaluate("scrollTo({top: 0, behavior: 'instant'})"); page.wait_for_timeout(400)
    bad(not page.locator(".kl-g-buybar").is_visible(), "the buy bar shows while the price card is on screen or still below")
    page.evaluate("scrollBy({top: document.querySelector('#buy').getBoundingClientRect().bottom + 200, behavior: 'instant'})"); page.wait_for_timeout(500)
    bad(page.locator(".kl-g-buybar").is_visible(), "the buy bar does not rise after the price card has gone")


def demo(browser, base, motion):
    still = motion == "reduce"
    ctx, page, errs, bad = opened(browser, base + "/00-hq/design/grove-demo.html", motion, "demo")
    leaves = page.locator(".kl-g-leaves svg").count()
    bad(leaves == (0 if still else 6), f"{leaves} leaves")
    into_view(page, ".kl-g-branch"); page.wait_for_timeout(1500)
    bad(page.evaluate("parseFloat(getComputedStyle(document.querySelector('.kl-g-branch .st')).strokeDashoffset)") == 0, "the branch did not finish growing")
    shot(page, f"demo-1-{motion}")
    into_view(page, "[data-kl-turn]"); page.wait_for_timeout(400)
    if not still:
        until(page, "!!document.querySelector('.kl-g-turn .is-on')?.textContent.includes('hai')")
    until(page, "document.querySelector('[data-kl-turn]').textContent === '\"slot undha?\"'", timeout=8000)
    page.locator(".kl-g-light").tap()
    bad(page.locator(".kl-g-light.is-lit").count() == 1, "touching the card does not light its edge")
    page.get_by_role("button", name="हिन्दी").tap(); page.wait_for_timeout(450)
    off = page.evaluate("""() => { const a = document.querySelector('.kl-g-pill').getBoundingClientRect(), b = document.querySelector('.kl-g-pick [aria-pressed=true]').getBoundingClientRect();
      return Math.abs(a.left - b.left) + Math.abs(a.width - b.width) + Math.abs(a.top - b.top); }""")
    bad(off < 2, f"the sliding pick stops {off:.1f} px away from the choice")
    gallery(page, bad); shot(page, f"demo-2-{motion}")
    page.locator(".kl-g-compare input").focus(); page.keyboard.press("End")
    bad(page.evaluate("document.querySelector('.kl-g-compare').style.getPropertyValue('--cut')") == "100%", "the slider does not move the picture")
    buybar(page, bad)
    into_view(page, "#steps"); page.locator("#go").tap()
    bad(page.locator("#steps .is-done").count() == 2 and page.locator("#steps [aria-current=step]").inner_text().strip() == "Get your kit", "the steps did not move on")
    page.wait_for_timeout(600); shot(page, f"demo-3-{motion}")
    into_view(page, ".kl-g-strip")
    if still:
        bad(page.locator(".kl-g-strip button").count() == 0 and page.locator(".kl-g-strip li").count() == 6, "the strip must stand still")
    else:
        page.get_by_role("button", name="Pause").tap()
        spot = lambda: page.evaluate("document.querySelector('.kl-g-strip ul').getBoundingClientRect().left")
        one = spot(); page.wait_for_timeout(300)
        bad(abs(spot() - one) < .5 and page.get_by_role("button", name="Play").count() == 1, "Pause does not stop the strip")
        page.wait_for_timeout(5200); bad(page.locator(".kl-g-leaves").count() == 0, "the leaves never leave the page")
    bad(not errs, f"console errors: {errs}")
    ctx.close()


def real(browser, base, motion):
    ctx, page, errs, bad = opened(browser, base + "/", motion, "home")
    page.wait_for_timeout(600); shot(page, f"home-top-{motion}")
    page.locator(".lang [data-lang=te]").tap(); page.wait_for_timeout(450)
    bad("స్లాట్" in page.locator("[data-i=h_h]").inner_text(), "the headline with the turning phrase does not switch to Telugu")
    page.locator(".lang [data-lang=en]").tap()
    bad(page.locator("[data-i=h_h]").inner_text().startswith("From"), "the headline does not come back in English")
    into_view(page, ".kl-g-branch"); page.wait_for_timeout(1500); shot(page, f"home-branch-{motion}")
    into_view(page, ".offer.kl-g-light"); page.locator(".offer.kl-g-light h3").first.tap(); page.wait_for_timeout(250); shot(page, f"home-price-{motion}")
    bad(not errs, f"console errors: {errs}"); ctx.close()

    ctx, page, errs, bad = opened(browser, base + "/kits/ssc-cgl/", motion, "kit")
    page.wait_for_timeout(900); shot(page, f"kit-top-{motion}")
    buybar(page, bad); gallery(page, bad); page.wait_for_timeout(500); shot(page, f"kit-gallery-{motion}")
    bad(not errs, f"console errors: {errs}"); ctx.close()

    ctx, page, errs, bad = opened(browser, base + "/kits/pay/ssc-cgl/", motion, "checkout")
    page.wait_for_timeout(400); shot(page, f"checkout-{motion}")
    bad(page.locator("#steps [aria-current=step]").inner_text().strip() == "Email and payment", "checkout does not start at the payment step")
    page.evaluate("KlGrove.step(document.getElementById('steps'), 3)"); page.wait_for_timeout(600); shot(page, f"checkout-paid-{motion}")
    bad(page.locator("#steps .is-done").count() == 2, "checkout steps do not move on after a payment")
    errs = [e for e in errs if "razorpay" not in e.lower() and "local-network-access" not in e.lower()]   # the payment window needs the internet, and the headless test has no local-network grant
    bad(not errs, f"console errors: {errs}"); ctx.close()


if __name__ == "__main__":
    repo, site = serve(ROOT), serve(ROOT / "00-hq" / "site")
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        for motion in ("no-preference", "reduce"):
            demo(b, repo, motion); real(b, site, motion)
        b.close()
    if fails:
        print("FAIL test_grove_feel:\n  " + "\n  ".join(fails)); raise SystemExit(1)
    print("PASS test_grove_feel: ten parts by touch, and home, kit page and checkout, with motion on and reduced")
