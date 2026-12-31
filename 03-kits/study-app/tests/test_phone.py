"""Study app on a phone: build output, onboarding in Telugu, study -> self-test -> grade -> logged review, placement with
checked questions, a missed-day re-plan, backup in/out with a hostile file, typed-word reset, blocked storage.

  python3 -m pytest -q 03-kits/study-app/tests/test_phone.py   (needs Playwright Chromium)
"""
import json, re

from playwright.sync_api import expect
from conftest import EXAMS, phone, onboard, next_step, reviews, hide_toast

TOPIC_ID = re.compile(r"^t[0-9a-f]{10}$")


def test_build_output(site):
    out, _ = site
    idx = json.loads((out / "exams/index.json").read_text(encoding="utf-8"))["exams"]
    assert sorted(x["id"] for x in idx) == sorted(EXAMS)
    assert [x["sale"] for x in idx] == sorted((x["sale"] for x in idx), reverse=True)   # kits on sale first
    for x in idx:
        e = json.loads((out / "exams" / f"{x['id']}.json").read_text(encoding="utf-8"))
        assert e["topics"] and all(TOPIC_ID.match(t["id"]) for t in e["topics"]) and len({t["id"] for t in e["topics"]}) == len(e["topics"])
        assert all(d["source"].startswith("https://") for d in e["dates"])
        for p in e["qpapers"]:       # only checked papers whose sections are official topic lines
            assert p["checked"] and {s["en"] for s in p["sections"]} <= {t["en"] for t in e["topics"]}
    assert [x["qs"] > 0 for x in idx if x["id"] == "tgpsc-group-4"] == [True]
    sw = (out / "sw.js").read_text(encoding="utf-8")
    assert "__VERSION__" not in sw and "/*SHELL*/" not in sw
    for f in re.findall(r"'([^']+\.(?:woff2|css|js|json|svg|html|webmanifest))'", sw):
        assert (out / f).is_file(), f
    assert "ts-fsrs-5.4.2.js" in sw and "noto-sans-telugu-telugu-400-normal.woff2" in sw


def test_telugu_onboarding_then_plan(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url)
    assert pg.evaluate("document.documentElement.lang") == "te"
    expect(pg.locator(".hero h2")).to_contain_text("రోజులు")
    expect(pg.locator(".tasks .task")).not_to_have_count(0)
    assert pg.evaluate("document.fonts.ready.then(() => document.fonts.check('16px \"Noto Sans Telugu\"', 'తెలుగు'))")
    font = pg.evaluate("getComputedStyle(document.querySelector('.topic')).fontFamily")
    assert "Noto Sans Telugu" in font
    assert pg.errors == [] and pg.outside == []
    ctx.close()


def test_study_test_grade_and_review_are_logged(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    first = pg.locator(".tasks [data-topic]").first
    tid = first.get_attribute("data-topic")
    first.click()
    pg.locator("#testMe").click()
    expect(pg.locator(".prompt")).to_be_visible()                     # a recall prompt, no invented question
    expect(pg.locator('[data-grade="good"] small')).to_contain_text("back in")
    pg.locator('[data-grade="good"]').click()
    expect(pg.locator("#toast")).to_contain_text("comes back in")
    expect(pg.locator(f'.tasks .task.done')).to_have_count(1)
    rows = reviews(pg)
    assert len(rows) == 1 and rows[0]["topic"] == tid and rows[0]["grade"] == "good" and rows[0]["exam"] == "tgpsc-group-2"
    assert {"t", "rating", "state", "s", "d", "elapsed", "next", "format", "retention"} <= set(rows[0])
    pg.goto(url + "#/review/" + tid)
    pg.locator('[data-grade="hard"]').click()
    expect(pg.locator("#doneBack")).to_be_visible()
    assert len(reviews(pg)) == 2
    pg.goto(url + "#/syllabus")
    pg.locator('.chip[data-v="started"]').click()
    expect(pg.locator(".srow")).to_have_count(1)
    expect(pg.locator(".srow")).to_contain_text("Revised 1×")
    pg.goto(url + "#/progress")
    expect(pg.locator("#revTotal")).to_have_text("1")
    assert pg.errors == []
    ctx.close()


def test_placement_uses_checked_questions_with_their_source(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    pg.goto(url)
    pg.locator('.chip[data-v="en"]').click()
    next_step(pg)
    pg.locator('[data-exam="tgpsc-group-4"]').click()
    expect(pg.locator('[data-exam="tgpsc-group-4"][aria-checked="true"]')).to_be_visible()
    next_step(pg)
    pg.locator("#examDate").fill("2027-06-01")
    next_step(pg)
    next_step(pg)
    expect(pg.locator(".subj.quiz")).to_have_count(1)                  # Paper II has a checked paper; Paper I is self-rated
    expect(pg.locator(".subj.quiz")).to_contain_text("not an official paper")
    expect(pg.locator(".subj .chips")).to_have_count(1)
    for _ in range(5):
        pg.locator(".subj.quiz .btn.opt").first.click()
    expect(pg.locator(".subj [role=status]")).to_contain_text("Starting level")
    ctx.close()


def test_missed_days_replan_calmly(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    pg.locator(".tasks [data-topic]").first.click()
    pg.locator("#testMe").click()
    pg.locator('[data-grade="good"]').click()
    expect(pg.locator(".tasks .task.done")).to_have_count(1)
    pg.clock.set_system_time("2026-12-28T09:00:00")
    pg.reload()
    expect(pg.locator("#replan")).to_contain_text("missed: 4")
    expect(pg.locator(".tasks .task")).not_to_have_count(0)
    body = pg.locator("#app").inner_text()
    assert not re.search(r"fail|lazy|lost|behind|shame", body, re.I)
    ctx.close()


def test_backup_out_and_in_with_hostile_files(site, browser, tmp_path):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    pg.locator(".tasks [data-topic]").first.click()
    pg.locator("#testMe").click()
    pg.locator('[data-grade="easy"]').click()
    expect(pg.locator(".tasks .task.done")).to_have_count(1)            # the grade is saved and Today is back
    pg.goto(url + "#/settings")
    with pg.expect_download() as dl:
        pg.locator("#exportBtn").click()
    data = json.loads(open(dl.value.path(), encoding="utf-8").read())
    assert data["app"] == "kalpa-study" and len(data["reviews"]) == 1
    for name, body, msg in [("x.json", "{nope", "not a backup file"), ("y.json", '{"app":"evil","v":1,"state":{}}', "not a backup from this app"),
                            ("z.json", '{"app":"kalpa-study","v":1,"state":{"plans":{"__proto__":{"x":1}}},"reviews":[]}', "Backup opened")]:
        hide_toast(pg)
        pg.locator("#importFile").set_input_files(files=[{"name": name, "mimeType": "application/json", "buffer": body.encode()}])
        expect(pg.locator("#toast")).to_contain_text(msg)
        assert pg.evaluate("({}).x") is None
    pg.locator("#toast .btn").click()                                    # undo the last import: the exported state is back
    expect(pg.locator(".hero")).to_be_visible()
    assert len(reviews(pg)) == 1
    ctx.close()


def test_reset_needs_the_typed_word(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    onboard(pg, url, lang="en")
    pg.goto(url + "#/settings")
    pg.locator("#resetBtn").click()
    pg.locator("#confirmWord").fill("delet")
    pg.locator("dialog .btn.danger").click()
    expect(pg.locator("#confirmWord")).to_have_attribute("aria-invalid", "true")
    pg.locator("#confirmWord").fill("delete")
    pg.locator("dialog .btn.danger").click()
    expect(pg.locator(".onboard")).to_be_visible()
    assert reviews(pg) == []
    ctx.close()


def test_blocked_storage_still_works_and_says_so(site, browser):
    _, url = site
    ctx, pg = phone(browser, url)
    pg.add_init_script("Object.defineProperty(window, 'indexedDB', { value: { open() { throw new Error('blocked'); } } })")
    onboard(pg, url, lang="en")
    expect(pg.locator("#warn")).to_be_visible()
    expect(pg.locator("#warn")).to_contain_text("backup")
    ctx.close()
