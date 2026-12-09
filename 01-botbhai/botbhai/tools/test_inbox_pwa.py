#!/usr/bin/env python3
"""A286 check: inbox phone app (manifest, icons, service worker, offline open), unread badge, counter QR poster (A4 PDF).
Serves web/dist on localhost (service workers need http, not file://). Run after build.py; needs Playwright, Pillow, pypdf, OpenCV.
  python3 tools/test_inbox_pwa.py [--shots]   (--shots writes 390 px screenshots to 01-botbhai/design/)"""
import functools, http.server, io, json, pathlib, subprocess, sys, tempfile, threading
import cv2, numpy as np
from PIL import Image
from pypdf import PdfReader
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST, DESIGN = ROOT / "web" / "dist", ROOT.parent / "design"
SHOTS = "--shots" in sys.argv
fails = []
def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok: fails.append(msg)

# 1. manifest + icons (files on disk)
m = json.loads((DIST / "owner.webmanifest").read_text())
for k in ("name", "short_name", "start_url", "scope", "display", "icons", "theme_color", "background_color", "id"):
    check(bool(m.get(k)), f"manifest has {k}")
check(m["display"] == "standalone" and m["start_url"].startswith(m["scope"]), "standalone, start_url inside scope")
sizes = {}
for ic in m["icons"]:
    w, h = Image.open(DIST / ic["src"]).size
    check(ic["sizes"] == f"{w}x{h}" and ic["type"] == "image/png", f"icon {ic['src']} is {w}x{h} png")
    sizes.setdefault(ic.get("purpose", "any"), []).append(w)
check(192 in sizes.get("any", []) and 512 in sizes.get("any", []) and 512 in sizes.get("maskable", []), "192 + 512 + maskable 512 icons")

class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json", ".js": "text/javascript"}
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://localhost:{srv.server_address[1]}"

def decode_qr(png_bytes):
    img = cv2.imdecode(np.frombuffer(png_bytes, np.uint8), cv2.IMREAD_COLOR)
    return cv2.QRCodeDetector().detectAndDecode(img)[0]

with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ("light", "dark"):
        ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, is_mobile=True)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE + "/inbox.html?demo=1"); pg.wait_for_selector(".convo")
        check(pg.evaluate("navigator.serviceWorker.ready.then(r => !!r.active)"), f"{scheme}: service worker active")
        check(pg.evaluate("document.querySelector('link[rel=manifest]').href.endsWith('/owner.webmanifest')"), f"{scheme}: manifest linked")
        dots = pg.locator(".convo.unread .dot").count()
        check(dots >= 1 and pg.title().startswith(f"({dots}) "), f"{scheme}: {dots} unread dots, title shows ({dots})")
        check(pg.is_visible(".count.new") and pg.inner_text(".count.new b") == str(dots), f"{scheme}: 'new' count in header")
        box = pg.locator(".convo.unread .dot").first.bounding_box()
        check(box and box["width"] >= 8 and box["x"] + box["width"] <= 390, f"{scheme}: dot on screen")
        check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{scheme}: no sideways scroll at 390 px")
        if SHOTS: pg.screenshot(path=str(DESIGN / f"inbox-unread-390-{scheme}.png"))
        pg.click(".convo.unread:has-text('Ravi')"); pg.wait_for_selector(".thead")
        pg.click(".back"); pg.wait_for_selector("#convos .convo")
        check(pg.locator(".convo.unread:has-text('Ravi')").count() == 0, f"{scheme}: opening Ravi's chat clears his dot")
        check(pg.locator(".convo.unread .dot").count() == dots - 1, f"{scheme}: unread count drops by one")
        # offline: the home-screen app still opens from the cached shell
        pg.wait_for_timeout(300); ctx.set_offline(True); pg.reload(); pg.wait_for_selector(".convo", timeout=8000)
        check(pg.is_visible("#convos"), f"{scheme}: opens offline from the service worker cache")
        ctx.set_offline(False)
        check(not errs, f"{scheme}: no page errors {errs[:1]}")
        ctx.close()

    # poster: one A4 page, QR decodes to the chat link, 5 languages, worst-case name still one page
    want = "https://wa.me/919000000002?text=Hi"
    for label, html in (("sample", (DIST / "poster-sample.html").read_text()),
                        ("worst case", subprocess.check_output(["node", "-e", "process.stdout.write(require('./core/poster').posterHTML({business: process.argv[1], phone: '9812345678'}))",
                         "💇‍♀️ Sri Venkateswara Ladies Beauty Parlour & Bridal Makeup Studio, Kukatpally <b>Branch</b>"], cwd=ROOT, text=True))):
        pg = b.new_page(viewport={"width": 794, "height": 1123}); pg.set_content(html); pg.wait_for_timeout(200)
        pdf = pg.pdf(format="A4", print_background=True, prefer_css_page_size=True)
        r = PdfReader(io.BytesIO(pdf)); mb = r.pages[0].mediabox
        check(len(r.pages) == 1 and abs(float(mb.width) - 595.3) < 2 and abs(float(mb.height) - 841.9) < 2, f"poster {label}: one A4 page")
        check(pg.evaluate("[...document.querySelectorAll('.lines li')].every(li => li.scrollWidth <= li.clientWidth + 1) && document.querySelectorAll('.lines li').length === 5"), f"poster {label}: 5 language lines fit")
        check(pg.evaluate("document.fonts.check('700 24px \"Anek Telugu\"', 'తె') && document.fonts.check('700 24px \"Anek Devanagari\"', 'हि')"), f"poster {label}: Telugu + Hindi fonts loaded")
        shot = pg.screenshot(full_page=True)
        got = decode_qr(shot)
        check(got == (want if label == "sample" else "https://wa.me/919812345678?text=Hi"), f"poster {label}: QR reads {got!r}")
        if SHOTS and label == "sample":
            (DESIGN / "poster-sample.pdf").write_bytes(pdf); Image.open(io.BytesIO(shot)).convert("RGB").save(DESIGN / "poster-sample.jpg", quality=80)
        pg.close()
    b.close()
srv.shutdown()
print(("FAIL: %d" % len(fails)) if fails else "inbox PWA + unread + poster: ALL PASS")
sys.exit(1 if fails else 0)
