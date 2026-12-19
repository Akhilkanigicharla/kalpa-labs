"""HQ office page (hq-office-template.html, built by 00-hq/tools/hq_office.py) at 390 px: dashboards audit, 17 Dec 2026.

Every visible button and select is at least 44 px, nothing scrolls the page sideways, the page runs without errors in
normal and reduced motion, and the tap feedback is on the page. Run: python3 00-hq/design/test_hq_office_ux.py
"""
import functools, http.server, re, sys, tempfile, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
SMALL = """() => [...document.querySelectorAll('button, select')].filter(e => e.offsetParent).map(e => [e.id || e.textContent.trim(), e.getBoundingClientRect()])
  .filter(([, r]) => r.height < 44 || r.width < 44).map(([n, r]) => n + ' ' + Math.round(r.width) + 'x' + Math.round(r.height))"""


def main():
    tmp = Path(tempfile.mkdtemp())
    (tmp / "hq.html").write_text((HERE / "hq-office-template.html").read_text(encoding="utf-8"), encoding="utf-8")

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(tmp)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for motion in ("no-preference", "reduce"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, reduced_motion=motion)
            ctx.route(re.compile(r"fonts\.(googleapis|gstatic)\.com"), lambda r: r.fulfill(content_type="text/css", body=""))
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(f"http://127.0.0.1:{srv.server_port}/hq.html"); pg.wait_for_timeout(1500)
            bad += [f"[{motion}] under 44 px: {x}" for x in pg.evaluate(SMALL)]
            if pg.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                bad.append(f"[{motion}] page scrolls sideways")
            if not pg.evaluate("document.documentElement.classList.contains('kl-tap-on')"):
                bad.append(f"[{motion}] tap feedback not running")
            pg.locator("#t-roster").tap(); pg.wait_for_timeout(200)
            if pg.locator("#p-roster").is_hidden():
                bad.append(f"[{motion}] Roster tab did not open")
            bad += [f"[{motion}] page error: {e}" for e in errs]
            ctx.close()
        b.close()
    srv.shutdown()
    for x in bad:
        print("FAIL", x)
    print("PASS HQ office at 390 px (44 px controls, no sideways scroll, tap feedback, reduced motion)" if not bad else f"{len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
