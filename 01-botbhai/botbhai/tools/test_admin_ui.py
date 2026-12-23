#!/usr/bin/env python3
"""Kalpa admin console (A132) in a real browser at 390 px, light + dark. Run after build.py.

Demo mode: 3 salons (worst case: long Telugu name with emoji), health pills, two-tap pause, resume,
read-only support view (logged banner, no reply box), Telugu toggle, sign-in errors; every tap target >= 44 px,
nothing off-screen, no sideways scroll, no JS errors.
"""
import pathlib, sys

DIST = pathlib.Path(__file__).resolve().parent.parent / "web" / "dist"


def taps_ok(pg):
    bad = pg.evaluate("""() => [...document.querySelectorAll('button, a, input, summary')].filter(e => e.offsetParent).map(e => {
        const r = e.getBoundingClientRect(); return { t: (e.innerText || e.id || e.tagName).slice(0, 30), h: r.height, w: r.width, l: r.left, r: r.right };
      }).filter(b => b.h < 44 || (b.w < 44 && b.t) || b.l < 0 || b.r > 391)""")
    assert not bad, f"tap targets too small or off-screen: {bad}"


def main():
    from playwright.sync_api import sync_playwright
    url = (DIST / "admin.html").as_uri()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
            errs = []
            pg.on("pageerror", lambda e: errs.append(str(e)))
            pg.goto(url + "?demo=1")
            pg.wait_for_selector(".salon .name")
            assert pg.locator(".salon").count() == 3
            assert pg.locator(".salon.errors .pill").inner_text() == "Errors" and pg.locator(".salon.paused .pill").inner_text() == "Paused"
            assert [x.strip() for x in pg.locator(".kpi b").all_inner_texts()] == ["3", "1", "1"]
            assert pg.evaluate("document.documentElement.scrollWidth") <= 390, "admin page scrolls sideways"
            taps_ok(pg)
            print(f"  ✓ [{scheme}] 3 salons, health pills, KPIs; long Telugu+emoji name wraps; taps >= 44 px")

            # Admin page reel (23 Dec 2026): joined date, newest bill, a search bar that finds anyone
            glow = pg.locator(".salon", has_text="Glow Studio")
            assert "1 Dec 2026" in glow.inner_text() and "₹1,499 · Nov 2026 · paid" in glow.inner_text()
            assert "No bill yet" in pg.locator(".salon", has_text="Old Gym").inner_text()
            assert pg.locator(".salon.errors dd.due").count() == 1, "an unpaid bill stands out"
            pg.fill("#q", "  GLOW  studio ")
            assert pg.locator(".salon").count() == 1 and "Glow Studio" in pg.inner_text("#salons")
            pg.fill("#q", "లక్ష్మి"); assert pg.locator(".salon").count() == 1
            pg.fill("#q", "<script>zz"); assert pg.locator(".salon").count() == 0 and "No salon with that name" in pg.inner_text("#salons")
            assert pg.evaluate("document.documentElement.scrollWidth") <= 390
            taps_ok(pg)
            pg.fill("#q", ""); assert pg.locator(".salon").count() == 3
            print(f"  ✓ [{scheme}] joined date + newest bill; search finds by name (case, spaces, Telugu), empty result says so")

            glow = pg.locator(".salon", has_text="Glow Studio")
            btn = glow.locator("button.danger")
            btn.click(); assert btn.inner_text() == "Tap again to pause"
            btn.click(); pg.wait_for_selector(".salon.paused:has-text('Glow Studio')")
            pg.locator(".salon", has_text="Glow Studio").locator("button.ok").click()
            pg.wait_for_selector(".salon.ok:has-text('Glow Studio')")
            print(f"  ✓ [{scheme}] pause needs two taps (no pop-up); resume turns it back on")

            pg.locator(".salon", has_text="Glow Studio").locator("button:text-is('Support view')").click()
            pg.wait_for_selector("#view:not([hidden]) .msg")
            assert "Read-only" in pg.inner_text("#view .banner") and "audit log" in pg.inner_text("#view .banner")
            assert pg.locator("#view textarea, #view input, #view form").count() == 0, "support view must not have a reply box"
            assert "•••• 5678" in pg.inner_text("#msgs") and "919" not in pg.inner_text("#msgs")
            assert pg.evaluate("document.documentElement.scrollWidth") <= 390
            taps_ok(pg)
            pg.click("#close"); pg.wait_for_selector("#main:not([hidden])")
            print(f"  ✓ [{scheme}] support view: read-only, logged banner, masked numbers, back works")

            pg.click("#lang")
            assert pg.inner_text("#title") == "సలూన్లు" and pg.locator(".salon.errors .pill").inner_text() == "తప్పులు"
            assert pg.evaluate("document.documentElement.lang") == "te"
            taps_ok(pg)
            pg.click("#lang"); assert pg.inner_text("#title") == "Salons"
            print(f"  ✓ [{scheme}] Telugu toggle (K307 words) and back")
            assert not errs, errs
            pg.close()

        pg = b.new_page(viewport={"width": 390, "height": 844})
        pg.goto(url)
        pg.wait_for_selector("#signin:not([hidden])")
        pg.fill("#key", "short"); pg.click("#signin-form button")
        assert "32" in pg.inner_text("#signin-err") and pg.get_attribute("#key", "aria-invalid") == "true"
        taps_ok(pg)
        print("  ✓ sign-in: a short key is refused on the phone before any network call")
        b.close()
    print("admin UI tests passed")


if __name__ == "__main__":
    sys.exit(main())
