"""Agent Team Template product page: the live dashboard demo, played like a buyer on a phone (24 Dec 2026).

At 390 px in light and dark: the demo renders; Approve shows a 5-second Undo and Undo keeps the draft waiting; Approve
then moves the draft to Approved; Send back refuses an empty note and accepts a real one; Read opens the draft; "Run the
team now" ends with a new draft waiting and a Telegram notice; hostile text never becomes markup; no console errors; and
with a paid unlock saved in the browser the download page asks /agent-team/api/link (faked here) and shows the link.
Needs Playwright Chromium (CI installs it).  Run: python3 00-hq/site/tests/test_agentteam_demo.py
"""
import json, sys
from playwright.sync_api import sync_playwright

sys.path.insert(0, __import__("os").path.dirname(__file__))
from test_tap_sweep import serve  # noqa: E402


# /api/region is a Netlify function (netlify/functions/region.mjs), which the local static server cannot run:
# answer the way it does on the live site, once from India and once from abroad.
REGIONS = {"light": {"country": "IN", "region": "in", "hold": False}, "dark": {"country": "US", "region": "intl", "hold": False}}


def play(page, base, scheme):
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    where = REGIONS[scheme]
    page.route("**/api/region", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(where),
               headers={"cache-control": "private, no-store"}))
    page.goto(base + "agent-team/", wait_until="networkidle")
    # buying is closed until a test order works (Akhil, 31 Dec 2026): the price stays, no link reaches a checkout
    page.wait_for_function("document.documentElement.getAttribute('data-region') === '%s'" % where["region"], timeout=5000)
    assert page.locator('a[href*="/apps/pay/"]').count() == 0, f"{scheme}: a link still opens the checkout"
    assert page.get_by_text("Buying opens soon", exact=True).count() == 2
    assert ("₹299" if where["region"] == "in" else "$9") in page.locator("#buy").inner_text(), f"{scheme}: price for {where['country']} is gone"
    demo = page.locator("#at-demo")
    demo.scroll_into_view_if_needed()
    assert demo.locator(".task").count() >= 5, "demo board did not render"
    assert "$0.00" in demo.inner_text()
    width = page.evaluate("document.documentElement.scrollWidth")
    assert width <= 391, f"{scheme}: page is {width}px wide at 390px (sideways scroll)"

    demo.get_by_role("button", name="Approve T0014").click()
    page.get_by_role("button", name="Undo").click()
    assert demo.get_by_role("button", name="Approve T0014").is_enabled(), "Undo did not keep T0014 waiting"
    demo.get_by_role("button", name="Approve T0014").click()
    page.wait_for_timeout(5600)
    assert "Approved (2)" in demo.inner_text(), "approve did not move the draft"

    demo.get_by_role("button", name="Send T0013 back").click()
    page.get_by_role("button", name="Send back", exact=True).click()
    assert "Say what to change" in page.locator(".at-dialog").inner_text(), "empty note was accepted"
    page.locator("#at-note").fill("Shorter, and name the supplier")
    page.get_by_role("button", name="Send back", exact=True).click()
    assert "Your note: Shorter" in demo.inner_text()

    demo.get_by_role("button", name="Read T0011").click()
    assert "3 to 5 working days" in page.locator(".at-dialog").inner_text()
    page.get_by_role("button", name="Close", exact=True).click()

    demo.get_by_role("button", name="Run the team now").click()
    page.wait_for_function("document.querySelector('#at-demo .notice').textContent.includes('T0015')", timeout=15000)
    assert demo.get_by_role("button", name="Approve T0015").count() == 1, "the run did not leave a draft waiting"
    assert not page.locator("#at-demo img, #at-demo script").count()
    assert not errors, f"{scheme}: console errors {errors}"


def download(page, base):
    page.goto(base + "agent-team/download/")
    assert page.locator("#none").is_visible(), "without a purchase the page must offer Restore"
    unlock = {"item": "agentteam-setup", "pid": "pay_TEST12345", "exp": 0, "sig": "a" * 64}
    page.evaluate("u => localStorage.setItem('kalpa-unlock:' + u.item, JSON.stringify(u))", unlock)
    page.route("**/agent-team/api/link", lambda r: r.fulfill(status=200, content_type="application/json",
               body=json.dumps({"url": "/agent-team/api/file?t=1767000000000." + "b" * 32 + "." + "c" * 64, "expires": "2099-01-01T00:00:00Z", "setup_call": True})))
    page.route("**/agent-team/api/file*", lambda r: r.fulfill(status=200, content_type="application/zip", body=b"PK\x03\x04",
               headers={"content-disposition": 'attachment; filename="agent-team-template-v1.0.0.zip"'}))
    page.reload()
    assert page.locator("#call").is_visible(), "setup-call buyers must see how to book the call"
    assert "pay_TEST12345" in page.locator("#call-mail").get_attribute("href")
    with page.expect_download() as dl:
        page.get_by_role("button", name="Download the template (zip)").click()
    assert dl.value.suggested_filename == "agent-team-template-v1.0.0.zip"
    assert page.locator("#link").input_value().endswith("c" * 64)


def main():
    srv, base = serve()
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, accept_downloads=True)
                play(ctx.new_page(), base, scheme)
                ctx.close()
            ctx = b.new_context(viewport={"width": 390, "height": 844}, accept_downloads=True)
            download(ctx.new_page(), base)
            ctx.close()
            reduced = b.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            pg = reduced.new_page()
            pg.goto(base + "agent-team/")
            assert pg.evaluate("getComputedStyle(document.querySelector('.sway')).animationName") == "none"
            b.close()
    finally:
        srv.shutdown()
    print("PASS agent-team demo + download page")


if __name__ == "__main__":
    main()
