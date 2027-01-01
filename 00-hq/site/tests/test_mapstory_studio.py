"""Map Story Studio in Chromium at 390 px, light and dark (b8 rebuild, 24 Dec 2026).

What a buyer on a phone does: the studio opens with a live sample (no pop-up in the way), the preview draws, typing a
subtitle changes the picture, scenes are added and undone, a typo gets "Did you mean", a live figure arrives, the
export makes a real video file in this browser (MP4 through WebCodecs, or WebM where the recorder is the only way),
and every control passes the tap sweep (44 px, nothing covered, no field off-screen). No CSP violations, no JS errors.

Run:  python3 00-hq/site/tests/test_mapstory_studio.py [--shots DIR]
Serves 00-hq/site locally; /map-story/api/data and /apps/api/unlock answer with fixed fakes (no network).
"""
import functools, hashlib, http.server, json, os, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

SITE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_tap_sweep import sweep  # noqa: E402

LIVE = {"SP.POP.TOTL|IND": {"ind": "SP.POP.TOTL", "label": "Population", "unit": "", "iso": "IND", "v": 1450935791, "y": "2024",
                            "source": "World Bank, World Development Indicators (CC BY 4.0)"}}
CSP = None
# Init scripts run before the parser makes <html>, so document.documentElement is still null there: wait for it.
DARK = """(()=>{const set=()=>{const d=document.documentElement;if(d){d.dataset.theme='dark';return true}return false};
if(!set())new MutationObserver((_,o)=>{if(set())o.disconnect()}).observe(document,{childList:true})})()"""
# Record Blob sizes as download links are created so the test does not fetch(blob:...), which connect-src 'self' blocks.
BLOB_SIZES = """(()=>{const m=new Map();window.__blobSizes=m;const mk=URL.createObjectURL.bind(URL),rm=URL.revokeObjectURL.bind(URL);
URL.createObjectURL=o=>{const u=mk(o);if(o&&typeof o.size==='number')m.set(u,o.size);return u};
URL.revokeObjectURL=u=>{m.delete(u);return rm(u)}})()"""


def csp_from_toml():
    import tomllib
    cfg = tomllib.loads((SITE / "netlify.toml").read_text(encoding="utf-8"))
    for h in cfg.get("headers", []):
        if h.get("for") == "/map-story/*":
            return h["values"]["Content-Security-Policy"]
    raise SystemExit("FAIL no CSP for /map-story/* in netlify.toml")


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def end_headers(self):
            if self.path.startswith("/map-story/"):
                self.send_header("Content-Security-Policy", CSP)
            super().end_headers()

        def _json(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("content-type", "application/json")
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == "/api/region":
                return self._json(200, {"country": "IN", "region": "in", "hold": False})
            if self.path.startswith("/map-story/api/data"):
                from urllib.parse import urlparse, parse_qs
                q = parse_qs(urlparse(self.path).query)
                key = f"{q.get('ind', [''])[0]}|{q.get('iso', [''])[0].upper()}"
                return self._json(200, LIVE[key]) if key in LIVE else self._json(404, {"error": "The World Bank has no recent figure for that country."})
            return super().do_GET()

        def do_POST(self):
            if self.path == "/apps/api/unlock":
                return self._json(200, {"ok": False})
            return self._json(404, {"error": "not here"})

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def canvas_hash(pg):
    return hashlib.sha1(pg.evaluate("document.getElementById('ms-canvas').toDataURL()").encode()).hexdigest()


def run(pg, base, scheme, shots):
    bad = []
    pg.goto(base + "/map-story/", wait_until="load", timeout=60000)
    pg.wait_for_selector("#ms-stage[aria-busy=false]", timeout=30000)
    pg.wait_for_timeout(400)
    ok = lambda cond, msg: cond or bad.append(msg)
    ok(not pg.is_visible("#d-start"), "a pop-up covers the studio on arrival")
    ok(pg.is_visible("#ms-first"), "first-visit note missing")
    ok(pg.evaluate("document.scrollingElement.scrollWidth") <= 391, "page scrolls sideways at 390 px")
    colours = pg.evaluate("""(()=>{const c=document.getElementById('ms-canvas'),g=c.getContext('2d');
      const d=g.getImageData(0,0,c.width,c.height).data,s=new Set();for(let i=0;i<d.length;i+=4*97)s.add(d[i]>>4<<8|d[i+1]>>4<<4|d[i+2]>>4);return s.size})()""")
    ok(colours > 12, f"preview looks blank ({colours} colours)")
    if shots:
        pg.screenshot(path=f"{shots}/mapstory-{scheme}-open.png")
    problems = sweep(pg)
    bad += [f"tap sweep: {x}" for x in problems]

    before = canvas_hash(pg)
    pg.fill("#f-sub", "Live preview test")
    pg.wait_for_timeout(150)
    ok(canvas_hash(pg) != before, "typing a subtitle did not change the preview")
    ok(pg.is_hidden("#ms-first"), "first-visit note should go after the first edit")
    n = pg.locator("#ms-timeline > li").count()
    pg.click("#ms-add-scene")
    ok(pg.locator("#ms-timeline > li").count() == n + 1, "Add scene did not add a scene")
    pg.click("#ms-undo")
    ok(pg.locator("#ms-timeline > li").count() == n, "Undo did not remove the added scene")
    # The chip is hidden below 720 px by design (it shows on phones only when a save fails), so wait for its state, not its box.
    pg.wait_for_selector("#ms-save[data-state=saved]", state="attached", timeout=5000)

    pg.fill("#f-hl-new", "Telangna")
    pg.click("#f-hl-add")
    ok("Telangana" in pg.text_content("#f-hl-err"), "no 'Did you mean Telangana'")

    pg.click("#s-num > summary")
    pg.select_option("#f-live-ind", "SP.POP.TOTL")
    pg.fill("#f-live-iso", "India")
    pg.click("#f-live-get")
    pg.wait_for_selector("#f-live-status[data-state=ok]", timeout=8000)
    ok(pg.input_value("#f-num") == "1.45 billion", "live figure did not fill the number")

    pg.keyboard.press("Escape")
    pg.click("#ms-h1")
    pg.keyboard.press("Space")
    ok(pg.get_attribute("#ms-play", "aria-pressed") == "true", "Space did not start playback")
    pg.keyboard.press("Space")

    # A short story so the export is quick on either path.
    pg.click("#ms-list-open")
    pg.click("#d-list-new")
    pg.fill("#d-type", "India: One.\nTelangana (2014): Two.")
    pg.click("#d-type-go")
    pg.click("#ms-export-open")
    pg.wait_for_selector("#x-go:not([disabled])", timeout=10000)
    plan = pg.text_content("#x-plan")
    ok(("MP4" in plan) or ("WebM" in plan), f"export plan: {plan}")
    ok(pg.is_disabled("#x-q input[value='1080p']"), "1080p must be locked on the free plan")
    pg.click("#x-go")
    pg.wait_for_selector("#x-done:not([hidden])", timeout=90000)
    href = pg.get_attribute("#x-dl", "href") or ""
    ok(href.startswith("blob:"), "no download link after export")
    size = pg.evaluate("window.__blobSizes.get(document.getElementById('x-dl').href) || 0")
    ok(size > 20000, f"video file is only {size} bytes")
    if shots:
        pg.screenshot(path=f"{shots}/mapstory-{scheme}-exported.png")
    return bad


def main():
    global CSP
    CSP = csp_from_toml()
    shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
    if shots:
        os.makedirs(shots, exist_ok=True)
    srv, base = serve()
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
            ctx.add_init_script(BLOB_SIZES)
            if scheme == "dark":
                ctx.add_init_script(DARK)
            pg = ctx.new_page()
            errs = []
            pg.on("pageerror", lambda ex: errs.append(str(ex)[:160]))
            pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
            try:
                problems += [f"[{scheme}] {x}" for x in run(pg, base, scheme, shots)]
            except Exception as ex:  # a timeout is a failure with its own message
                problems.append(f"[{scheme}] {type(ex).__name__}: {str(ex)[:200]}")
            problems += [f"[{scheme}] console/js error: {x}" for x in errs if "favicon" not in x]
            ctx.close()
        b.close()
    srv.shutdown()
    for x in problems:
        print("FAIL", x)
    print("PASS map story studio (390 px, light + dark)" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
