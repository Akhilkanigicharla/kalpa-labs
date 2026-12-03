#!/usr/bin/env python3
"""Screenshots for Akhil: 390 px phone, light + dark, Today / Progress / Mock tests / More (+ the welcome step 1).
Sample progress of a GATE 2027 CS student on 4 Dec 2026 (clock pinned). Run build.py first.

  python3 03-kits/tracker-app/shots.py    ->  03-kits/tracker-app/screens/*.png
"""
import functools, http.server, json, pathlib, threading
from playwright.sync_api import sync_playwright

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / "screens"


def sample():
    kit = json.loads((HERE / "dist/gate-2027-cs/kit.json").read_text(encoding="utf-8"))
    ts = kit["topics"]
    topics = {}
    for i, t in enumerate(ts[:9]):                       # 9 topics studied over the last 2 weeks, some revised
        d = f"2026-11-{21 + i:02d}" if 21 + i <= 30 else f"2026-12-{21 + i - 30:02d}"
        topics[t["id"]] = {"s": [3, 2, 2, 2, 1, 2, 1, 1, 1][i], "d": d, "r": [4, 2, 2, 1, 0, 1, 0, 0, 0][i], "rd": ""}
    for t in ts[20:24]:
        topics[t["id"]] = {"s": 1, "d": "2026-11-25", "r": 1, "rd": "2026-11-26"}
    days = [f"2026-11-{d}" for d in range(21, 31)] + ["2026-12-01", "2026-12-02", "2026-12-03"]
    mocks = [{"id": f"m{i}", "at": i, "date": d, "name": n, "got": g, "total": 100, "tried": tr, "right": r}
             for i, (d, n, g, tr, r) in enumerate([("2026-11-08", "Full mock 1", 38.3, 52, 33), ("2026-11-15", "Full mock 2", 44.7, 55, 38),
                                                   ("2026-11-22", "Full mock 3", 41.0, 50, 37), ("2026-11-29", "Full mock 4", 52.7, 58, 45)])]
    return {"v": 2, "exam": "gate-2027-cs", "lang": "en", "theme": "system", "welcomed": True, "start": "2026-11-21", "topics": topics, "days": days,
            "mocks": mocks, "tm": {}, "mins": {"2026-12-03": 50}, "timer": None}


def main():
    OUT.mkdir(exist_ok=True)

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(HERE / "dist")))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/gate-2027-cs/"
    state = json.dumps(sample())
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, color_scheme=scheme, service_workers="block")
            pg = ctx.new_page(); pg.clock.install(time="2026-12-04T09:00:00")
            pg.goto(url); pg.wait_for_selector(".welcome .btn"); pg.wait_for_timeout(300)
            pg.screenshot(path=str(OUT / f"welcome-{scheme}.png"))
            pg.evaluate("s => localStorage.setItem('kalpa-tracker:gate-2027-cs:v2', s)", state)
            pg.reload(); pg.wait_for_selector(".task")
            for tab, name in (("Today", "today"), ("Progress", "progress"), ("Mock tests", "mocks"), ("More", "settings")):
                pg.get_by_role("button", name=tab, exact=True).click()
                if tab == "Progress":
                    pg.locator(".subj summary").first.click(); pg.evaluate("window.scrollTo(0, 0)")
                pg.wait_for_timeout(400)
                pg.screenshot(path=str(OUT / f"{name}-{scheme}.png"))   # what the phone screen shows
            ctx.close()
        b.close()
    srv.shutdown()
    print("\n".join(sorted(str(x.relative_to(HERE)) for x in OUT.glob("*.png"))))


if __name__ == "__main__":
    main()
