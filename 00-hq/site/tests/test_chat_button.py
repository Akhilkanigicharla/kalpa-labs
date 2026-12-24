"""Phone check (bug 7 Nov 2026): tapping "Chat with our AI" must show the typing box above the
bottom bar and focus it. Run: python3 00-hq/site/tests/test_chat_button.py [url]"""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright

if len(sys.argv) > 1:
    url = sys.argv[1]
else:  # 22 Dec 2026: the chat moved to /botbhai/, whose assets use root paths, so serve the site over http (file:// can't)
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}),
                          directory=str(pathlib.Path(__file__).resolve().parents[1]))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/botbhai/"
fails = []
with sync_playwright() as p:
    b = p.chromium.launch()
    for scheme in ("light", "dark"):
        pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
        pg.goto(url, wait_until="load")
        # 17 Dec 2026: the bar waits while the hero's own buttons are on screen, so it is tapped one screen down
        # 24 Dec 2026: the bar also waits while the chat itself is on screen, so it is tapped just past the chat
        past = "Math.ceil(document.getElementById('demo').getBoundingClientRect().bottom + scrollY + 200)"
        for sel, y in ((".mbar a[href='#demo']", past), (".ctas a[href='#demo']", "0")):
            pg.evaluate(f"window.scrollTo(0,{y})"); pg.wait_for_timeout(400)
            pg.locator(sel).first.tap(); pg.wait_for_timeout(1200)
            box = pg.locator("#askin").bounding_box()
            bar = pg.locator(".mbar").bounding_box()
            # 24 Dec 2026: the bar hides while the chat is on screen (it covered the suggestion buttons), so a hidden bar
            # covers nothing; a shown bar must sit below the typing box and the suggestion buttons
            off = pg.evaluate("document.querySelector('.mbar').classList.contains('mbar-off')")
            top = 844 if off or not bar else bar["y"]
            focused = pg.evaluate("document.activeElement && document.activeElement.id")
            if not box or box["y"] < 0 or box["y"] + box["height"] > top:
                fails.append(f"{scheme} {sel}: typing box not visible above the bar ({box}, bar y={top})")
            chips = pg.locator(".chips").bounding_box()
            if chips and chips["y"] + chips["height"] > top and chips["y"] < 844:
                fails.append(f"{scheme} {sel}: the bottom bar covers the chat's suggestion buttons ({chips}, bar y={top})")
            if focused != "askin":
                fails.append(f"{scheme} {sel}: typing box not focused ({focused})")
        pg.close()
    b.close()
print("FAIL\n" + "\n".join(fails) if fails else "PASS: chat buttons open the typing box (390 px, light + dark)")
sys.exit(1 if fails else 0)
