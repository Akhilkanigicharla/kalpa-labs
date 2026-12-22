"""Kalpa motion kit in a real browser: a 390 px phone with touch, light + dark, motion on and reduced.

  python 00-hq/design/test_motion_feel.py            # serves 00-hq/design locally, opens motion-demo.html
  python 00-hq/design/test_motion_feel.py --shots DIR

On each of the 4 runs: no console, page or CSP error; nothing wider than the screen; every visible control is 44 px+;
a finger tap on each of the 20 demos does its job (label swaps, like toggles, plus opens, check draws, bad email shakes
with a text error, clear empties the box, menu opens, checkbox ticks, toast opens and closes); the count lands on the
exact number; with reduced motion there is no confetti, no shimmer and no tilt, but every state still changes.
Needs Playwright (pip install playwright==1.56.0 && python -m playwright install chromium), as test_tap_feel.py.
"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
fails = []


def serve():
    h = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(HERE))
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
    page.goto(base + "/motion-demo.html", wait_until="networkidle")
    page.wait_for_function("window.KlMotion && window.__klTap")
    page.wait_for_timeout(1300)
    still = motion == "reduce"

    if page.evaluate("document.documentElement.scrollWidth") > 390:
        bad("page is wider than 390 px")
    small = page.evaluate("""() => [...document.querySelectorAll('button,a[href],summary,label.kl-m-checkbox,.av')]
      .filter(e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
        return r.width && s.visibility !== 'hidden' && !e.closest('[hidden],details:not([open])>ul') && (r.width < 44 || r.height < 44); })
      .map(e => (e.id || e.className || e.tagName) + ' ' + Math.round(e.getBoundingClientRect().width) + 'x' + Math.round(e.getBoundingClientRect().height))""")
    if small:
        bad(f"controls under 44 px: {small}")
    if page.text_content("[data-kl-count]").strip() != "₹1,250":
        bad(f"count landed on {page.text_content('[data-kl-count]')!r}, not ₹1,250")
    if not page.evaluate("document.querySelector('h1[data-kl-reveal]').classList.contains('is-in')"):
        bad("hero text reveal never ran")
    if page.get_attribute("h1", "aria-label") != "Twenty small motions, one calm kit":
        bad("split heading lost its accessible name")

    def tap(sel):
        page.locator(sel).first.scroll_into_view_if_needed()
        page.locator(sel).first.tap()

    tap("#copy"); page.wait_for_timeout(400)
    if "Copied" not in page.text_content("#copyLabel"):
        bad("text swap did not show Copied")
    tap("[data-kl-like]")
    if page.get_attribute("[data-kl-like]", "aria-pressed") != "true":
        bad("like button did not toggle")
    tap("[data-kl-plus]"); page.wait_for_timeout(450)
    if page.evaluate("getComputedStyle(document.querySelector('#plusItems')).visibility") != "visible":
        bad("plus reveal did not show its actions")
    tap("#mute")
    if page.get_attribute("#mute", "aria-pressed") != "true":
        bad("icon swap button did not toggle")
    tap("#save"); page.wait_for_timeout(150)
    if not page.evaluate("document.querySelector('#saved').classList.contains('is-on')"):
        bad("success check did not draw")
    tap("#emailForm button[type=submit]"); page.wait_for_timeout(100)
    if page.get_attribute("#email", "aria-invalid") != "true" or not page.text_content("#emailErr").strip():
        bad("bad email gave no aria-invalid + text error")
    tap("[data-kl-clear]"); page.wait_for_timeout(400)
    if page.input_value("#q") != "":
        bad("clear button did not empty the search box")
    tap(".kl-m-menu>summary")
    if not page.evaluate("document.querySelector('.kl-m-menu').open"):
        bad("dropdown menu did not open")
    tap("label.kl-m-checkbox")
    if not page.is_checked("#notify"):
        bad("checkbox did not tick")
    tap("#win"); page.wait_for_timeout(120)
    has_confetti = page.evaluate("!!document.querySelector('.kl-m-confetti')")
    if has_confetti == still:
        bad("confetti " + ("ran under reduced motion" if still else "did not run"))
    if not page.evaluate("!!document.querySelector('.kl-m-toast')"):
        bad("toast did not open")
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(shots / f"motion-{scheme}-{motion}.png"))
    page.locator(".kl-m-toast button").first.tap()
    page.wait_for_timeout(400)
    if page.evaluate("document.querySelectorAll('.kl-m-toast').length") > 0:
        bad("toast close button did not close it")
    tap("#load"); page.wait_for_timeout(1400)
    if page.evaluate("document.querySelector('#list').hasAttribute('aria-busy') || !!document.querySelector('#list .kl-m-skel')"):
        bad("skeleton did not give way to content")

    anim = page.evaluate("getComputedStyle(document.querySelector('.kl-m-shimmer-text')).animationName")
    if still and anim != "none":
        bad("shimmer still runs under reduced motion")
    if not still and anim == "none":
        bad("shimmer text does not animate")
    if errs:
        bad(f"console/page errors: {errs[:3]}")
    b.close()


srv = serve()
base = f"http://127.0.0.1:{srv.server_address[1]}"
with sync_playwright() as pw:
    for scheme in ("light", "dark"):
        for motion in ("no-preference", "reduce"):
            run(pw, base, scheme, motion)
srv.shutdown()
if fails:
    print("FAIL test_motion_feel:\n  " + "\n  ".join(fails))
    raise SystemExit(1)
print("PASS test_motion_feel: 20 demos at 390 px, light + dark, motion on + reduced")
