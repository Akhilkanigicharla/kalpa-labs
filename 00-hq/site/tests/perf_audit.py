"""Phone speed + smoothness audit of every public Kalpa Labs page (A-perf, 11 Dec 2026: "it lags when I open").

Lighthouse (mobile, simulated slow 4G + 4x CPU) gives the load numbers; a Playwright run on a 390 px phone with the CPU
slowed 4x (a mid-range Android) records every animation frame for 3 s idle and 5 s of scrolling, so lag that Lighthouse
never sees (animations, scroll handlers, canvas loops) is counted too: frames per second, share of janky frames (> 34 ms),
worst frame and main-thread long tasks.

Run:  python3 00-hq/site/tests/perf_audit.py SITE_DIR OUT_DIR [--label before] [--lh-runs 3]
SITE_DIR is a staged site tree (00-hq/site plus kits/app/<exam>/ from 03-kits/tracker-app/build.py).
Writes OUT_DIR/<label>.json and phone screenshots OUT_DIR/shots/<label>-<page>-<light|dark>.png.
"""
import argparse, functools, http.server, json, os, statistics, subprocess, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

PAGES = [("home", "/"), ("kits", "/kits/"), ("kit-tgpsc-group2", "/kits/tgpsc-group2/"),
         ("kit-tgpsc-group3", "/kits/tgpsc-group3/"), ("kit-ssc-cgl", "/kits/ssc-cgl/"),
         ("kit-gate-2027-cs", "/kits/gate-2027-cs/"), ("privacy", "/privacy.html"), ("404", "/404.html"),
         ("tracker", "/kits/app/tgpsc-group-2/")]

PROBE = """(() => { const P = window.__perf = {frames: [], long: [], lcp: 0, cls: 0};
 let last = 0; const loop = t => { if (last) P.frames.push(t - last); last = t; requestAnimationFrame(loop); };
 requestAnimationFrame(loop);
 const obs = (type, fn) => { try { new PerformanceObserver(l => l.getEntries().forEach(fn)).observe({type, buffered: true}); } catch (e) {} };
 obs('longtask', e => P.long.push(e.duration));
 obs('largest-contentful-paint', e => { P.lcp = e.startTime; });
 obs('layout-shift', e => { if (!e.hadRecentInput) P.cls += e.value; });
})();"""

READ = """() => { const P = window.__perf, f = P.frames.slice(), l = P.long.slice(); P.frames.length = 0; P.long.length = 0;
 return {frames: f, long: l}; }"""


def serve(root):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"


def frame_stats(d):
    f = [x for x in d["frames"] if x > 0]
    if not f:
        return {"fps": 0, "jank_pct": 100, "worst_ms": 0, "long_ms": round(sum(d["long"]))}
    return {"fps": round(1000 / statistics.mean(f), 1), "jank_pct": round(100 * sum(x > 34 for x in f) / len(f), 1),
            "worst_ms": round(max(f)), "long_ms": round(sum(d["long"]))}


def smooth(pw, base, path, shots, label, name):
    br = pw.chromium.launch()
    out = {}
    try:
        for scheme in ("light", "dark"):
            ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=3, is_mobile=True,
                                 has_touch=True, color_scheme=scheme)
            pg = ctx.new_page()
            pg.add_init_script(PROBE)
            if scheme == "light":
                cdp = ctx.new_cdp_session(pg)
                cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            pg.goto(base + path, wait_until="load")
            pg.wait_for_timeout(1500)
            pg.screenshot(path=str(shots / f"{label}-{name}-{scheme}.png"))
            if scheme == "light":
                out["load"] = pg.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0] || {};
                  const fcp = performance.getEntriesByName('first-contentful-paint')[0];
                  return {fcp_ms: Math.round(fcp ? fcp.startTime : 0), lcp_ms: Math.round(window.__perf.lcp),
                          load_ms: Math.round(n.loadEventEnd || 0), cls: +window.__perf.cls.toFixed(3)}; }""")
                pg.evaluate(READ)
                pg.wait_for_timeout(3000)
                out["idle"] = frame_stats(pg.evaluate(READ))
                h = pg.evaluate("document.documentElement.scrollHeight - innerHeight")
                pg.mouse.move(195, 420)
                for k in range(50):  # 5 s: down the page, then back up
                    pg.mouse.wheel(0, 260 if k < 30 or h < 900 else -390)
                    pg.wait_for_timeout(100)
                out["scroll"] = frame_stats(pg.evaluate(READ))
            ctx.close()
    finally:
        br.close()
    return out


def lighthouse(url, chrome, runs):
    res = []
    for _ in range(runs):
        p = subprocess.run(["npx", "-y", "lighthouse@12.8.2", url, "--quiet", "--output=json", "--output-path=stdout",
                            "--form-factor=mobile", "--only-categories=performance,accessibility,best-practices,seo",
                            "--chrome-flags=--headless=new --no-sandbox"],
                           capture_output=True, text=True, env={**os.environ, "CHROME_PATH": chrome}, timeout=240)
        try:
            j = json.loads(p.stdout)
        except ValueError:
            continue
        a, c = j["audits"], j["categories"]
        res.append({"perf": round(100 * (c["performance"]["score"] or 0)),
                    "a11y": round(100 * (c["accessibility"]["score"] or 0)),
                    "bp": round(100 * (c["best-practices"]["score"] or 0)),
                    "seo": round(100 * (c["seo"]["score"] or 0)),
                    "fcp_s": round(a["first-contentful-paint"]["numericValue"] / 1000, 2),
                    "lcp_s": round(a["largest-contentful-paint"]["numericValue"] / 1000, 2),
                    "tbt_ms": round(a["total-blocking-time"]["numericValue"]),
                    "cls": round(a["cumulative-layout-shift"]["numericValue"], 3),
                    "si_s": round(a["speed-index"]["numericValue"] / 1000, 2),
                    "kb": round(a["total-byte-weight"]["numericValue"] / 1024)})
    if not res:
        return None
    res.sort(key=lambda r: r["perf"])
    return res[len(res) // 2]  # median run by score


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("out")
    ap.add_argument("--label", default="after")
    ap.add_argument("--lh-runs", type=int, default=3, help="0 = skip Lighthouse")
    ap.add_argument("--pages", default="", help="comma list of page names (default: all)")
    ap.add_argument("--repeat", type=int, default=1, help="phone runs per page; numbers are averaged")
    a = ap.parse_args()
    pages = [p for p in PAGES if not a.pages or p[0] in a.pages.split(",")]
    out = Path(a.out)
    shots = out / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    base = serve(Path(a.site).resolve())
    report = {}
    with sync_playwright() as pw:
        chrome = pw.chromium.executable_path
        for name, path in pages:
            runs = [smooth(pw, base, path, shots, a.label, name) for _ in range(a.repeat)]
            phone = runs[0] if len(runs) == 1 else {
                part: {k: round(statistics.mean(r[part][k] for r in runs), 3 if part == "load" and k == "cls" else 1)
                       for k in runs[0][part]} for part in runs[0]}
            r = {"path": path, "phone": phone}
            r["lighthouse"] = lighthouse(base + path, chrome, a.lh_runs) if a.lh_runs else None
            report[name] = r
            print(name, json.dumps(r), flush=True)
    (out / f"{a.label}.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
