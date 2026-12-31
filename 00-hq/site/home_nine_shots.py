import functools, http.server, os, pathlib, threading
from playwright.sync_api import sync_playwright
site = pathlib.Path(__file__).parent; out = pathlib.Path(os.environ["RUNNER_TEMP"], "out"); out.mkdir(exist_ok=True)
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 8123), functools.partial(H, directory=str(site))); threading.Thread(target=s.serve_forever, daemon=True).start()
note = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, w, h, scale, lang in (("phone", 390, 844, 2, "en-IN"), ("phone-te", 390, 844, 2, "te-IN"), ("desk", 1280, 800, 1, "en-IN")):
        c = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=scale, locale=lang, has_touch=w < 500, reduced_motion="reduce")
        g = c.new_page(); g.route("**/*", lambda r: r.continue_() if "127.0.0.1" in r.request.url else r.abort())
        g.on("pageerror", lambda e, name=name: note.append(f"{name} error {e}"))
        g.goto("http://127.0.0.1:8123/", wait_until="load"); g.wait_for_timeout(2500)
        note.append(f"{name} wider than screen: {g.evaluate('document.documentElement.scrollWidth-innerWidth')}")
        g.screenshot(path=out / f"{name}-1-top.png")
        fr = g.locator("#tree .fruit"); names = []
        for i in range(fr.count()):
            fr.nth(i).focus(); g.keyboard.press("Enter"); g.wait_for_timeout(150)
            names.append(g.locator("#tipname").inner_text() + " / " + g.locator("#tipst").inner_text() + " / " + g.locator("#tipfor").inner_text())
            if i == 5: g.locator(".treebox").screenshot(path=out / f"{name}-2-tree.png")
        note.append(f"{name} fruits: " + " ;; ".join(names))
        g.keyboard.press("Escape")
        for t in g.locator("#ptabs button").all():
            t.click(); g.wait_for_timeout(100); note.append(f"{name} tab {t.inner_text()}: " + g.locator("#pview").inner_text().replace("\n", " | "))
        g.locator("#pview").scroll_into_view_if_needed(); g.wait_for_timeout(300); g.screenshot(path=out / f"{name}-3-tabs.png")
        a = g.locator("#all-products"); a.scroll_into_view_if_needed(); g.wait_for_timeout(500)
        for im in g.locator("#all-products img").all(): im.scroll_into_view_if_needed(); g.wait_for_timeout(120)
        g.add_style_tag(content="header.top,.stickybar,.sticky,[class*=sticky]{position:static!important}"); g.wait_for_timeout(200); a.screenshot(path=out / f"{name}-4-products.png")
        note.append(f"{name} images missing: " + str(g.evaluate("[...document.querySelectorAll('#all-products img')].filter(i=>!i.naturalWidth).map(i=>i.src)")))
        c.close()
    b.close()
(out / "note.txt").write_text("\n".join(note), "utf-8"); print("\n".join(note))
