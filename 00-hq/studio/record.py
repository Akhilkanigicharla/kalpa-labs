"""Real product footage: records the kits tracker on a phone-sized screen with Playwright (Apache-2.0).

The first reel was only text on coloured cards (Akhil, 22 Dec 2026: "nothing to view just text"). A buyer should see the
app itself. This serves the built tracker (03-kits/tracker-app/dist, run build.py first) on localhost, opens it as a
390x844 phone at 2x, and records one short clip per scene with Chrome's screencast at 2x: welcome with the language buttons, ticking tasks on Today,
opening a subject on Progress, and the Today screen in Telugu. Sample progress only; no real student's data.

    python3 00-hq/studio/record.py --exam tg-tet --out out/footage     -> out/footage/<scene>.webm + footage.json
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import os
import pathlib
import shutil
import subprocess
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


TAPS: list = []   # (wall time, x, y) of every tap in the clip being recorded; promo.py draws a touch ripple there


def tap(pg, locator, pause: int = 900):
    box = locator.bounding_box()
    if box:
        TAPS.append((time.time(), box["x"] + box["width"] / 2, box["y"] + box["height"] / 2 + pg.evaluate("window.scrollY")))
    locator.click()
    pg.wait_for_timeout(pause)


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
        """Chrome's own screencast at device pixels (crisp 2x frames; Playwright's video file is 1x and padded)."""
        ctx = b.new_context(viewport={"width": W, "height": H}, device_scale_factor=DSF, is_mobile=True, has_touch=True,
                            color_scheme="light", service_workers="block", locale="en-IN")
        pg = ctx.new_page()
        pg.clock.install(time="2026-12-22T09:00:00")
        if lang:  # set the saved plan, then reload so recording starts on the real screen
            pg.goto(url)
            pg.evaluate("([k, s]) => localStorage.setItem(k, s)", [key, json.dumps(sample(exam, lang))])
            pg.reload()
            pg.wait_for_selector(".task")
        else:
            pg.goto(url)
            pg.wait_for_selector(".welcome .btn")
        pg.wait_for_timeout(300)
        frames, folder = [], out / f"_{name}"
        folder.mkdir(parents=True, exist_ok=True)
        cdp = ctx.new_cdp_session(pg)

        def on_frame(ev):
            p = folder / f"{len(frames):05d}.jpg"
            p.write_bytes(base64.b64decode(ev["data"]))
            frames.append((p, ev["metadata"]["timestamp"]))
            cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        cdp.on("Page.screencastFrame", on_frame)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": W * DSF, "maxHeight": H * DSF,
                                          "everyNthFrame": 1})
        pg.wait_for_timeout(400)
        TAPS.clear()
        steps(pg)
        pg.wait_for_timeout(300)
        cdp.send("Page.stopScreencast")
        end_ts = time.time()
        ctx.close()
        if not frames:
            raise RuntimeError(f"no screencast frames for {name}")
        # frames arrive only when the screen changes: hold each one until the next (variable frame rate -> 30 fps)
        lst = folder / "list.txt"
        with open(lst, "w") as f:
            for k, (p, ts) in enumerate(frames):
                nxt = frames[k + 1][1] if k + 1 < len(frames) else max(ts + 0.5, min(end_ts, ts + 2.0))
                f.write(f"file '{p.name}'\nduration {max(0.02, nxt - ts):.3f}\n")
            f.write(f"file '{frames[-1][0].name}'\n")
        dst = out / f"{name}.mp4"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                        "-vf", f"scale={W * DSF}:{H * DSF}:flags=lanczos,fps=30,format=yuv420p", "-c:v", "libx264",
                        "-crf", "16", "-preset", "medium", str(dst)], check=True)
        shutil.rmtree(folder, ignore_errors=True)
        total = frames[-1][1] - frames[0][1] + 0.5
        t0 = frames[0][1]
        meta["clips"][name] = {"file": dst.name, "start": 0.0, "end": round(total, 2), "frames": len(frames),
                               "taps": [{"t": round(t - t0, 2), "x": round(x), "y": round(y)} for t, x, y in TAPS if t >= t0]}

    def welcome(pg):  # English only here; Telugu gets its own scene, so one scene never mixes languages
        pg.wait_for_timeout(1800)
        nxt = pg.locator(".welcome .btn").first
        if nxt.count():
            tap(pg, nxt, 1400)

    def today(pg):
        pg.wait_for_timeout(700)
        for _ in range(2):
            if pg.locator(".task:not(.done)").count():
                tap(pg, pg.locator(".task:not(.done)").first, 1100)
        soft_scroll(pg, 200, 1100)
        pg.wait_for_timeout(400)

    def progress(pg):
        tap(pg, pg.get_by_role("button", name="Progress", exact=True), 800)
        subj = pg.locator(".subj summary")
        if subj.count():
            tap(pg, subj.first, 700)
        soft_scroll(pg, 360, 1800)
        pg.wait_for_timeout(500)

    def telugu(pg):
        pg.wait_for_timeout(900)
        if pg.locator(".task:not(.done)").count():
            tap(pg, pg.locator(".task:not(.done)").first, 1100)
        soft_scroll(pg, 160, 1000)
        pg.wait_for_timeout(600)

    with sync_playwright() as p:
        b = p.chromium.launch()
        clip("welcome", None, welcome)
        clip("today", "en", today)
        clip("progress", "en", progress)
        clip("telugu", "te", telugu)
        b.close()
    srv.shutdown()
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
