#!/usr/bin/env python3
"""Salon onboarding page (A133) in a real browser at 390 px, light + dark. Run after build.py.

Form: empty submit shows field errors in English and Telugu (same rules file as the server), hostile/long input,
add/remove services, weekly-off chips; demo submit lands on "Got it". Owner view (?demo=owner): 10 test results,
two-tap Go live. Every tap target >= 44 px, nothing off-screen, no sideways scroll, no JS errors.
"""
import pathlib, sys

DIST = pathlib.Path(__file__).resolve().parent.parent / "web" / "dist"


def taps_ok(pg):
    bad = pg.evaluate("""() => [...document.querySelectorAll('button, a, input, textarea, summary')].filter(e => e.offsetParent).map(e => {
        const r = e.getBoundingClientRect(); return { t: e.type === 'checkbox' ? 'checkbox' : (e.innerText || e.id || e.tagName).slice(0, 30), h: r.height, w: r.width, l: r.left, r: r.right };
      }).filter(b => (b.t !== 'checkbox' && b.h < 44) || (b.t !== 'checkbox' && b.w < 44) || b.l < 0 || b.r > 391)""")
    assert not bad, f"tap targets too small or off-screen: {bad}"
    # the consent tick box itself is 24 px, but its whole label row is the tap target
    h = pg.evaluate("(() => { const l = document.querySelector('label.tick'); return l && l.offsetParent ? l.getBoundingClientRect().height : 44 })()")
    assert h >= 44, f"consent row {h}px"
    assert pg.evaluate("document.documentElement.scrollWidth") <= 390, "page scrolls sideways"


def main():
    from playwright.sync_api import sync_playwright
    url = (DIST / "onboard.html").as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url)
            pg.wait_for_selector("#svcs .svc")
            assert pg.locator("#svcs .svc").count() == 3 and pg.locator("#days .chip").count() == 7
            taps_ok(pg)
            pg.click("#submit")
            assert "Write the salon's name" in pg.inner_text("#e-business")
            assert pg.get_attribute("#business", "aria-invalid") == "true" and pg.evaluate("document.activeElement.id") == "business"
            assert "privacy" in pg.inner_text("#e-consent") and "fix" in pg.inner_text("#e-form")
            pg.click("#lang")
            assert pg.inner_text("#title") == "మీ BotBhai సెటప్" and "సలూన్ పేరు" in pg.inner_text("#e-business")
            assert pg.evaluate("document.documentElement.lang") == "te"
            taps_ok(pg)
            pg.click("#lang")
            print(f"  ✓ [{scheme}] empty form: every field error shown in English and Telugu, first bad field focused")

            pg.fill("#business", "శ్రీ లక్ష్మి 💇 Beauty Parlour & Bridal Studio KPHB Colony Phase 3 Ladies")
            pg.fill("#owner_name", "<script>alert(1)</script>")
            pg.fill("#address", "Plot 4, KPHB Colony, Hyderabad 500072 " + "very long address " * 6)
            pg.fill("#owner_whatsapp", "+91 98490-12345"); pg.fill("#owner_email", "owner@example.com")
            pg.fill("#open", "09:30"); pg.fill("#close", "19:00")
            pg.locator("#days .chip").nth(2).click()
            assert pg.get_attribute("#days .chip >> nth=2", "aria-pressed") == "true"
            rows = pg.locator("#svcs .svc")
            rows.nth(0).locator("[data-k=name]").fill("Haircut (men)"); rows.nth(0).locator("[data-k=price]").fill("200"); rows.nth(0).locator("[data-k=minutes]").fill("30")
            rows.nth(1).locator("[data-k=name]").fill("Bridal makeup ✨ పెళ్లి మేకప్ full package with trial"); rows.nth(1).locator("[data-k=price]").fill("15,000"); rows.nth(1).locator("[data-k=minutes]").fill("900")
            rows.nth(2).locator(".x").click()
            assert pg.locator("#svcs .svc").count() == 2
            pg.click("#add"); assert pg.locator("#svcs .svc").count() == 3 and pg.evaluate("document.activeElement.dataset.k") == "name"
            pg.fill("#review_link", "https://g.page.evil.com/r/x")
            pg.click("label.tick [data-t=consent]")
            assert pg.is_checked("#consent"), "tapping the consent words ticks the box"
            pg.click("#submit")
            assert "Minutes must be 5 to 480" in pg.inner_text("#e-services") and "Google review link" in pg.inner_text("#e-review_link")
            assert pg.inner_text("#e-business") == "" and pg.inner_text("#e-owner_name") == ""
            taps_ok(pg)
            print(f"  ✓ [{scheme}] worst-case input (long Telugu+emoji, <script>, 900-minute service, look-alike link) caught; add/remove rows")
            # audit 17 Dec 2026 (UX pattern 6, L4): the half-filled form survives a reload; consent is never kept; 3 step labels
            pg.wait_for_timeout(500); assert "Saved on this phone" in pg.inner_text("#saved")
            pg.reload(); pg.wait_for_selector("#svcs .svc")
            assert pg.input_value("#owner_email") == "owner@example.com" and pg.input_value("#open") == "09:30"
            assert pg.input_value("#svcs .svc >> nth=0 >> [data-k=name]") == "Haircut (men)" and pg.locator("#svcs .svc").count() == 3
            assert pg.get_attribute("#days .chip >> nth=2", "aria-pressed") == "true" and not pg.is_checked("#consent")
            assert pg.locator(".step").count() == 3 and "Step 1 of 3" in pg.text_content(".step >> nth=0")  # shown in capitals by CSS
            taps_ok(pg)
            print(f"  ✓ [{scheme}] reload keeps the draft (consent not kept); Step 1/2/3 of 3 labels")
            assert not errs, errs
            pg.close()

            pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "?demo=1")
            pg.wait_for_selector("#svcs .svc")
            assert pg.input_value("#business") == "Glow Studio Unisex Salon" and pg.get_attribute("#days .chip >> nth=2", "aria-pressed") == "true"
            pg.click("label.tick [data-t=consent]"); pg.click("#submit")
            pg.wait_for_selector("#sent:not([hidden])")
            assert "stays off until you tap Go live" in pg.inner_text("#sent")
            taps_ok(pg)
            print(f"  ✓ [{scheme}] demo form submits to 'Got it' (bot stays off until Go live)")
            pg.close()

            pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "?demo=owner")
            pg.wait_for_selector("#owner:not([hidden]) .tests li")
            assert pg.locator("#tests li.pass").count() == 10 and "10/10" in pg.inner_text("#o-note")
            assert pg.locator("#form").is_hidden()
            taps_ok(pg)
            pg.click("#live"); assert pg.inner_text("#live") == "Tap again to turn your bot on"
            pg.click("#live"); pg.wait_for_selector("#o-done:not([hidden])")
            assert pg.locator("#live").is_hidden()
            pg.click("#lang"); assert "ఆన్ అయింది" in pg.inner_text("#o-done")
            taps_ok(pg)
            print(f"  ✓ [{scheme}] owner view: 10 test chats, two-tap Go live, Telugu")
            assert not errs, errs
            pg.close()
        b.close()
    print("onboard UI tests passed")


if __name__ == "__main__":
    sys.exit(main())
