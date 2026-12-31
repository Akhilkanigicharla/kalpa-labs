"""Kalpa Thali store app tap sweep (CLAUDE.md rule 5), on the web build of the same React Native screens.
React Native Web draws Pressables as <div role="button|tab|radio">, so this checks those roles too: every control
is at least 44 px tall, nothing is covered at its centre, no field runs off a 390 px screen. Light + dark.
Build first: cd 02-jobcard/apps/thali/mobile && npx expo export --platform web --output-dir dist
Run: python3 02-jobcard/apps/thali/mobile/test/tap_sweep.py [--shots DIR]   (CHROME=/path/to/chrome for a local Chrome)"""
import functools, http.server, os, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

DIST = Path(__file__).resolve().parents[1] / "dist"
MIN = 44
CONTROLS = "[role=button]:visible, [role=tab]:visible, [role=radio]:visible, input:visible, textarea:visible"
CHECK_JS = """el => { const r = el.getBoundingClientRect(); const x = r.left + r.width / 2, y = r.top + r.height / 2;
  const top = document.elementFromPoint(x, y);
  return { h: r.height, w: r.width, right: r.right, covered: !(top && (el === top || el.contains(top) || top.contains(el))),
    over: top ? top.outerHTML.slice(0, 60) : '', label: (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 30) }; }"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def sweep(pg):
    bad = []
    els = pg.locator(CONTROLS)
    for i in range(els.count()):
        e = els.nth(i)
        try:
            e.scroll_into_view_if_needed(timeout=2000)
        except Exception:
            continue
        pg.wait_for_timeout(30)
        r = e.evaluate(CHECK_JS)
        if r["w"] == 0 or r["h"] == 0:
            continue
        if r["right"] > 391:
            bad.append(f"off-screen: {r['label']!r} ends at {int(r['right'])}px")
        if r["covered"]:
            bad.append(f"covered: {r['label']!r} under {r['over']}")
        if r["h"] < MIN and e.get_attribute("type") != "checkbox":
            bad.append(f"small: {r['label']!r} {int(r['w'])}x{int(r['h'])}px")
    return bad


def main():
    shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    assert (DIST / "index.html").exists(), "build the web version first (see the docstring)"
    srv, url = serve()
    problems = []
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}
        b = p.chromium.launch(**kw)
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
            errs = []
            pg.on("pageerror", lambda ex: errs.append(str(ex)[:120]))
            tid = lambda k: pg.locator(f"[data-testid='{k}']").first  # noqa: E731

            def check(name):
                pg.wait_for_timeout(300)
                problems.extend(f"[{scheme} {name}] {x}" for x in sweep(pg))
                if shots:
                    pg.screenshot(path=str(shots / f"app-{name}-{scheme}.png"), full_page=False)

            pg.goto(url, wait_until="load"); pg.evaluate("localStorage.clear()"); pg.reload(wait_until="load")
            tid("see-target").click()
            assert pg.get_by_text("Enter an age from 13 to 100.").count() == 1, "setup errors not shown"
            tid("age").fill("34"); tid("height").fill("168"); tid("weight").fill("82"); tid("seg-female").click()
            tid("seg-lose").click(); tid("see-target").click(); tid("target-kcal").wait_for()
            check("setup")
            tid("start").click(); tid("kcal-left").wait_for()
            # Tamil meal, typed the way the keyboard mic writes it
            tid("tab-settings").click(); tid("seg-ta").click(); tid("tab-log").click()
            tid("say").fill("ரெண்டு இட்லி, ஒரு கிண்ணம் சாம்பார், irandu dosai, xyzzy")
            tid("read").click(); pg.get_by_text("கிடைத்தவை").wait_for()
            check("log-ta")
            tid("add-all").click(); tid("kcal-left").wait_for()
            check("today-ta")
            # English: search, portion with oil, custom food with worst-case text
            tid("tab-settings").click(); tid("seg-en").click(); tid("tab-log").click()
            tid("search").fill("biryani"); tid("food-chicken-biryani").click(); tid("plus").click(); tid("seg-restaurant").click()
            check("portion")
            tid("add").click(); tid("kcal-left").wait_for()
            tid("tab-log").click(); tid("custom").click()
            tid("c-name").fill("Ammamma special gongura mutton pulao with extra ghee 🍛🔥 <b>x</b>")
            tid("c-kcal").fill("210"); tid("c-grams").fill("350"); tid("c-add").click(); tid("kcal-left").wait_for()
            assert pg.locator("b b").count() == 0, "markup was injected"
            n = pg.locator("[data-testid='del']").count()
            tid("del").click(); pg.get_by_text("Undo").click()
            assert pg.locator("[data-testid='del']").count() == n, "undo failed"
            check("today")
            tid("tab-progress").click(); tid("kg").fill("81.4"); tid("add-weight").click(); pg.get_by_text("81.4 kg").wait_for()
            check("progress")
            tid("tab-settings").click(); pg.get_by_text("₹149").or_(pg.get_by_text("$5.99")).first.wait_for()
            tid("trial").click()
            check("settings")
            problems.extend(f"[{scheme}] js error: {e}" for e in errs)
            pg.close()
        b.close()
    srv.shutdown()
    for x in problems:
        print("FAIL", x)
    print("PASS tap sweep (thali store app, 7 screens x light+dark)" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
