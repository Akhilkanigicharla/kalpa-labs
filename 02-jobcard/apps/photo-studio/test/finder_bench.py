"""Face finder check in real Chromium: the vendored MediaPipe files load under the page's own CSP, and how long they take.

Run (needs Playwright Chromium; CI: .github/workflows/apps-taps.yml, job "finder"):
    python3 02-jobcard/apps/photo-studio/test/finder_bench.py
Prints one JSON line (also appended to $GITHUB_STEP_SUMMARY when set). Fails on a CSP violation, a page error, or when the
finder cannot start. The test photo is a plain gradient (no face), so "faces" is 0: this measures loading and model run
time, not accuracy. A CI runner is a desktop CPU with software WebGL; phones need their own measurement (README).
"""
import functools, http.server, json, os, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]

JS = """async () => {
  const { loadVision, analyse } = await import('./vision.mjs');
  const t0 = performance.now();
  await loadVision();
  const load = performance.now() - t0;
  const c = document.createElement('canvas'); c.width = 1536; c.height = 2048;
  const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 1536, 2048);
  gr.addColorStop(0, '#f0f0f0'); gr.addColorStop(1, '#806040'); g.fillStyle = gr; g.fillRect(0, 0, 1536, 2048);
  const runs = [];
  for (let i = 0; i < 3; i++) { const r = await analyse(c, 1536, 2048); runs.push({ faces: r.faces.length, mask: !!r.mask, ...r.ms }); }
  return { load_ms: Math.round(load), runs };
}"""


def main():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(APP)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": 390, "height": 844})
        page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
        page.on("console", lambda m: problems.append(f"console: {m.text}") if "Content Security Policy" in m.text else None)
        page.goto(url)
        try:
            out = page.evaluate(JS)
        except Exception as e:  # noqa: BLE001 - report any failure as a failed check
            problems.append(f"finder did not start: {str(e)[:300]}")
            out = None
        b.close()
    srv.shutdown()
    line = json.dumps({"finder": out, "problems": problems})
    print(line)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(f"### Photo Studio face finder (CI Chromium, software WebGL)\n\n```\n{line}\n```\n")
    ok = out and not problems and all(r["mask"] for r in out["runs"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
