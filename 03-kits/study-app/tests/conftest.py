"""Shared fixtures for the study app's phone tests (Playwright Chromium, 390 px), in the tracker app's pattern.
The build runs once for three exams (Telugu-first TGPSC Group 2, TGPSC Group 4 with its checked practice paper, SSC CGL
with a papers choice), served on 127.0.0.1. The clock is pinned so dates in the tests never drift."""
import functools, http.server, importlib.util, pathlib, sys, threading

import pytest

HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build  # noqa: E402

_s = importlib.util.spec_from_file_location("tap", ROOT / "00-hq/site/tests/test_tap_sweep.py")
TAP = importlib.util.module_from_spec(_s)
_s.loader.exec_module(TAP)
DAY = "2026-12-23T09:00:00"          # a Wednesday
EXAMS = ["tgpsc-group-2", "tgpsc-group-4", "ssc-cgl"]


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("study") / "dist"
    assert build.main(["--out", str(out)] + [x for e in EXAMS for x in ("--only", e)]) == 0

    class Q(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".webmanifest": "application/manifest+json"}

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield out, f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def phone(browser, url, scheme="light", **kw):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme,
                              accept_downloads=True, service_workers="allow", **kw)
    pg = ctx.new_page()
    pg.clock.install(time=DAY)
    pg.errors, pg.outside = [], []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)[:160]))
    pg.on("console", lambda m: m.type == "error" and pg.errors.append(m.text[:160]))
    pg.on("request", lambda r: not r.url.startswith(url) and not r.url.startswith(("data:", "blob:")) and pg.outside.append(r.url))
    return ctx, pg


def next_step(pg):
    """Tap Next and wait until the step counter moves (each step re-renders the card)."""
    from playwright.sync_api import expect
    before = pg.locator(".onboard .step").inner_text()
    pg.locator(".onboard .btn.primary").click()
    expect(pg.locator(".onboard .step")).not_to_have_text(before)


def onboard(pg, url, exam="tgpsc-group-2", lang="te", date="2027-06-01", shots=None):
    """Walk the first-open steps like a student; `shots` (a callable) runs on every step, e.g. the tap sweep."""
    from playwright.sync_api import expect
    pg.goto(url)
    expect(pg.locator(".onboard")).to_be_visible()
    step = shots or (lambda: None)
    step()
    pg.locator(f'.chip[data-v="{lang}"]').click()
    next_step(pg)
    step()
    pg.locator(f'[data-exam="{exam}"]').click()
    expect(pg.locator(f'[data-exam="{exam}"][aria-checked="true"]')).to_be_visible()
    next_step(pg)
    if pg.locator(".check input").count():
        step()
        pg.locator(".check input").first.check()
        next_step(pg)
    step()
    pg.locator("#examDate").fill(date)
    next_step(pg)
    step()
    next_step(pg)          # hours and days: keep the defaults (3 h, 5 days)
    step()
    while pg.locator(".subj.quiz .btn.opt").count():
        pg.locator(".subj.quiz .btn.opt").first.click()
    for g in pg.locator('.subj .chips[role=radiogroup]').all():
        g.locator('[data-v="1"]').click()
    next_step(pg)
    step()
    pg.locator("#startPlan").click()
    expect(pg.locator(".hero")).to_be_visible()


def no_sideways(pg):
    assert pg.evaluate("document.scrollingElement.scrollWidth") <= 391, "page scrolls sideways"


def reviews(pg):
    """Rows in the IndexedDB review log, read the way the app stores them."""
    return pg.evaluate("""() => new Promise((ok, no) => { const r = indexedDB.open('kalpa-study');
      r.onsuccess = () => { const q = r.result.transaction('reviews').objectStore('reviews').getAll(); q.onsuccess = () => ok(q.result); q.onerror = no; };
      r.onerror = no; })""")


def hide_toast(pg):
    pg.evaluate("const el = document.getElementById('toast'); if (el) el.hidden = true")


class InDialog:
    """The template sweep, scoped to an open modal: controls behind a modal are covered on purpose (tracker pattern)."""
    def __init__(self, pg, sel="#dlg[open]"):
        self.pg, self.sel = pg, sel

    def locator(self, q):
        return self.pg.locator(self.sel).locator(q)

    def __getattr__(self, k):
        return getattr(self.pg, k)
