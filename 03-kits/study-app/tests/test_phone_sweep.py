"""Study app: the 390 px tap sweep (every link, button and field tapped the way a thumb would: nothing covered or off-screen,
taps >= 44 px) on every screen in light and dark phone settings, offline after the first open, no outside requests, 404.

  python3 -m pytest -q 03-kits/study-app/tests/test_phone_sweep.py   (needs Playwright Chromium)
"""
import pathlib

import pytest
from playwright.sync_api import expect
from conftest import TAP, InDialog, phone, onboard, no_sideways, hide_toast

SHOTS = pathlib.Path("/tmp/study-shots")


def check(pg, name, scheme, scope=None):
    hide_toast(pg)
    pg.wait_for_timeout(120)
    no_sideways(pg)
    bad = TAP.sweep(scope or pg)
    SHOTS.mkdir(exist_ok=True)
    pg.screenshot(path=str(SHOTS / f"{name}-{scheme}.png"), full_page=True)
    assert bad == [], f"{name} ({scheme}): {bad[:5]}"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_every_screen_at_390(site, browser, scheme):
    _, url = site
    ctx, pg = phone(browser, url, scheme=scheme)
    n = iter(range(20))
    onboard(pg, url, exam="ssc-cgl", lang="te", shots=lambda: check(pg, f"onboard-{next(n)}", scheme))
    # a dark-mode phone still gets the white app (no black theme)
    assert pg.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(250, 250, 248)"
    check(pg, "today", scheme)
    pg.locator(".tasks [data-topic]").first.click()
    check(pg, "study", scheme)
    pg.locator("#testMe").click()
    check(pg, "test", scheme)
    pg.locator('[data-grade="good"]').click()
    expect(pg.locator(".tasks .task.done")).to_have_count(1)
    for route in ("syllabus", "progress", "settings"):
        pg.goto(url + "#/" + route)
        expect(pg.locator("#tabs .tab.on")).to_have_attribute("href", "#/" + route)
        check(pg, route, scheme)
    pg.locator("#resetBtn").click()
    check(pg, "reset-dialog", scheme, InDialog(pg))
    pg.keyboard.press("Escape")
    pg.goto(url + "404.html")
    check(pg, "404", scheme)
    assert pg.errors == [] and pg.outside == []
    ctx.close()


def test_works_offline_after_first_open(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    pg.evaluate("navigator.serviceWorker.ready.then(() => true)")
    pg.reload()                                       # the worker now controls the page and has cached the shell
    expect(pg.locator(".hero")).to_be_visible()
    ctx.set_offline(True)
    pg.reload()
    expect(pg.locator(".hero")).to_be_visible()
    pg.goto(url + "#/syllabus")
    expect(pg.locator(".subj-block").first).to_be_visible()
    ctx.set_offline(False)
    ctx.close()


def test_keyboard_reaches_skip_link_and_tabs(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    pg.reload()                                              # a fresh open: focus starts at the top of the page
    expect(pg.locator(".hero")).to_be_visible()
    pg.keyboard.press("Tab")
    assert pg.evaluate("document.activeElement.id") == "skip"
    expect(pg.locator("#skip")).to_have_text("Skip to content")
    pg.keyboard.press("Enter")
    expect(pg.locator(".hero")).to_be_visible()               # the skip link does not leave the screen
    ctx.close()
