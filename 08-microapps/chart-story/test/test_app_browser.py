"""Chart Story in real Chromium (Playwright 1.56), at 390 px, light page and dark page.

Serves 00-hq/site locally (the synced copy at /chart-story/) and fakes the three server answers with page.route:
/chart-story/api/data (live data), /apps/api/unlock and /apps/api/restore (Pro). Flows: first visit draws the example;
paste is read as typed; a one-tap fix and Ctrl+Z; a bad cell is flagged; design and scenes edits with undo; live data
credits the source; a free 720p export downloads a real video file; Pro unlocks 1080p/4K after the server says yes;
the project survives a reload (IndexedDB); no sideways scroll; every visible control is at least 44 px; no page errors.

Run:  python3 08-microapps/chart-story/test/test_app_browser.py   (CI: quality.yml, job "chart-story")
"""
import functools, http.server, json, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

SITE = Path(__file__).resolve().parents[3] / "00-hq" / "site"
LIVE = {"csv": "Country Name,Year,Value\nIndia,2000,1059633675\nIndia,2010,1240613620\nIndia,2020,1396387127\n"
               "China,2000,1262645000\nChina,2010,1337705000\nChina,2020,1411100000\nUSA,2000,282162411\nUSA,2010,309327143\nUSA,2020,331501080",
        "source": "World Bank, SP.POP.TOTL, CC BY 4.0", "fetched": "2026-12-24T06:00:00Z"}
UNLOCK = {"item": "chartstory-pro", "pid": "pay_TEST123456", "exp": 0, "sig": "a" * 64}
FAILS = []


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript"}

        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(SITE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def routes(page, pro=False):
    page.route("**/chart-story/api/data**", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(LIVE)))
    body = {"ok": True, "item": "chartstory-pro", "exp": 0} if pro else {"ok": False}
    page.route("**/apps/api/unlock", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(body)))
    page.route("**/api/region", lambda r: r.fulfill(status=200, content_type="application/json", body='{"country":"IN","region":"in","hold":false}'))


def run(browser, base, scheme):
    tag = f"[{scheme}]"
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, device_scale_factor=2, has_touch=True, accept_downloads=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    routes(page)
    page.goto(base + "/chart-story/")
    page.wait_for_function("document.documentElement.classList.contains('ready')", timeout=15000)
    if scheme == "dark":
        page.click("#theme")
        check(f"{tag} page switches to dark on request", page.evaluate("document.documentElement.dataset.theme") == "dark")

    # first visit: example drawn on the canvas (pixels vary, so it is not blank)
    page.wait_for_timeout(400)
    spread = page.evaluate("""() => { const c = document.getElementById('preview'), x = c.getContext('2d');
        const d = x.getImageData(0, 0, c.width, c.height).data; const s = new Set();
        for (let i = 0; i < d.length; i += 4 * 97) s.add(d[i] + ',' + d[i + 1] + ',' + d[i + 2]); return s.size; }""")
    check(f"{tag} preview canvas draws the example", spread > 8, f"{spread} colours")
    check(f"{tag} example table loaded", "names ×" in page.inner_text("#grid-count"))
    sideways = page.evaluate("document.scrollingElement.scrollWidth - innerWidth")
    check(f"{tag} nothing scrolls sideways at 390 px", sideways <= 1, f"{sideways}px")

    # paste, read as typed
    page.fill("#paste", "Team,2021,2022,2023\nAsha,120,180,260\nRavi,200,,230\nMeera,90,160,250")
    expect(page.locator("#grid-count")).to_have_text("3 names × 3 periods", timeout=4000)
    check(f"{tag} paste is read as typed", True)
    page.get_by_role("button", name="Fill between numbers").click()
    expect(page.locator("#issues")).to_contain_text("looks good")
    expect(page.locator('#grid [data-r="1"][data-c="1"]')).to_have_value("215")
    page.locator("h1").click()
    page.keyboard.press("Control+z")
    expect(page.locator('#grid [data-r="1"][data-c="1"]')).to_have_value("")
    check(f"{tag} one-tap fix and Ctrl+Z undo", True)

    cell = page.locator('#grid [data-r="0"][data-c="0"]')
    cell.fill("abc")
    expect(cell).to_have_attribute("aria-invalid", "true")
    expect(page.locator("#grid-err")).to_contain_text("is not a number")
    cell.fill("1.5 lakh"); cell.press("Tab")
    check(f"{tag} bad cell flagged in words, then accepted", page.locator("#grid-err").inner_text() == "")

    # design
    page.click("#t-design")
    page.locator("label.type", has_text="Line chart").click()
    page.fill("#title", "Team points")
    expect(page.locator("#title-count")).to_have_text("11/120")
    page.locator("label.pill", has_text="16:9 YouTube").click()
    expect(page.locator(".canvas-box")).to_have_attribute("data-aspect", "16:9")
    check(f"{tag} design edits reach the preview", True)

    # scenes
    page.click("#t-scenes")
    n = page.locator("#scenes > li").count()
    page.click("#add-card")
    expect(page.locator("#scenes > li")).to_have_count(n + 1)
    page.locator('[aria-label="Delete scene 1"]').click()
    expect(page.locator("#scenes > li")).to_have_count(n)
    page.locator("#toasts").get_by_role("button", name="Undo").first.click()
    expect(page.locator("#scenes > li")).to_have_count(n + 1)
    check(f"{tag} scenes add, delete and undo", True)

    # live data
    page.click("#t-data")
    page.click("[data-src=live]")
    page.locator("[data-preset=wb-pop]").click()
    expect(page.locator("#live-stamp")).to_contain_text("World Bank", timeout=5000)
    check(f"{tag} live data credits the source", page.input_value("#source") == LIVE["source"])

    # free export: 720p, watermark, first 10 s, real file
    page.click("#t-export")
    check(f"{tag} Pro sizes locked on the free version", page.locator('input[name=size][value="1080"]').is_disabled())
    page.click("#make")
    expect(page.locator("#result")).to_be_visible(timeout=120000)
    with page.expect_download() as dl:
        page.click("#export-dl")
    name = dl.value.suggested_filename
    size = Path(dl.value.path()).stat().st_size
    check(f"{tag} free export downloads a video", name.endswith((".mp4", ".webm")) and size > 20000, f"{name} {size} B")

    # survives a reload (IndexedDB)
    expect(page.locator("#save-state")).to_have_text("Saved on this device", timeout=5000)
    page.reload()
    page.wait_for_function("document.documentElement.classList.contains('ready')", timeout=15000)
    check(f"{tag} project restored after reload", page.input_value("#title") == "Team points")

    # 44 px tap targets on every visible control of every step
    small = []
    for tab in ("#t-data", "#t-design", "#t-scenes", "#t-export"):
        page.click(tab)
        small += page.evaluate("""() => [...document.querySelectorAll('button, a.btn, select, input:not([type=radio]):not([type=checkbox]):not([type=file]):not([type=color]), label.pill, label.type, summary')]
            .filter(e => e.offsetParent && !e.closest('p, li') ).map(e => [e.id || e.textContent.trim().slice(0, 30), Math.round(e.getBoundingClientRect().height)])
            .filter(([, h]) => h < 44)""")
    check(f"{tag} every control is at least 44 px tall", not small, str(small[:6]))
    check(f"{tag} no page errors", not errors, "; ".join(errors[:3]))
    ctx.close()


def run_titles(browser, base):
    """The title that the years make for a customer who typed none: it follows their numbers, and never touches a typed one."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True)
    page = ctx.new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    routes(page)
    page.goto(base + "/chart-story/")
    page.wait_for_function("document.documentElement.classList.contains('ready')", timeout=15000)

    def paste(text, count):
        page.fill("#paste", text)
        expect(page.locator("#grid-count")).to_have_text(count, timeout=4000)
    paste("Team,2021,2022,2023\nAsha,120,180,260\nRavi,200,210,230", "2 names × 3 periods")
    check("[titles] the example's title is replaced by the years", page.input_value("#title") == "2021 - 2023", page.input_value("#title"))
    page.click("#add-period")
    check("[titles] an added year moves the title", page.input_value("#title") == "2021 - 2024", page.input_value("#title"))
    first = page.locator("#grid input.head").first
    first.fill("2019")
    first.press("Tab")
    check("[titles] a renamed year moves the title", page.input_value("#title") == "2019 - 2024", page.input_value("#title"))
    page.click("#t-design")
    page.fill("#title", "పాయింట్లు 🏏 <b>2026</b>")
    page.click("#t-data")
    paste("Shop,2010,2020\nA,1,2\nB,3,4\nC,5,6", "3 names × 2 periods")
    check("[titles] a typed title stays with new numbers", page.input_value("#title") == "పాయింట్లు 🏏 <b>2026</b>", page.input_value("#title"))
    page.click("#t-design")
    page.fill("#title", "")
    page.click("#t-data")
    paste("Shop,2015\nA,1\nB,3", "2 names × 1 periods")
    check("[titles] an emptied title is filled again, one year alone", page.input_value("#title") == "2015", page.input_value("#title"))
    check("[titles] no page errors", not errors, "; ".join(errors[:3]))
    ctx.close()


def run_pro(browser, base):
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script(f"localStorage.setItem('kalpa-unlock:chartstory-pro', {json.dumps(json.dumps(UNLOCK))})")
    page = ctx.new_page()
    routes(page, pro=True)
    page.goto(base + "/chart-story/")
    page.wait_for_function("document.documentElement.classList.contains('is-pro')", timeout=15000)
    page.click("#t-export")
    check("[pro] 1080p and 4K open after the server says yes", not page.locator('input[name=size][value="1080"]').is_disabled())
    check("[pro] Pro panel shows it is on", page.locator("#pro-on").is_visible())
    check("[pro] no watermark in the plan", "watermark" not in page.inner_text("#plan"))
    ctx.close()
    # a refunded unlock is not Pro
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    ctx.add_init_script(f"localStorage.setItem('kalpa-unlock:chartstory-pro', {json.dumps(json.dumps(UNLOCK))})")
    page = ctx.new_page()
    page.route("**/apps/api/unlock", lambda r: r.fulfill(status=200, content_type="application/json", body='{"ok":false,"refunded":true}'))
    page.goto(base + "/chart-story/")
    page.wait_for_function("document.documentElement.classList.contains('ready')", timeout=15000)
    page.wait_for_timeout(500)
    check("[pro] a refunded unlock stays on the free version", page.locator('input[name=size][value="1080"]').is_disabled())
    ctx.close()


def main():
    srv, base = serve()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for scheme in ("light", "dark"):
            run(browser, base, scheme)
        run_titles(browser, base)
        run_pro(browser, base)
        browser.close()
    srv.shutdown()
    print(f"\n{'FAIL' if FAILS else 'PASS'}: Chart Story browser flows ({len(FAILS)} failed)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
