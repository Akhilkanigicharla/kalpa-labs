"""Real product footage: records the kits tracker on a phone-sized screen with Playwright (Apache-2.0).

The first reel was only text on coloured cards (Akhil, 22 Dec 2026: "nothing to view just text"). A buyer should see the
app itself. This serves the built tracker (03-kits/tracker-app/dist, run build.py first) on localhost, opens it as a
390x844 phone at 2x, and records one short clip per scene: welcome with the language buttons, ticking tasks on Today,
opening a subject on Progress, and the Today screen in Telugu. Sample progress only; no real student's data.

    python3 00-hq/studio/record.py --exam tg-tet --out out/footage     -> out/footage/<scene>.webm + footage.json
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import pathlib
import shutil
import sys
import threading
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
DIST = ROOT / "03-kits" / "tracker-app" / "dist"
W, H, DSF = 390, 844, 2


def sample(exam: str, lang: str = "en") -> dict:
    """A believable two-week-old plan: 9 topics studied, some revised, a few due today."""
    ts = json.loads((DIST / exam / "kit.json").read_text(encoding="utf-8"))["topics"]
    topics = {}
    for i, t in enumerate(ts[:9]):
        d = f"2026-12-{8 + i:02d}"
        topics[t["id"]] = {"s": [3, 2, 2, 2, 1, 2, 1, 1, 1][i], "d": d, "r": [4, 2, 2, 1, 0, 1, 0, 0, 0][i], "rd": ""}
    days = [f"2026-12-{d:02d}" for d in range(8, 22)]
    return {"v": 2, "exam": exam, "lang": lang, "theme": "light", "welcomed": True, "start": "2026-12-08",
            "topics": topics, "days": days, "mocks": [], "tm": {}, "mins": {"2026-12-21": 45}, "timer": None}


def soft_scroll(pg, dy: int, ms: int = 1600, steps: int = 32):
    for _ in range(steps):
        pg.mouse.wheel(0, dy / steps)
        pg.wait_for_timeout(ms // steps)


def record(exam: str, out: pathlib.Path) -> dict:
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/{exam}/"
    key = f"kalpa-tracker:{exam}:v2"
    meta = {"exam": exam, "size": [W * DSF, H * DSF], "clips": {}}

    def clip(name: str, lang: str | None, steps):
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=DSF, is_mobile=True, has_touch=True,
                            color_scheme="light", service_workers="block", locale="en-IN",
                            record_video_dir=str(out / "_raw"), record_video_size={"width": W * DSF, "height": H * DSF})
        pg = ctx.new_page()
        pg.clock.install(time="2026-12-22T09:00:00")
        t0 = time.monotonic()
        if lang:  # open once to set the saved plan, then reload so the first frame we keep is the real screen
            pg.goto(url)
            pg.evaluate("([k, s]) => localStorage.setItem(k, s)", [key, json.dumps(sample(exam, lang))])
            pg.reload()
            pg.wait_for_selector(".task")
        else:
            pg.goto(url)
            pg.wait_for_selector(".welcome .btn")
        pg.wait_for_timeout(250)
        start = time.monotonic() - t0
        steps(pg)
        end = time.monotonic() - t0
        video = pg.video.path()
        ctx.close()
        dst = out / f"{name}.webm"
        shutil.move(video, dst)
        meta["clips"][name] = {"file": dst.name, "start": round(start, 2), "end": round(end, 2)}

    def welcome(pg):
        pg.wait_for_timeout(900)
        langs = pg.locator(".langs button")
        for i in (1, 2, 0):  # Telugu, Hindi, back to English: shows the three languages
            if langs.count() > i:
                langs.nth(i).click()
                pg.wait_for_timeout(700)
        pg.wait_for_timeout(500)

    def today(pg):
        pg.wait_for_timeout(700)
        tasks = pg.locator(".task:not(.done)")
        for i in range(min(2, tasks.count())):
            pg.locator(".task:not(.done)").first.click()
            pg.wait_for_timeout(1100)
        soft_scroll(pg, 260, 1200)
        pg.wait_for_timeout(500)

    def progress(pg):
        pg.get_by_role("button", name="Progress", exact=True).click()
        pg.wait_for_timeout(800)
        subj = pg.locator(".subj summary")
        if subj.count():
            subj.first.click()
            pg.wait_for_timeout(600)
        soft_scroll(pg, 520, 2200)
        pg.wait_for_timeout(600)

    def telugu(pg):
        pg.wait_for_timeout(1200)
        soft_scroll(pg, 300, 1500)
        pg.wait_for_timeout(900)

    with sync_playwright() as p:
        b = p.chromium.launch()
        clip("welcome", None, welcome)
        clip("today", "en", today)
        clip("progress", "en", progress)
        clip("telugu", "te", telugu)
        b.close()
    srv.shutdown()
    shutil.rmtree(out / "_raw", ignore_errors=True)
    (out / "footage.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    return meta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--exam", default="tg-tet")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if not (DIST / a.exam / "kit.json").exists():
        print(f"{DIST / a.exam} missing: run python3 03-kits/tracker-app/build.py first")
        return 2
    print(json.dumps(record(a.exam, pathlib.Path(a.out)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
