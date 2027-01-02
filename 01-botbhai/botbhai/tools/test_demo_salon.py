#!/usr/bin/env python3
"""BotBhai sample salon in a real browser at phone width (390 px): a visitor books in Tenglish, sees the owner's side,
gets a reminder, cancels, reloads and starts again. Also checks tap sizes, sideways scroll, the keyboard and that typed
code stays text. Run after tools/build_demo_salon.py; needs Playwright. Pictures go to $SHOTS (default dist/screens)."""
import base64, datetime, http.server, os, pathlib, threading
from playwright.sync_api import sync_playwright
dist = pathlib.Path(__file__).resolve().parent.parent / "web" / "dist" / "demo-salon"
shots = pathlib.Path(os.environ.get("SHOTS", dist / "screens")); shots.mkdir(parents=True, exist_ok=True)
fonts = pathlib.Path(__file__).resolve().parent.parent / "web" / "fonts"  # Kalpa's own fonts, so the pictures look as the page will
class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(dist), **k)
    def translate_path(self, path):
        name = path.split("?")[0]
        return str(fonts / pathlib.PurePosixPath(name).name) if name.startswith("/fonts/") else super().translate_path(path)
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
url = f"http://127.0.0.1:{srv.server_port}/index.html"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
def shot(pg, name, full_page=False):
    """Saves the picture; with PICTURES_IN_LOG=1 also prints a small JPEG copy into the log, in base64 lines of 3,000
    characters, so a session that cannot download the run's files can still look at the page (Akhil: show what was built)."""
    pg.wait_for_timeout(700)  # let the tap ripple of the last tap fade, so it is not caught half-way in the picture
    pg.screenshot(path=str(shots / f"{name}.png"), full_page=full_page)
    if os.environ.get("PICTURES_IN_LOG") != "1": return
    data = base64.b64encode(pg.screenshot(type="jpeg", quality=55, full_page=full_page)).decode()
    for i in range(0, len(data), 3000): print(f"PICTURE {name} {i // 3000:04d} {data[i:i + 3000]}")
    print(f"PICTURE-END {name} {len(data)}", flush=True)
def say(pg, text):
    pg.fill("#text", text); pg.press("#text", "Enter"); pg.wait_for_selector("#typing", state="detached", timeout=8000)
def tap(pg, label):
    pg.locator("#quick button", has_text=label).first.click(); pg.wait_for_selector("#typing", state="detached", timeout=8000)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, timezone_id="Asia/Kolkata")
    pg = ctx.new_page(); errs = []; refused = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" and "fonts" not in m.text and "404" not in m.text else None)
    pg.on("request", lambda r: refused.append(r.url) if not r.url.startswith(f"http://127.0.0.1:{srv.server_port}/") else None)
    pg.clock.install(time=datetime.datetime(2027, 1, 5, 11, 0, tzinfo=IST))  # Tue 5 Jan 2027, 11:00 AM in the salon
    pg.goto(url); pg.wait_for_selector("#quick button")
    assert "Sample salon" in pg.inner_text(".tag") and pg.locator("h1").count() == 1
    assert pg.locator("#quick button").count() == 5 and pg.is_hidden("#pane-owner") and pg.is_visible("#pane-chat")
    assert pg.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(250, 250, 248)", "white page"
    IN_VIEW = "(() => { const r = document.getElementById('text').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight; })()"
    pg.wait_for_function("document.fonts.status === 'loaded'")
    assert pg.evaluate(IN_VIEW), "on first open the message box is on the first screen, with the starter lines above it"
    shot(pg, "1-first-open")
    # a Tenglish booking, the asked hour is full
    tap(pg, "repu 5 ki haircut kavali")
    assert "5 PM already book ayyindi" in pg.inner_text("#msgs")
    tap(pg, "Haircut (men)")
    shot(pg, "2-pick-a-time", full_page=True)
    labels = pg.locator("#quick button").all_inner_texts()
    assert "5:00 PM" not in labels and "6:00 PM" in labels, labels
    assert pg.evaluate(IN_VIEW), "after a reply with ten time buttons the message box is still on screen"
    tap(pg, "6:00 PM"); say(pg, "Suresh")
    assert "Booking confirm aipoyindi" in pg.inner_text("#msgs") and "maps.google" not in pg.inner_text("#msgs")
    assert pg.inner_text("#badge") == "1" and pg.is_visible("#badge")
    shot(pg, "3-booked", full_page=True)
    # every tap target is at least 44 px tall, nothing scrolls sideways
    small = pg.evaluate("[...document.querySelectorAll('button, input, .foot a')].filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.id || e.textContent)")
    assert not small, f"tap targets under 44 px: {small}"
    assert pg.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "the page scrolls sideways at 390 px"
    # the owner's side of that booking
    pg.click("#tab-owner"); pg.wait_for_selector("#pane-owner", state="visible")
    own = pg.inner_text("#pane-owner")
    assert "Suresh · Haircut (men)" in own and "Wed, 6 Jan at 6:00 PM" in own and "Booked" in own and "Sample customer A" in own, own
    assert pg.is_hidden("#badge") and pg.get_attribute("#tab-owner", "aria-selected") == "true"
    shot(pg, "4-owner-side", full_page=True)
    # the reminder, then cancel with a yes first
    pg.click("#rem-day"); pg.wait_for_selector("#pane-chat", state="visible")
    assert "Hi Suresh, we're holding your Haircut (men) slot at Sample Salon" in pg.inner_text("#msgs")
    shot(pg, "5-reminder", full_page=True)
    tap(pg, "Cancel"); tap(pg, "Yes, cancel")
    pg.click("#tab-owner"); assert "Cancelled" in pg.inner_text("#bookings") and pg.is_hidden("#rem-btns")
    # kept on reload
    pg.reload(); pg.wait_for_selector("#msgs .m.me")
    assert "Booking confirm aipoyindi" in pg.inner_text("#msgs")
    # typed code stays text; an upset line reaches a person
    say(pg, "<img src=x onerror=alert(1)> worst service, cheated me")
    assert pg.locator("#msgs img").count() == 0 and "nijanga sorry" in pg.inner_text("#msgs")  # the chat is in Tenglish by now, so is the apology
    pg.click("#tab-owner"); assert "Handed to a person" in pg.inner_text("#needs") and "sounds upset" in pg.inner_text("#alerts")
    shot(pg, "6-needs-a-person", full_page=True)
    # keyboard only: the skip link, the box, Enter sends
    pg.click("#tab-chat"); pg.keyboard.press("Tab"); pg.focus("#text"); pg.keyboard.type("menu"); pg.keyboard.press("Enter")
    pg.wait_for_selector("#typing", state="detached"); assert pg.locator("#quick button").count() >= 3
    # Start again asks first
    pg.click("#reset"); assert pg.is_visible("#reset-ask"); shot(pg, "7-start-again", full_page=True)
    pg.keyboard.press("Escape"); assert pg.is_hidden("#reset-ask")
    pg.click("#reset"); pg.click("#reset-yes"); assert "Say hello as a customer would" in pg.inner_text("#msgs")
    assert pg.evaluate("JSON.parse(localStorage.bb_sample_salon_v1).bookings.filter(b => b.mine).length") == 0
    # wide screen: both sides at once, no tabs
    wide = b.new_page(viewport={"width": 1280, "height": 800}); wide.goto(url); wide.wait_for_selector("#quick button")
    assert wide.is_visible("#pane-owner") and wide.is_visible("#pane-chat") and wide.is_hidden("#tab-chat")
    wide.click("text=Book a facial tomorrow 4pm"); wide.wait_for_selector("#typing", state="detached", timeout=8000)
    shot(wide, "8-wide")
    assert not errs, errs
    assert not refused, f"the page asked for something outside itself: {refused}"
    b.close()
print("sample salon in a browser: phone booking, owner's side, reminder, cancel, reload, keyboard, start again, wide screen passed")
