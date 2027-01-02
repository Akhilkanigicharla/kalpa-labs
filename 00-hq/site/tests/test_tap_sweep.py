"""Tap sweep: every visible link/button/input on the site, at 390 px, light + dark.

Fails if a form field runs past the screen edge, if a control is covered by something else (e.g. the bottom bar) after
scrolling to it, or if a button/standalone link is under 44 px tall.
Inline links inside running text are exempt from the size rule (WCAG 2.5.8).

Run:  python3 00-hq/site/tests/test_tap_sweep.py [URL] [/path/ ...]
Default serves 00-hq/site locally. Paths (e.g. /botbhai/add-ons/) sweep those pages instead of the home page.
"""
import functools, http.server, os, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1]
MIN = 44

TOP_JS = """([x,y])=>{const el=document.elementFromPoint(x,y);
 if(!el) return 'none';
 const c=el.closest('a,button,input,select,textarea,label');
 return c?c.outerHTML.slice(0,90):el.tagName+'.'+el.className}"""
# Where a finger lands: the middle of the control's widest line. A link that wraps onto two lines has an empty middle
# between them (Photo Studio's "the official page", false "covered" on every run from 26 Dec 2026).
POINT_JS = """el=>{const r=[...el.getClientRects()].sort((a,b)=>b.width*b.height-a.width*a.height)[0]||el.getBoundingClientRect();
 return [r.x+r.width/2,r.y+r.height/2]}"""
# Same size and place as Netlify's free-plan "Powered by Netlify" frame on a phone.
FAKE_BADGE = """addEventListener('DOMContentLoaded',()=>setTimeout(()=>{
 if(document.getElementById('nl-badge-frame')) return;
 const f=document.createElement('iframe');f.id='nl-badge-frame';f.title='Powered by Netlify';
 f.style.cssText='position:fixed;right:0;bottom:0;width:201px;height:64px;border:0;z-index:2147483645';
 document.body.appendChild(f)},300))"""
INLINE_JS = """el=>el.tagName==='A'&&!!el.closest('p,li,small,figcaption')
 &&!el.matches('.btn,[class*=btn],[role=button]')"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    h = functools.partial(Quiet, directory=str(SITE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def sweep(page):
    bad = []
    els = page.locator("a:visible, button:visible, input:visible, select:visible, textarea:visible")
    for i in range(els.count()):
        e = els.nth(i)
        skip = e.evaluate("el=>el.tagName==='A'&&el.classList.contains('skip')&&(el.getAttribute('href')||'').startsWith('#')")
        if skip:
            e.focus()  # a skip link shows only when focused (launch-exposure row 15): test it the way a keyboard user meets it
            page.wait_for_timeout(60)
        try:
            e.scroll_into_view_if_needed(timeout=2000)
        except Exception:
            continue
        page.wait_for_timeout(40)
        bb = e.bounding_box()
        if not bb or bb["width"] == 0 or bb["height"] == 0:
            continue
        if e.get_attribute("tabindex") == "-1" and bb["x"] < 0:
            continue  # spam honeypot, hidden off-screen on purpose
        vw = page.viewport_size["width"]
        if (e.evaluate("el=>['INPUT','SELECT','TEXTAREA'].includes(el.tagName)")
                and bb["x"] + bb["width"] > vw + 1):
            bad.append(f"off-screen: field {e.get_attribute('name')!r} ends at "
                       f"{int(bb['x'] + bb['width'])}px on a {vw}px screen")
        label = (e.inner_text(timeout=500) or e.get_attribute("aria-label")
                 or e.get_attribute("href") or "").strip().replace("\n", " ")[:40]
        mine = e.evaluate("el=>el.outerHTML.slice(0,90)")
        top = page.evaluate(TOP_JS, e.evaluate(POINT_JS))
        if top != mine and not top.startswith("<label"):
            # "if needed" leaves a control alone when any part of it is on screen, so it can sit in the strip behind the
            # bottom bar only because of where the last control was. A person scrolls it up; covered means it stays covered.
            e.evaluate("el=>el.scrollIntoView({block:'center',behavior:'instant'})")
            page.wait_for_timeout(40)
            top = page.evaluate(TOP_JS, e.evaluate(POINT_JS))
        if top != mine and not top.startswith("<label"):
            bad.append(f"covered: {label!r} under {top[:60]}")
        if (bb["height"] < MIN and e.evaluate("el=>['A','BUTTON'].includes(el.tagName)")
                and not e.evaluate(INLINE_JS)):
            bad.append(f"small: {label!r} {int(bb['width'])}x{int(bb['height'])}px")
        if skip:
            e.evaluate("el=>el.blur()")
    return bad


def main():
    args = sys.argv[1:]
    paths = [a for a in args if a.startswith("/")]
    url = next((a for a in args if not a.startswith("/")), None)
    srv = None
    if not url:
        srv, url = serve()
    targets = [url.rstrip("/") + p for p in paths] or [url]
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        runs = [("light", False), ("dark", False)] + ([("light+badge", True)] if srv else [])
        for target, (name, badge) in [(t, r) for t in targets for r in runs]:
            scheme = name.split("+")[0]
            if len(targets) > 1:
                name = f"{name} /{target.split('/', 3)[-1]}"
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True,
                            has_touch=True, color_scheme=scheme)
            if badge:
                pg.add_init_script(FAKE_BADGE)
            if os.environ.get('TAP_INIT_JS'):   # e.g. stub a browser API that crashes headless Chromium (A328)
                pg.add_init_script(os.environ['TAP_INIT_JS'])
            errs = []
            pg.on("pageerror", lambda ex: errs.append(str(ex)[:100]))
            pg.goto(target, wait_until="load", timeout=60000)
            pg.wait_for_timeout(1500)
            found = sweep(pg)
            if badge:  # with a simulated badge, being covered by it is a real failure
                found = [x.replace("IFRAME", "badge frame") for x in found]
            problems += [f"[{name}] {x}" for x in found]
            problems += [f"[{name}] js error: {x}" for x in errs]
            pg.close()
        b.close()
    if srv:
        srv.shutdown()
    # The Netlify "Powered by" badge only exists on the live site; it is a
    # dashboard setting, not our code, so report it separately.
    badge = [x for x in problems if "IFRAME" in x]
    real = [x for x in problems if "IFRAME" not in x]
    for x in badge:
        print("WARN (Netlify badge):", x)
    for x in real:
        print("FAIL", x)
    print("PASS tap sweep" if not real else f"{len(real)} problem(s)")
    sys.exit(1 if real else 0)


if __name__ == "__main__":
    main()
