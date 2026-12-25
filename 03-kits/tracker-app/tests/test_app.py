"""A368 tracker v2: build + phone tests (Playwright Chromium, 390 px, light + dark).

  python3 -m pytest 03-kits/tracker-app/tests/test_app.py -q

Covers: build for all exams (27 JSON kits + GATE), offline after first open, no outside requests, 3-step welcome,
ticking + undo + streak, timer, mock form (validation, hostile names), chart, backup export/import (hostile file),
reset with a named confirm, broken storage, load failure, 404, and the 390 px tap sweep on every screen and dialog.
"""
import functools, http.server, importlib.util, json, pathlib, re, sys, threading

import pytest
from playwright.sync_api import expect, sync_playwright

HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import build  # noqa: E402

_s = importlib.util.spec_from_file_location("tap", ROOT / "00-hq/site/tests/test_tap_sweep.py")
TAP = importlib.util.module_from_spec(_s); _s.loader.exec_module(TAP)
DAY = "2026-12-04T09:00:00"            # pinned clock: GATE 2027 CS is 64 days away (final stretch)


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("dist")
    assert build.main(["--out", str(out)]) == 0

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield out, f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def phone(browser, scheme="light", clock=True, **kw):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme, accept_downloads=True, **kw)
    pg = ctx.new_page()
    if clock:
        pg.clock.install(time=DAY)
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)[:120]))
    return ctx, pg


def start(pg, url, exam="gate-2027-cs"):
    pg.goto(url + exam + "/")
    for _ in range(4):                                                     # language, exam date, where you are, daily load
        pg.locator(".welcome .btn.primary").click()
    expect(pg.locator(".welcome")).to_have_count(0)


def no_sideways(pg):
    assert pg.evaluate("document.scrollingElement.scrollWidth") <= 391, "page scrolls sideways"


# ---------------------------------------------------------------- build
def test_build_every_exam(site):
    out, _ = site
    ids = sorted(p.parent.name for p in out.glob("*/kit.json"))
    assert len(ids) == 28 and "gate-2027-cs" in ids and "tgpsc-group-2" in ids
    for i in ids:
        k = json.loads((out / i / "kit.json").read_text(encoding="utf-8"))
        assert k["topics"] and len({t["id"] for t in k["topics"]}) == len(k["topics"])
        assert all(re.fullmatch(r"https://\S+", d["source"]) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d["date"]) for d in k["dates"])
        m = json.loads((out / i / "manifest.webmanifest").read_text(encoding="utf-8"))
        assert m["display"] == "standalone" and m["start_url"] == "./"
        sw = (out / i / "sw.js").read_text(encoding="utf-8")
        assert "__VERSION__" not in sw
        for f in re.findall(r"'([^']+\.(?:woff2?|css|js|json|svg|html|webmanifest))'", sw):
            assert (out / i / f).exists(), f"{i}: sw caches missing {f}"
        assert "live.json" not in sw.split("const SHELL")[1].split("];")[0] and "live\\.json" in sw          # the live file is never cached, always asked from the network
        live = json.loads((out / i / "live.json").read_text(encoding="utf-8")); kit = json.loads((out / i / "kit.json").read_text(encoding="utf-8"))
        assert live["rev"] == kit["rev"] and live["trev"] == kit["trev"] and live["id"] == i and live["dates"] == [{k: v for k, v in d.items() if v not in ("", None)} for d in kit["dates"]]
    tg = json.loads((out / "tgpsc-group-2" / "kit.json").read_text(encoding="utf-8"))
    assert len(tg["topics"]) == 61 and all(t.get("te") for t in tg["topics"])       # TGPSC's 61 official items, word for word, with Telugu
    gate = json.loads((out / "gate-2027-cs" / "kit.json").read_text(encoding="utf-8"))
    assert [d["date"] for d in gate["dates"] if d["exam"]][0] == "2027-02-06"
    win = [d for d in gate["dates"] if d.get("end")]
    assert len(gate["dates"]) == 4 and not win and [d["date"] for d in gate["dates"] if d["exam"]] == ["2027-02-06", "2027-02-07"]   # CS papers only (tentative CS schedule, 14 Dec 2026); plus city allotment and result
    assert tg["lang"] == "te" and gate["lang"] == "en"                              # Telugu first for TS/AP kits
    assert all(json.loads((out / i / "kit.json").read_text(encoding="utf-8"))["lang"] == "te" for i in ids if re.match(r"(tgpsc|appsc|tslprb|ts|tg|ap)-", i))
    assert gate["contact"] == build.contact()["email"]
    man = (out / "ibps-clerk" / "manual.json").read_text(encoding="utf-8")
    assert "[channel link]" not in man and "coming soon" in man
    assert ("[[mailto:" in man) == bool(build.contact()["email"]) and ("[support contact]" in man) != bool(build.contact()["email"])
    assert "{{" not in (out / "gate-2027-cs" / "index.html").read_text(encoding="utf-8")


def test_long_official_lines_become_day_size_parts_and_no_character_is_lost():
    """The app cuts a long official line into parts; the official words must come through untouched."""
    cut = 0
    for e in build.exams():
        kit = build.kit_json(e); rows = iter(kit["topics"])
        assert [t["n"] for t in kit["topics"]] == list(range(1, len(kit["topics"]) + 1)) and len({t["id"] for t in kit["topics"]}) == len(kit["topics"])
        for t in e["topics"]:
            if t.get("line"):                                                          # a written sub-topic (topics_detail): one topic, under its official line
                row = next(rows); assert row["en"] == t["en"] and row["head"] == t["line"] and row["part"] == [t["pi"], t["pn"]]
                continue
            parts = build.split_parts(t["en"])
            assert "".join(parts) == t["en"], (e["id"], t["en"][:60])                 # nothing lost, added or reordered
            if len(t["en"]) <= build.PART_MAX:
                assert parts == [t["en"]]
            if t["te"] or len(parts) == 1:                                             # Telugu lines and short lines stay one topic
                row = next(rows); assert row["en"] == t["en"] and "part" not in row
                continue
            cut += 1
            for i, p in enumerate(parts, 1):
                row = next(rows)
                assert row["part"] == [i, len(parts)] and row["sub"] == t["sub"] and 3 <= len(row["head"]) <= 61
                assert row["en"] and row["en"] in t["en"] and len(p) >= build.PART_MIN, (e["id"], p)
                assert len(p) <= build.PART_MAX or not any(r < 3 for c, r in build._cuts(p) if build.PART_MIN <= c <= len(p) - build.PART_MIN), (e["id"], len(p), p[:80])
        assert next(rows, None) is None
    assert cut > 240                                                                   # the long TS DSC and TET lines really are cut (TGPSC kits now keep each official item whole; 10 Dec: TG TET Paper II Social Studies has Telugu, so stays whole)
    assert build.split_parts("x" * 500) == ["x" * 500]                                 # nowhere safe to cut: left whole
    s = "Units and measurement, e.g. the S.I. system of Dr. A. Kumar (mass, length, time), accuracy to 2.5 per cent. " * 4
    for p in build.split_parts(s):                                                     # never after e.g. / Dr. / an initial / a decimal
        assert not re.search(r"(e\.g\.|Dr\.|S\.I\.|\bA\.|2\.) $", p) and p.count("(") == p.count(")"), p
    r = "Freedom struggle from 1857 – 1947 for Classes VI - X, ending on 15 August, 1947 with the pollution of air, water and soil. " * 3
    for p in build.split_parts(r)[:-1]:                                                # not inside a year range, a class range or a date
        assert not re.search(r"(1857|VI|August,) $", p), p
    assert build.part_head("Child – Development and Learning: Stages and Dimensions of Development") == "Child – Development and Learning"


def test_no_foreign_words_reach_the_student():
    """Akhil, 5 Dec 2026: use the techniques, do not show Japanese or Chinese words. Guards the app's words, the manual and every built kit."""
    bad = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]|kakomon|cuotiben|koujue|goroawase|ondoku|kumon|shisa kanko|akahon|gaokao|analects|confuci|zengzi"
                     r"|జపాన్|జపనీస్|చైనా|చైనీస్|కుమోన్|గావోకావో|కన్ఫ్యూషి|जापान|चीन|कुमोन|गाओकाओ|कन्फ़्यूशि|कन्फ्यूशि", re.I)
    L = json.loads((HERE / "web/labels.json").read_text(encoding="utf-8"))
    hits = [(l, k) for l in L for k, v in L[l].items() if bad.search(v) or re.search(r"\bjapan|\bchina|\bchinese", v, re.I)]
    assert not hits, hits
    manual = (HERE.parent / "manual/content.json").read_text(encoding="utf-8")
    assert not bad.search(manual) and not re.search(r"\bjapan|\bchina\b", manual, re.I)
    for e in build.exams():                                    # kit text the app adds around the official syllabus (memory notes, guide, plan)
        kit = build.kit_json(e)
        extra = json.dumps([kit.get("guide"), kit.get("plan"), kit.get("x"), [t.get("mem") for t in kit["topics"]]], ensure_ascii=False)
        extra = extra.replace("పాకిస్తాన్, ఆఫ్ఘనిస్తాన్, చైనా, నేపాల్", "")   # India's neighbours in a geography note: a map fact, not a study-method label
        extra = extra.replace("చైనా: సన్ యట్-సేన్", "").replace("చైనాతో పంచశీల", "")   # TG TET syllabus lines name China (history facts, A418), not a study-method label
        extra = extra.replace("ఈజిప్టు, చైనా (హువాంగ్ హో)", "").replace("పంచశీల: చైనాతో", "").replace("ఫ్రాన్స్, రష్యా, చైనా)", "")   # TS DSC SGT notes: river civilisations, Panchsheel, UN veto members (history facts)
        assert not bad.search(extra), (e["id"], bad.search(extra).group(0))
    app = (HERE / "web/app.js").read_text(encoding="utf-8")
    assert "_o'" not in app and "ROLE_O" not in app             # no "where it comes from" line is drawn


def test_labels_complete():
    L = json.loads((HERE / "web/labels.json").read_text(encoding="utf-8"))
    assert set(L) == {"en", "te", "hi"} and set(L["en"]) == set(L["te"]) == set(L["hi"])
    used = set(re.findall(r"\bt\('(\w+)'", (HERE / "web/app.js").read_text(encoding="utf-8")))
    used |= {'live_title', 'live_none', 'live_off', 'live_fail'}                # picked by state in the 'check now' toast
    used = (used - {'st', 'load_', 'r_', 'm10_neg'}) | {'st0', 'st1', 'st2', 'st3', 'load_light', 'load_normal', 'load_intense'}
    used |= {f'r_{r}_{p}' for r in ('one', 'try', 'aloud', 'solve', 'timed', 'rev') for p in 'nd'} | {'r_fix_d'}   # t('r_' + role + '_n' / '_d'); the mistake day is named by m2_n
    used = (used - {'begin_', 'gs_'}) | {f'begin_{k}' for k in ('today', 'monday', 'month')} | {f'gs_{k}' for k in ('unlock', 'syllabus', 'cal', 'first')}   # t('begin_' + choice), t('gs_' + step)
    used |= {f'm{i}_{p}' for i in range(1, 11) for p in 'ndw'} | {'m10_d_omr', 'm10_d_cbt', 'm10_neg0', 'm10_neg1'} | {f'mis_c{i}' for i in range(5)} | {f'mis_h{i}' for i in range(1, 5)}
    assert not [k for k in L['en'] if k.startswith('tip_')]      # t('st' + n), t('load_' + l), t('tip_' + n)
    assert used <= set(L["en"]), used - set(L["en"])



def test_window_end_rows_are_not_exam_days():
    """Review 11 Dec 2026: 'Tier-I exam window ends' (SSC CHSL) and 'Exam window closes' (TG TET) are the end of a window, not an exam day to count to."""
    src = "https://example.gov.in/notice.pdf"
    for ev in ("Tier-I exam window ends", "Exam window closes", "Admit card", "Last date to apply and pay fee"):
        assert build.date_row("2027-01-15", ev, src)["exam"] is False, ev
    for ev in ("Exam window opens (CBT, 3 to 15 Jan)", "Exam day 1 of 2", "Exam weekend 1 of 3", "Tier-I exam"):
        assert build.date_row("2027-01-03", ev, src)["exam"] is True, ev
    kits = {k["id"]: k for k in build.exams()}
    assert not [x for x in kits["ssc-chsl"]["dates"] if x["exam"]]
    # TG TET Jan 2027: the official paper-wise schedule (22 Dec 2026) replaced the 3-15 Jan window
    assert [(x["date"], x.get("paper"), x.get("sub"), x.get("end")) for x in kits["tg-tet"]["dates"] if x["exam"]] == [
        ("2027-01-03", 0, None, None), ("2027-01-04", 1, "Social Studies", None), ("2027-01-05", 0, None, None), ("2027-01-06", 1, "option (a)", "2027-01-07")]
    assert [(x["date"], x.get("end")) for x in kits["gate-2027-cs"]["dates"] if x["exam"]] == [("2027-02-06", None), ("2027-02-07", None)]   # the GATE family's other weekends are not CS days

# ---------------------------------------------------------------- flows
def test_first_run_today_tick_undo_streak_and_reload(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    reqs = []
    pg.on("request", lambda r: reqs.append(r.url))
    pg.goto(url + "gate-2027-cs/")
    expect(pg.get_by_text("Step 1 of 4")).to_be_visible()
    pg.get_by_role("button", name="తెలుగు").click()                      # language on step 1 changes the words at once
    expect(pg.get_by_role("button", name="తర్వాత")).to_be_visible()
    pg.get_by_role("button", name="English").click()
    pg.get_by_role("button", name="Next").click()
    expect(pg.get_by_label("My exam date")).to_have_value("2027-02-06")     # official date filled in
    pg.get_by_role("button", name="Next").click()
    expect(pg.get_by_role("button", name="I'm starting fresh")).to_have_attribute("aria-pressed", "true")
    pg.get_by_role("button", name="Next").click()
    pg.get_by_role("button", name="Start studying").click()
    expect(pg.locator(".big")).to_have_text("64")
    expect(pg.locator(".stretch")).to_contain_text("Final stretch: 64 days left")
    tasks = pg.locator(".task")
    expect(tasks).to_have_count(2)
    expect(pg.locator("#streak")).to_contain_text("Start your streak today")   # never "0-day streak"
    expect(pg.locator("#streak")).not_to_contain_text("0")
    tasks.first.click()
    expect(pg.locator("#toast")).to_contain_text("Marked done")
    pg.get_by_role("button", name="Undo").click()
    pg.wait_for_timeout(350)
    expect(pg.locator(".task.done")).to_have_count(0)
    tasks.first.click(); pg.wait_for_timeout(350)
    expect(pg.locator("#streak")).to_contain_text("1-day streak")
    pg.reload()
    expect(pg.locator(".task.done")).to_have_count(1)                     # saved on the phone, welcome not shown again
    expect(pg.locator(".welcome")).to_have_count(0)
    assert all(u.startswith(url) for u in reqs), [u for u in reqs if not u.startswith(url)]
    assert not pg.errors
    ctx.close()


def test_revision_due_next_day(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.locator(".task").first.click(); pg.wait_for_timeout(350)
    pg.clock.set_fixed_time("2026-12-05T09:00:00"); pg.reload()
    expect(pg.locator(".task").first).to_contain_text("Revise · round 1 of 4")
    expect(pg.locator("#streak")).to_contain_text("1-day streak")
    ctx.close()


def test_timer_logs_minutes(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="Start 25-minute study timer").click()
    expect(pg.get_by_role("timer")).to_have_text(re.compile(r"^2[45]:\d\d$"))
    pg.clock.run_for("10:00")
    expect(pg.get_by_role("timer")).to_have_text(re.compile(r"^1[45]:\d\d$"))
    pg.reload()                                                            # closing the app does not lose the timer
    expect(pg.get_by_role("timer")).to_have_text(re.compile(r"^1[45]:\d\d$"))
    pg.clock.run_for("15:30")
    expect(pg.locator("#toast")).to_contain_text("25 minutes studied")
    expect(pg.locator(".timer")).to_contain_text("25 min studied today")
    expect(pg.locator("#streak")).to_contain_text("1-day streak")
    ctx.close()


def test_progress_rings_and_status(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="Progress").click()
    pg.locator(".subj summary").first.click()
    sel = pg.locator(".subj select").first
    sel.select_option("3")
    expect(pg.locator(".subj summary").first).to_contain_text("1 of")
    pg.reload(); pg.get_by_role("button", name="Progress").click(); pg.locator(".subj summary").first.click()
    expect(pg.locator(".subj select").first).to_have_value("3")
    ctx.close()


def test_mocks_validation_hostile_name_chart_delete(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="Mock tests").click()
    expect(pg.get_by_text("No mock tests yet.")).to_be_visible()
    pg.get_by_role("button", name="Add a mock test").click()
    pg.get_by_label("Marks you got").fill("120"); pg.get_by_label("Total marks").fill("100")
    pg.get_by_role("button", name="Save").click()
    expect(pg.get_by_text("Your marks cannot be more than the total.")).to_be_visible()
    pg.get_by_label("Test name (optional)").fill("<img src=x onerror=alert(1)> 🔥📚 " + "Very long mock name " * 10)
    pg.get_by_label("Marks you got").fill("45.5")
    pg.get_by_label("Questions you answered (optional)").fill("60"); pg.get_by_label("Answers that were right (optional)").fill("48")
    pg.get_by_role("button", name="Save").click()
    expect(pg.locator(".mock")).to_have_count(1)
    expect(pg.locator(".mock")).to_contain_text("<img src=x")              # shown as text, never run
    pg.get_by_role("button", name="Add a mock test").click()
    pg.get_by_label("Marks you got").fill("62"); pg.get_by_role("button", name="Save").click()   # total remembered from last time
    expect(pg.locator(".chart polyline")).to_have_count(1)
    expect(pg.locator(".chart svg")).to_have_attribute("aria-label", re.compile("62% marks"))
    no_sideways(pg)
    pg.locator(".mock .icon-btn").first.click()
    expect(pg.locator("#dlg")).to_contain_text("Delete the mock test")
    pg.get_by_role("button", name="Yes, delete").click()
    expect(pg.locator(".mock")).to_have_count(1)
    pg.get_by_role("button", name="Undo").click()
    expect(pg.locator(".mock")).to_have_count(2)
    assert not pg.errors
    ctx.close()


def test_backup_export_import_hostile_and_reset(site, browser, tmp_path):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.locator(".task").first.click(); pg.wait_for_timeout(350)
    pg.get_by_role("button", name="More").click()
    with pg.expect_download() as dl:
        pg.get_by_role("button", name="Save a backup file").click()
    saved = tmp_path / "backup.json"; dl.value.save_as(saved)
    data = json.loads(saved.read_text(encoding="utf-8"))
    assert data["exam"] == "gate-2027-cs" and len(data["topics"]) == 1
    bad = tmp_path / "bad.json"; bad.write_text("{not json", encoding="utf-8")
    other = tmp_path / "other.json"; other.write_text(json.dumps({**data, "exam": "ssc-cgl"}), encoding="utf-8")
    big = tmp_path / "big.json"; big.write_text("x" * (2 * 1024 * 1024 + 10), encoding="utf-8")
    for f, msg in ((bad, "not a tracker backup"), (other, "different exam"), (big, "too big")):
        pg.locator("input[type=file]").set_input_files(str(f))
        expect(pg.locator("#toast")).to_contain_text(msg)
    pg.get_by_role("button", name="Clear all my progress").click()
    expect(pg.locator("#dlg")).to_contain_text("Clear all progress for GATE 2027 CS?")
    pg.get_by_role("button", name="Cancel").click()
    pg.get_by_role("button", name="Clear all my progress").click()
    pg.get_by_role("button", name="Yes, clear everything").click()
    expect(pg.locator(".task.done")).to_have_count(0)
    pg.get_by_role("button", name="More").click()
    pg.locator("input[type=file]").set_input_files(str(saved))
    expect(pg.locator("#toast")).to_contain_text("Backup loaded")
    pg.get_by_role("button", name="Today", exact=True).click()
    expect(pg.locator(".task.done")).to_have_count(1)
    ctx.close()


def test_language_and_theme_settings(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url, "tgpsc-group-2")
    expect(pg.locator(".tab").nth(3)).to_have_text("ఇంకా")                     # opens in Telugu
    pg.locator(".tab").nth(3).click()
    pg.get_by_role("button", name="हिन्दी").click()
    expect(pg.get_by_role("button", name="आज", exact=True)).to_be_visible()
    pg.get_by_role("button", name="తెలుగు").click()
    pg.get_by_role("button", name="డార్క్").click()
    assert pg.evaluate("document.documentElement.dataset.theme") == "dark"
    pg.get_by_role("button", name="ఈరోజు", exact=True).click()
    expect(pg.locator(".task .tn").first).to_have_text(re.compile("[ఀ-౿]"))   # Telugu topic names
    assert pg.evaluate("document.documentElement.lang") == "te"
    ctx.close()


def test_no_date_exam_shows_plain_message(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url, "upsc-cse")
    expect(pg.locator(".hero")).to_contain_text("Exam date not announced yet")
    expect(pg.locator(".stretch")).to_have_count(0)
    ctx.close()


def test_storage_blocked_still_works(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    start(pg, url)
    expect(pg.locator("#warn")).to_contain_text("not saving your progress")
    pg.locator(".task").first.click()
    expect(pg.locator(".task.done")).to_have_count(1)
    assert not pg.errors
    ctx.close()


def test_load_failure_has_retry_and_skeleton_first(site, browser):
    _, url = site
    ctx, pg = phone(browser, service_workers="block")                    # the cache would answer instead of the network
    pg.route("**/kit.json", lambda r: r.abort())
    pg.goto(url + "gate-2027-cs/")
    expect(pg.get_by_role("button", name="Try again")).to_be_visible()
    pg.unroute("**/kit.json")
    pg.goto(url + "gate-2027-cs/")
    expect(pg.get_by_text("Step 1 of 4")).to_be_visible()
    pg.route("**/app.js", lambda r: r.abort())                           # freeze the page before the plan loads
    pg.goto(url + "gate-2027-cs/")
    expect(pg.locator(".skel")).to_be_visible()                           # grey skeleton, never a blank page
    assert pg.locator("main").get_attribute("aria-busy") == "true"
    ctx.close()


def test_offline_after_first_open(site, browser):
    _, url = site
    ctx, pg = phone(browser, clock=False, service_workers="allow")
    pg.goto(url + "ssc-cgl/")
    pg.wait_for_function("navigator.serviceWorker.controller !== null || navigator.serviceWorker.ready.then(()=>true)")
    pg.evaluate("navigator.serviceWorker.ready")
    pg.reload(); pg.wait_for_function("navigator.serviceWorker.controller !== null")
    ctx.set_offline(True)
    pg.reload()
    expect(pg.get_by_text("Step 1 of 4")).to_be_visible()
    ctx.close()


def test_404_and_chooser(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.goto(url + "404.html")
    expect(pg.get_by_role("heading", name="This page is not here")).to_be_visible()
    pg.get_by_role("link", name="Open my tracker").click()
    expect(pg.get_by_role("heading", name="Choose your exam")).to_be_visible()
    expect(pg.locator(".pick a")).to_have_count(28)
    ctx.close()


class InDialog:
    """The template sweep, scoped to an open modal: controls behind a modal are covered on purpose."""
    def __init__(self, pg, sel="#dlg[open]"):
        self.pg, self.sel = pg, sel

    def locator(self, q):
        return self.pg.locator(self.sel).locator(q)

    def __getattr__(self, k):
        return getattr(self.pg, k)


# ---------------------------------------------------------------- 390 px tap sweep, light + dark, every screen
def seed(pg):
    pg.add_init_script("""localStorage.setItem('kalpa-tracker:gate-2027-cs:v2', JSON.stringify({v:2,exam:'gate-2027-cs',lang:'en',theme:'system',welcomed:true,start:'2026-11-20',
      topics:{},days:['2026-12-02','2026-12-03'],mocks:[{id:'a1',at:1,date:'2026-11-22',name:'Mock 1 '+'😀'.repeat(20),got:41,total:100,tried:60,right:41},
      {id:'a2',at:2,date:'2026-12-01',name:'Mock 2',got:55.5,total:100,tried:65,right:52}],tm:{},mins:{},timer:null}))""")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_tap_sweep_390(site, browser, scheme):
    _, url = site
    bad = []
    ctx, pg = phone(browser, scheme)
    pg.goto(url + "gate-2027-cs/")
    for step in range(4):
        if step == 2:                                                        # "start where you are" with topics open
            pg.get_by_role("button", name="I have studied some").click()
            pg.locator(".w-sub summary").first.click()
            bad += [f"welcome 3 (some): {x}" for x in TAP.sweep(pg)]
            pg.get_by_role("button", name="I'm starting fresh").click()
        bad += [f"welcome {step + 1}: {x}" for x in TAP.sweep(pg)]
        no_sideways(pg)
        pg.locator(".welcome .btn.primary").click()
    for tab in ("Today", "Progress", "Mock tests", "More"):
        pg.get_by_role("button", name=tab, exact=True).click()
        if tab == "Progress":
            pg.locator(".subj summary").first.click()
        bad += [f"{tab}: {x}" for x in TAP.sweep(pg)]
        no_sideways(pg)
    pg.get_by_role("button", name="Mock tests").click()
    pg.get_by_role("button", name="Add a mock test").click()
    bad += [f"mock form: {x}" for x in TAP.sweep(InDialog(pg))]
    pg.keyboard.press("Escape")
    pg.get_by_role("button", name="More").click()
    pg.locator(".card").filter(has_text="My exam date").get_by_role("button").first.click()
    bad += [f"date dialog: {x}" for x in TAP.sweep(InDialog(pg))]
    pg.keyboard.press("Escape")
    ctx.close()
    ctx, pg = phone(browser, scheme); seed(pg)
    pg.goto(url + "gate-2027-cs/")
    for tab in ("Today", "Mock tests"):
        pg.get_by_role("button", name=tab, exact=True).click()
        bad += [f"seeded {tab}: {x}" for x in TAP.sweep(pg)]
        no_sideways(pg)
    pg.get_by_role("button", name="More").click(); pg.get_by_role("button", name="Clear all my progress").click()
    bad += [f"reset dialog: {x}" for x in TAP.sweep(InDialog(pg))]
    for page in ("404.html", ""):
        pg.goto(url + page)
        bad += [f"/{page}: {x}" for x in TAP.sweep(pg)]
    assert not pg.errors
    ctx.close()
    assert not bad, "\n".join(bad)


# ---------------------------------------------------------------- audit 4 Dec 2026: date, start where you are, % done, reminder, contact
def test_telugu_first_for_ts_kits(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.goto(url + "tgpsc-group-2/")
    expect(pg.locator(".welcome .w-t")).to_have_text(re.compile("[ఀ-౿]"))      # first screen already in Telugu
    expect(pg.locator("h1")).to_have_count(1)                                   # one page heading during the welcome too (audit 17 Dec 2026)
    expect(pg.get_by_role("button", name="తెలుగు")).to_have_attribute("aria-pressed", "true")
    pg.get_by_role("button", name="English").click()                         # still changeable
    expect(pg.get_by_role("button", name="Next")).to_be_visible()
    ctx.close()


def test_no_official_date_ask_student_then_countdown_tentative(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.goto(url + "tgpsc-group-2/")
    pg.get_by_role("button", name="English").click(); pg.get_by_role("button", name="Next").click()
    expect(pg.get_by_text("Not announced yet. Type your best guess.")).to_be_visible()
    box = pg.get_by_label("My exam date")
    expect(box).to_have_value("")
    box.fill("2026-11-01"); pg.get_by_role("button", name="Next").click()      # past date: plain error, stays on step 2
    expect(pg.get_by_text("Pick a date from today on.")).to_be_visible()
    box.fill("2027-03-04"); pg.get_by_role("button", name="Next").click()
    pg.get_by_role("button", name="Next").click(); pg.get_by_role("button", name="Start studying").click()
    expect(pg.locator(".big")).to_have_text("90")
    expect(pg.locator(".hero")).to_contain_text("(tentative)")
    pg.get_by_role("button", name="More").click(); pg.get_by_role("button", name="తెలుగు").click()
    pg.get_by_role("button", name="ఈరోజు", exact=True).click()
    expect(pg.locator(".hero")).to_contain_text("(తాత్కాలికం)")
    ctx.close()


def test_upsc_hero_button_sets_date_and_hostile_input(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url, "upsc-cse")
    pg.get_by_role("button", name="Add my exam date").click()
    box = pg.locator("#dlg").get_by_label("My exam date")
    for bad in ("2026-12-03", "2040-01-01"):
        box.fill(bad); pg.get_by_role("button", name="Save date").click()
        expect(pg.locator("#dlg")).to_contain_text("Pick a date from today on.")
    pg.evaluate("document.getElementById('f-target').type='text'")             # a typed value the date picker would never give
    box.fill("<img src=x onerror=alert(1)>"); pg.get_by_role("button", name="Save date").click()
    expect(pg.locator("#dlg")).to_contain_text("Pick a date from today on.")
    box.fill("2026-12-05"); pg.get_by_role("button", name="Save date").click()
    expect(pg.locator(".big")).to_have_text("1")
    expect(pg.locator(".hero")).to_contain_text("day to the exam")
    assert not pg.errors
    ctx.close()


def test_gate_own_paper_day_overrides_official(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="More").click()
    expect(pg.locator(".dates li")).to_have_count(4)                           # city allotment, CS paper days 6 and 7 Feb (tentative CS schedule), result
    expect(pg.locator(".dates li").filter(has_text="–")).to_have_count(0)      # two differently worded CS days: no window row
    pg.locator(".card").filter(has_text="My exam date").get_by_role("button").first.click()
    pg.locator("#dlg").get_by_label("My exam date").fill("2027-02-14"); pg.get_by_role("button", name="Save date").click()
    pg.get_by_role("button", name="Today", exact=True).click()
    expect(pg.locator(".big")).to_have_text("72")
    expect(pg.locator(".hero")).to_contain_text("(your date)")
    ctx.close()


def test_start_where_you_are_counts_done_and_skips_them(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.goto(url + "gate-2027-cs/")
    first = json.loads(pg.evaluate("fetch('kit.json').then(r=>r.text())"))
    sub0 = [t for t in first["topics"] if t["sub"] == 0]
    pg.get_by_role("button", name="Next").click(); pg.get_by_role("button", name="Next").click()
    pg.get_by_role("button", name="I have studied some").click()
    pg.locator(".w-subj").first.click()                                       # whole first subject
    expect(pg.get_by_role("status")).to_contain_text(f"{len(sub0)} topics ticked")
    pg.get_by_role("button", name="Next").click()
    pg.get_by_role("button", name="Intense").click()
    expect(pg.locator(".welcome")).to_contain_text("You work on 4 topics a day")   # 64 days for the topics left: each gets more than one day
    pg.get_by_role("button", name="Start studying").click()
    names = pg.locator(".task .tn").all_inner_texts()
    assert len(names) == 4 and not set(names) & {t["en"] for t in sub0}         # done topics are not new again
    expect(pg.locator("#streak")).to_contain_text("Start your streak today")   # ticking at welcome is not a study day
    pg.get_by_role("button", name="Progress").click()
    pct = round(100 * len(sub0) / len(first["topics"]))
    expect(pg.locator(".overall")).to_contain_text(f"{pct}% of the syllabus done")
    expect(pg.locator(".overall")).to_contain_text(f"{pct}% started")
    expect(pg.locator(".subj summary").first).to_contain_text(f"{len(sub0)} of {len(sub0)} done")
    ctx.close()


def test_learning_is_started_not_done(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="Progress").click()
    pg.locator(".subj summary").first.click()
    pg.locator(".subj select").first.select_option("1")
    expect(pg.locator(".subj summary").first).to_contain_text("0 of")
    expect(pg.locator(".subj summary").first).to_contain_text("1 started")
    ctx.close()


def parse_ics(text):
    """Small RFC 5545 reader for the test: CRLF lines, unfold, nested BEGIN/END must balance."""
    assert "\n" not in text.replace("\r\n", ""), "bare LF"
    lines = text.replace("\r\n ", "").split("\r\n")
    assert lines[-1] == "" and lines[0] == "BEGIN:VCALENDAR"
    stack, events = [], []
    for ln in lines[:-1]:
        k, _, v = ln.partition(":")
        assert _ == ":", ln
        if k == "BEGIN":
            stack.append(v); events.append({}) if v == "VEVENT" else None
        elif k == "END":
            assert stack.pop() == v
        elif stack and stack[-1] == "VEVENT":
            events[-1][k] = v
        elif stack and stack[-1] == "VALARM":
            events[-1].setdefault("alarms", []).append((k, v))
    assert not stack
    return events


def test_daily_reminder_ics_is_made_on_the_phone(site, browser, tmp_path):
    _, url = site
    ctx, pg = phone(browser)
    reqs = []
    start(pg, url)
    pg.on("request", lambda r: reqs.append(r.url))
    pg.get_by_role("button", name="More").click()
    pg.get_by_label("Reminder time").fill("06:30")
    with pg.expect_download() as dl:
        pg.get_by_role("button", name="Add to my calendar").click()
    assert dl.value.suggested_filename == "kalpa-gate-2027-cs-study-reminder.ics"
    f = tmp_path / "r.ics"; dl.value.save_as(f)
    ev = parse_ics(f.read_bytes().decode("utf-8"))
    assert ev[0]["DTSTART"] == "20261204T063000" and ev[0]["RRULE"] == "FREQ=DAILY;UNTIL=20270206T235959"
    assert ("TRIGGER", "PT0M") in ev[0]["alarms"] and ev[1]["DTSTART;VALUE=DATE"] == "20270206"
    try:
        import icalendar                                                       # full parser when it is installed
        cal = icalendar.Calendar.from_ical(f.read_bytes())
        assert len([c for c in cal.walk("VEVENT")]) == 2
    except ImportError:
        pass
    assert not [u for u in reqs if not u.startswith("blob:") and "/gate-2027-cs/" not in u], reqs   # nothing sent anywhere
    pg.reload(); pg.get_by_role("button", name="More").click()
    expect(pg.get_by_label("Reminder time")).to_have_value("06:30")           # remembered
    pg.get_by_label("Reminder time").fill("")
    pg.get_by_role("button", name="Add to my calendar").click()
    expect(pg.get_by_text("Pick a time like 07:00.")).to_be_visible()
    ctx.close()


def test_contact_mail_link_in_more_and_help(site, browser):
    _, url = site
    email = build.contact()["email"]
    if not email:
        pytest.skip("no support email in manual/contact.json yet")
    ctx, pg = phone(browser)
    start(pg, url)
    pg.get_by_role("button", name="More").click()
    expect(pg.locator(f'a[href="mailto:{email}"]')).to_have_count(1)
    pg.get_by_role("button", name="How to use this app").click()
    expect(pg.locator(f'.man a[href="mailto:{email}"]').last).to_be_visible()
    expect(pg.locator(".man")).to_contain_text("Telegram channel: coming soon.")
    assert "[support contact]" not in pg.locator(".man").inner_text() and "[channel link]" not in pg.locator(".man").inner_text()
    ctx.close()


def test_toast_hides_on_tab_change_and_timer_stacks(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url, "tgpsc-group-2")
    pg.locator(".task").first.click()
    expect(pg.locator("#toast")).to_be_visible()
    pg.locator(".tab").nth(1).click()
    expect(pg.locator("#toast")).to_be_hidden()
    pg.locator(".tab").nth(0).click()
    pg.locator(".timer .btn").click()
    assert pg.locator(".timer .tb").bounding_box()["width"] >= 250             # long Telugu topic gets the full width
    no_sideways(pg)
    ctx.close()


def test_one_date_label_when_mocks_share_a_day(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.add_init_script("""localStorage.setItem('kalpa-tracker:gate-2027-cs:v2', JSON.stringify({v:2,exam:'gate-2027-cs',lang:'en',theme:'system',welcomed:true,
      start:'2026-12-01',topics:{},days:[],mocks:[{id:'a1',at:1,date:'2026-12-03',name:'A',got:40,total:100},{id:'a2',at:2,date:'2026-12-03',name:'B',got:50,total:100}],tm:{},mins:{},timer:null}))""")
    pg.goto(url + "gate-2027-cs/"); pg.get_by_role("button", name="Mock tests").click()
    expect(pg.locator(".chart text.ax").filter(has_text="2026")).to_have_count(1)
    ctx.close()


# ---------------------------------------------------------------- kit v3 (4 Dec 2026): topic guide, mistake notebook, exam guide, mock target
G2 = "tgpsc-group-2"


def start_en(pg, url, exam=G2):
    pg.goto(url + exam + "/")
    pg.get_by_role("button", name="English", exact=True).click()             # TS kits open in Telugu; these tests read English
    for _ in range(4):
        pg.locator(".welcome .btn.primary").click()
    expect(pg.locator(".welcome")).to_have_count(0)


def test_v3_data_in_every_kit(site):
    out, _ = site
    for f in out.glob("*/kit.json"):
        k = json.loads(f.read_text(encoding="utf-8"))
        assert isinstance(k["papers"], list) and isinstance(k["guide"], list) and set(k["res"]) == {"papers", "channels", "read"}, f
        for r in k["res"]["papers"] + k["res"]["channels"] + k["res"]["read"]:
            assert r["u"].startswith("https://") and r["t"], (f, r)
    g = json.loads((out / G2 / "kit.json").read_text(encoding="utf-8"))
    assert [p["m"] for p in g["papers"]] == [150, 150, 150, 150] and g["target"] == 63 and len(g["guide"]) >= 5
    assert all(s["m"] == 50 for s in g["subjects"] if s["p"] > 0) and g["subjects"][0]["p"] == 0 and g["subjects"][0]["m"] == 150   # Paper I has no sections: the whole paper, 150 marks
    assert all(it["en"] and it["te"] for sec in g["guide"] for it in sec["items"]), "every guide line needs English and Telugu"
    assert not re.search(r"interview 75|guarantee|100%", json.dumps(g["guide"]), re.I)


def test_topic_guide_then_mistake_comes_back_until_learnt(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start_en(pg, url)
    pg.locator(".how").first.click()
    d = pg.locator("#dlg[open]")
    expect(d).to_contain_text("This paper: 150 marks"); expect(d).to_contain_text("How to study this topic")
    expect(d).to_contain_text("This topic in one sitting")
    expect(d).to_contain_text("Try 3 real TGPSC Group 2 questions on this topic first.")                              # worded for this exam
    expect(d.get_by_text("This paper: 150 marks")).to_be_in_viewport()       # opens at the top, not scrolled to the buttons
    hrefs = [a.get_attribute("href") for a in d.locator("a").all()]
    assert hrefs[0].startswith("https://www.youtube.com/results?search_query=") and "TGPSC" in hrefs[0] and len(hrefs) >= 3
    assert all(h.startswith("https://") for h in hrefs)
    assert all(a.get_attribute("rel") == "noopener noreferrer" and a.get_attribute("target") == "_blank" for a in d.locator("a").all())
    d.get_by_role("button", name="Add a mistake").click()
    d.get_by_role("button", name="Save").click()
    expect(d.locator(".err").first).to_have_text("Please type this.")       # nothing saved when empty
    pg.fill("#f-q", "<img src=x onerror=window.pwn=1> Year of Mulki agitation? " + "😀" * 400); pg.fill("#f-a", "1952")
    d.get_by_role("button", name="Save").click()
    expect(pg.locator("#toast")).to_contain_text("It comes back tomorrow")
    expect(pg.get_by_role("heading", name="Retry your mistakes")).to_have_count(0)     # not due on the day you add it
    pg.get_by_role("button", name="Mock tests", exact=True).click()
    expect(pg.locator(".mis-row")).to_contain_text("<img src=x onerror=window.pwn=1>")  # printed as text
    assert pg.locator(".mis-row img").count() == 0 and pg.evaluate("window.pwn") is None
    expect(pg.locator(".mis-row")).to_contain_text("Next retry: 5 Dec 2026"); no_sideways(pg)
    for day, nxt in (("2026-12-05", "8 Dec 2026"), ("2026-12-08", "15 Dec 2026"), ("2026-12-15", None)):
        pg.clock.set_fixed_time(day + "T09:00:00"); pg.reload()
        pg.locator("nav button").nth(0).click()                               # a reload now stays on the screen you were on; retries live on Today
        card = pg.locator(".mis").first
        expect(pg.get_by_role("heading", name="Retry your mistakes")).to_be_visible()
        expect(card.locator(".ans")).to_be_hidden()                          # answer hidden until you try
        card.get_by_role("button", name="Show the right answer").click()
        expect(card).to_contain_text("1952"); no_sideways(pg)
        card.get_by_role("button", name="I got it right").click()
        expect(pg.locator(".mis")).to_have_count(0)
        pg.get_by_role("button", name="Mock tests", exact=True).click()
        expect(pg.locator(".mis-row")).to_contain_text("Next retry: " + nxt if nxt else "Learnt")
    expect(pg.get_by_text("0 to learn · 1 learnt")).to_be_visible()
    pg.locator(".mis-row .icon-btn").click(); expect(pg.locator(".mis-row")).to_have_count(0)
    pg.locator("#toast button").click(); expect(pg.locator(".mis-row")).to_have_count(1)   # undo delete
    assert not pg.errors
    ctx.close()


def test_wrong_retry_comes_back_tomorrow(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start_en(pg, url)
    pg.get_by_role("button", name="Add a mistake").click()
    pg.fill("#f-q", "Q"); pg.fill("#f-a", "A"); pg.locator("#dlg .btn.primary").click()
    pg.clock.set_fixed_time("2026-12-05T09:00:00"); pg.reload()
    pg.locator(".mis .btn").first.click(); pg.get_by_role("button", name="I got it wrong").click()
    expect(pg.locator("#toast")).to_contain_text("come back tomorrow"); expect(pg.locator(".mis")).to_have_count(0)
    pg.clock.set_fixed_time("2026-12-06T09:00:00"); pg.reload()
    expect(pg.locator(".mis")).to_contain_text("Retry 1 of 3")
    ctx.close()


def test_mock_target_paper_and_weakest_paper(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start_en(pg, url)
    pg.get_by_role("button", name="Mock tests", exact=True).click()
    expect(pg.locator(".target").first).to_have_text("Your target: 63% or more in every paper.")
    for paper, got in (("0", "88"), ("1", "101")):
        pg.get_by_role("button", name="Add a mock test").click()
        pg.select_option("#f-paper", paper); pg.fill("#f-got", got); pg.fill("#f-total", "150"); pg.locator("#dlg .btn.primary").click()
    rows = pg.locator(".stack > .mock")
    expect(rows.nth(0)).to_contain_text("On target"); expect(rows.nth(0)).to_contain_text("Paper II")
    expect(rows.nth(1)).to_contain_text("Below target"); expect(rows.nth(1).locator(".pc")).to_have_class(re.compile("miss"))
    expect(pg.locator(".target").nth(1)).to_contain_text("Your weakest paper so far: Paper I: General Studies & General Abilities (average 59%)")
    assert pg.locator(".chart .tgt").count() == 1; no_sideways(pg)
    pg.reload(); pg.get_by_role("button", name="Mock tests", exact=True).click()
    expect(pg.locator(".stack > .mock")).to_have_count(2); expect(pg.locator(".stack > .mock").first).to_contain_text("Paper II")   # paper survives a reload
    ctx.close()
    ctx, pg = phone(browser); start(pg, url)                                 # a kit with no target: no promise shown, no paper picker
    pg.get_by_role("button", name="Mock tests", exact=True).click()
    assert pg.locator(".target").count() == 0
    pg.get_by_role("button", name="Add a mock test").click(); assert pg.locator("#f-paper").count() == 0
    ctx.close()


def test_know_your_exam_checked_facts_te_en_and_fallback(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    pg.goto(url + G2 + "/")
    for _ in range(4):
        pg.locator(".welcome .btn.primary").click()
    pg.locator(".know").click()                                             # Telugu first
    expect(pg.locator("#app")).to_contain_text("ఇంటర్వ్యూ లేదు"); expect(pg.locator("#app")).to_contain_text("తెలంగాణ SCERT")
    no_sideways(pg)
    ctx.close()
    ctx, pg = phone(browser); start_en(pg, url)
    pg.locator(".know").click()
    for words in ("No interview", "5,51,855 applied", "our working target, not a TGPSC number", "Facts checked on 4 Dec 2026", "Free study material", "YouTube: T-SAT Network"):
        expect(pg.locator("#app")).to_contain_text(words)
    assert all(a.get_attribute("href").startswith("https://") for a in pg.locator("#app a").all())
    pg.get_by_role("button", name="Today").first.click(); expect(pg.locator(".know")).to_be_visible()
    pg.get_by_role("button", name="Progress", exact=True).click()
    expect(pg.locator("h3.paper").first).to_contain_text("150 marks"); expect(pg.locator(".subj").nth(5)).to_contain_text("50 marks")
    ctx.close()
    ctx, pg = phone(browser); start(pg, url, "ssc-chsl")                     # a kit with no written guide yet shows its pattern, not an empty page
    pg.locator(".know").click()
    expect(pg.get_by_role("heading", name="Exam pattern")).to_be_visible(); expect(pg.get_by_role("link", name="Official site")).to_be_visible()
    ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_tap_sweep_v3_screens(site, browser, scheme):
    _, url = site
    bad = []
    ctx, pg = phone(browser, scheme)
    pg.goto(url + G2 + "/")                                                 # Telugu: the longest words
    for _ in range(4):
        pg.locator(".welcome .btn.primary").click()
    bad += [f"today: {x}" for x in TAP.sweep(pg)]
    pg.locator(".how").first.click()
    bad += [f"topic guide: {x}" for x in TAP.sweep(InDialog(pg))]
    pg.locator("#dlg .btn.primary").click()
    pg.fill("#f-q", "క" * 300); pg.fill("#f-a", "జ" * 300)
    bad += [f"mistake form: {x}" for x in TAP.sweep(InDialog(pg))]
    pg.locator("#dlg .btn.primary").click()
    pg.clock.set_fixed_time("2026-12-05T09:00:00"); pg.reload()
    pg.locator(".mis .btn").first.click()
    bad += [f"retry card: {x}" for x in TAP.sweep(pg)]; no_sideways(pg)
    pg.locator(".know").click()
    bad += [f"exam guide: {x}" for x in TAP.sweep(pg)]; no_sideways(pg)
    pg.locator("nav button").nth(0).click(); pg.locator(".tip .btn").click()
    bad += [f"methods: {x}" for x in TAP.sweep(pg)]; no_sideways(pg)
    pg.locator("nav button").nth(2).click()
    bad += [f"mocks + notebook: {x}" for x in TAP.sweep(pg)]; no_sideways(pg)
    pg.locator("nav button").nth(1).click()
    bad += [f"progress: {x}" for x in TAP.sweep(pg)]; no_sideways(pg)
    assert not pg.errors
    ctx.close()
    assert not bad, "\n".join(bad)


def test_memory_note_per_topic_and_daily_method(site, browser):
    out, url = site
    k = json.loads((out / G2 / "kit.json").read_text(encoding="utf-8"))
    assert all(t.get("mem", {}).get("en") and t["mem"].get("te") for t in k["topics"]), "every Group 2 topic needs a memory note in English and Telugu"
    assert not re.search(r"guarantee|100%|sure shot", json.dumps([t["mem"] for t in k["topics"]]), re.I)
    ctx, pg = phone(browser)
    start_en(pg, url)
    tip1 = pg.locator(".tip p").inner_text(); assert len(tip1) > 40
    pg.locator(".how").first.click()
    box = pg.locator("#dlg[open] .mem")
    expect(box).to_contain_text("How to remember it"); expect(box).to_be_in_viewport(); no_sideways(pg)
    pg.keyboard.press("Escape")
    pg.clock.set_fixed_time("2026-12-05T09:00:00"); pg.reload()
    assert pg.locator(".tip p").inner_text() != tip1                          # a new tip each day
    ctx.close()
    ctx, pg = phone(browser); pg.goto(url + G2 + "/")                         # Telugu first: note and tip in Telugu
    for _ in range(4):
        pg.locator(".welcome .btn.primary").click()
    assert re.search(r"[ఀ-౿]", pg.locator(".tip p").inner_text())
    pg.locator(".how").first.click()
    assert re.search(r"[ఀ-౿]", pg.locator("#dlg[open] .mem p").inner_text()); no_sideways(pg)
    ctx.close()
    ctx, pg = phone(browser); start(pg, url, "upsc-cse")                     # a kit with no notes yet: no empty box
    pg.locator(".how").first.click(); assert pg.locator("#dlg[open] .mem").count() == 0
    ctx.close()


def test_methods_are_worded_for_each_exam(site, browser):
    out, url = site
    x = {e: json.loads((out / e / "kit.json").read_text(encoding="utf-8"))["x"] for e in (G2, "ibps-po", "ctet", "tslprb-constable", "rrb-group-d", "ap-tet")}
    assert x["ibps-po"] == {"omr": False, "cbt": True, "neg": 1} and x["ctet"]["neg"] == 0 and x["tslprb-constable"]["omr"]
    assert x[G2] == {"omr": False, "cbt": False, "neg": -1} and x["tslprb-constable"]["neg"] == -1      # not stated or stated for one stage only: say nothing
    silent = {"omr": False, "cbt": False, "neg": -1}                     # kits not yet rebuilt from the official document give no rule-based advice
    assert x["rrb-group-d"] == silent and x["ap-tet"] == silent
    L = json.loads((HERE / "web/labels.json").read_text(encoding="utf-8"))
    for lang in L:
        text = " ".join(v for k, v in L[lang].items() if re.match(r"m\d+_|meth_|mis_[ch]", k))
        assert not re.search(r"guarantee|100%|sure shot|topper|rank", text, re.I), lang
    ctx, pg = phone(browser)
    start_en(pg, url)
    card = pg.locator(".tip"); expect(card).to_contain_text("Today's method")
    card.get_by_role("button", name="See all 10 methods").click()
    expect(pg.locator("h2")).to_have_text("10 study methods")
    expect(pg.locator(".tip")).to_have_count(10)
    body = pg.locator("#app").inner_text()
    assert "TGPSC Group 2" in body and "1, 3, 7, 21 days" in body and "{" not in body
    assert "costs marks" not in body and "leave no question blank" not in body and "OMR sheet" not in body
    assert "2.38 to 0.38" in body and "not exams" in body and "not a promise of marks" in body
    no_sideways(pg)
    pg.locator(".btn.back").click(); expect(pg.locator(".tip")).to_have_count(1)
    assert not pg.errors; ctx.close()
    for exam, yes, no in (("ibps-po", ["On the computer", "costs marks"], ["OMR sheet", "leave no question blank"]),
                          ("ctet", ["leave no question blank"], ["costs marks"]),
                          ("tslprb-constable", ["On the OMR sheet"], ["On the computer", "costs marks", "leave no question blank"]),
                          ("rrb-group-d", [], ["OMR sheet", "On the computer", "costs marks", "leave no question blank"])):
        ctx, pg = phone(browser); start_en(pg, url, exam) if exam.startswith("ts") else start(pg, url, exam)
        pg.locator(".tip .btn").click(); body = pg.locator("#app").inner_text()
        assert all(y in body for y in yes) and not any(n in body for n in no), exam
        ctx.close()


def test_mistake_reason_is_kept_and_summed_up(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start_en(pg, url)
    for i in range(3):
        pg.get_by_role("button", name="Add a mistake").first.click()
        pg.fill("#f-q", f"Q{i}"); pg.fill("#f-a", "A"); pg.select_option("#f-cause", "3" if i else "1")
        pg.locator("#dlg .btn.primary").click()
    pg.locator("nav button").nth(2).click()
    box = pg.locator(".cause")
    expect(box).to_contain_text("Most common reason so far: I misread the question (2 of 3).")
    expect(box).to_contain_text("Read the last line of the question twice")
    expect(pg.locator(".mis-row").first).to_contain_text("I misread the question")
    pg.reload(); pg.locator("nav button").nth(2).click(); expect(pg.locator(".cause")).to_be_visible(); no_sideways(pg)
    assert not pg.errors; ctx.close()


def test_paper_with_either_or_sections_shows_its_own_total(site):
    out, _ = site                                   # TG TET Paper II: 90 common + option (a) 60 or option (b) 60 = 150, not 210
    k = json.loads((out / "tg-tet" / "kit.json").read_text(encoding="utf-8"))
    assert [p["m"] for p in k["papers"]] == [150, 150] and k["x"] == {"omr": False, "cbt": True, "neg": 0}
    for exam in ("ibps-po", "ibps-clerk"):                       # "Online exam … a wrong answer costs one fourth" in the official pattern line
        assert json.loads((out / exam / "kit.json").read_text(encoding="utf-8"))["x"] == {"omr": False, "cbt": True, "neg": 1}, exam


def test_reload_stays_on_the_same_screen_and_back_goes_one_screen_back(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start_en(pg, url)
    tabs = pg.locator("nav button")
    for i, name in ((1, "progress"), (2, "mocks"), (3, "more")):
        tabs.nth(i).click(); assert pg.url.endswith("#" + name), pg.url
        pg.reload(); expect(pg.locator("nav button").nth(i)).to_have_attribute("aria-current", "page"); assert pg.url.endswith("#" + name)
    pg.locator("nav button").nth(0).click(); assert "#" not in pg.url
    pg.locator(".tip .btn").click(); assert pg.url.endswith("#methods")
    pg.reload(); expect(pg.locator("h2")).to_have_text("10 study methods")
    pg.go_back(); expect(pg.locator(".tip")).to_have_count(1); assert "#" not in pg.url              # Back: methods -> Today, still inside the app
    pg.go_forward(); expect(pg.locator("h2")).to_have_text("10 study methods")
    pg.locator(".btn.back").click(); pg.locator(".know").click(); pg.reload(); assert pg.url.endswith("#guide"); expect(pg.locator(".btn.back")).to_be_visible()
    pg.goto(url + G2 + "/#nope"); expect(pg.locator("nav button").nth(0)).to_have_attribute("aria-current", "page")   # unknown name: Today, no error
    pg.goto(url + G2 + "/#%3Cimg%20src=x%3E"); expect(pg.locator("nav button").nth(0)).to_have_attribute("aria-current", "page")
    assert not pg.errors; ctx.close()
    ctx, pg = phone(browser)                                  # first visit with a deep link: the welcome still comes first, then the asked screen
    pg.goto(url + G2 + "/#mocks"); expect(pg.locator(".welcome")).to_be_visible(); expect(pg.locator("nav button")).to_have_count(0)
    ctx.close()


def set_date(pg, date):
    pg.get_by_role("button", name="Add my exam date").click()
    pg.locator("#dlg").get_by_label("My exam date").fill(date); pg.get_by_role("button", name="Save date").click()
    expect(pg.locator("#dlg")).not_to_be_visible()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_plan_gives_a_topic_more_days_when_there_is_time(site, browser, scheme):
    _, url = site
    ctx, pg = phone(browser, scheme)
    start(pg, url, "upsc-cse")
    pg.get_by_role("button", name="Progress").click()                          # no date: load pace, honest finish date, ask for a date
    card = pg.locator(".card.plan")
    expect(card).to_contain_text("Your plan"); expect(card).to_contain_text("2 new topics a day, plus revisions")
    expect(card).to_contain_text("expect about 8 short revisions a day")
    expect(card).to_contain_text("first round of every topic ends around 25 Jan 2027")   # 105 topics, 2 a day, from 4 Dec
    expect(card).to_contain_text("Your exam date is not out yet"); no_sideways(pg)
    pg.locator("nav button").nth(0).click(); set_date(pg, "2027-04-03")         # 120 days: 106 study days x 2 for 105 topics = 2 days each
    first = pg.locator(".task").first
    expect(first).to_contain_text("Day 1 of 2 · Try first, then learn"); name = first.locator(".tn").inner_text()
    expect(pg.locator(".coach")).to_have_text("Topics today: 2. Small steps, every day.")
    first.click(); pg.wait_for_timeout(350)
    expect(pg.locator(".task.done")).to_have_count(1); expect(pg.locator(".task")).to_have_count(2)   # not replaced by a third topic
    pg.clock.set_fixed_time("2026-12-05T09:00:00"); pg.reload()
    first = pg.locator(".task").first
    expect(first).to_contain_text("Day 2 of 2 · Solve real exam questions"); expect(first.locator(".tn")).to_have_text(name)
    pg.locator(".how").first.click(); d = pg.locator("#dlg[open]")              # the help sheet shows both days, today marked
    expect(d).to_contain_text("Your 2 days with this topic"); expect(d.locator(".days li")).to_have_count(2)
    expect(d.locator(".days li.now")).to_contain_text("Day 2 · Solve real exam questions"); expect(d.locator(".days li.now .now-tag")).to_have_text("Today")
    expect(d.locator(".days li.now")).to_contain_text("Solve 10 to 20 past UPSC Civil Services (IAS/IPS) questions on this topic.")
    expect(d).to_contain_text("Spreading them over these days is our own plan, not a research result.")
    assert pg.evaluate("document.querySelector('#dlg').scrollWidth") <= 391
    pg.get_by_role("button", name="Close").click()
    expect(pg.locator(".task", has_text="Revise")).to_have_count(0)             # no revision while the topic is still open
    first.click(); pg.wait_for_timeout(350)
    pg.clock.set_fixed_time("2026-12-06T09:00:00"); pg.reload()
    expect(pg.locator(".task").first).to_contain_text("Revise · round 1 of 4"); expect(pg.locator(".task .tn").first).to_have_text(name)
    expect(pg.locator(".coach")).to_contain_text("Short revisions: 1. Old ones first, then the new.")
    pg.locator(".how").first.click(); d = pg.locator("#dlg[open]")              # a studied topic: how to revise it
    expect(d).to_contain_text("Revision: old before new"); expect(d).to_contain_text("say the 5 points from memory")
    pg.get_by_role("button", name="Close").click()
    other = pg.locator(".trow", has_text="Day 1 of 2").first                    # finished a topic sooner: one tap in its help sheet
    oname = other.locator(".tn").inner_text(); other.locator(".how").click()
    btn = pg.get_by_role("button", name="I have finished this topic")
    expect(pg.locator("#dlg")).to_contain_text("The plan gives this topic 2 days."); box = btn.bounding_box()
    assert box["height"] >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= 390
    btn.click(); expect(pg.locator("#dlg")).not_to_be_visible()
    expect(pg.locator(".task.done", has_text=oname)).to_have_count(1)
    pg.get_by_role("button", name="Progress").click()
    expect(pg.locator(".card.plan")).to_contain_text("each new topic gets 2 days. You work on 2 topics a day")
    expect(pg.locator(".card.plan")).to_contain_text("The days after that are for revision, mock tests and your mistakes list.")
    no_sideways(pg); assert not pg.errors
    ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_plan_says_plainly_when_the_days_are_too_few_and_long_lines_come_in_portions(site, browser, scheme):
    _, url = site
    ctx, pg = phone(browser, scheme)
    start_en(pg, url, "ts-dsc-sa")
    kit = json.loads(pg.evaluate("fetch('kit.json').then(r=>r.text())"))
    parts = [t for t in kit["topics"] if t.get("part")]
    assert len(kit["topics"]) > 500 and len(parts) > 300 and max(len(t["en"]) for t in parts) <= 240
    set_date(pg, "2026-12-14")                                                  # 10 days for 591 topics: 100 fit, 491 cannot
    warn = pg.locator("p.stretch", has_text="Not enough days")
    expect(warn).to_contain_text(f"even at 10 topics a day, about {len(kit['topics']) - 100} topics will not fit before 14 Dec 2026")
    expect(pg.locator(".task")).to_have_count(10); no_sideways(pg)
    pg.get_by_role("button", name="Progress").click()
    card = pg.locator(".card.plan")
    expect(card).to_contain_text("at least 10 new topics a day"); expect(card).to_contain_text("more revisions than a day can hold")
    expect(card).not_to_contain_text("ends around")                              # no finish date is promised when it cannot fit
    sub = next(i for i, x in enumerate(kit["subjects"]) if any(t["sub"] == i and t.get("part") for t in kit["topics"]))
    det = pg.locator("details.subj").nth(sub); det.locator("summary").click()
    p0 = next(t for t in kit["topics"] if t["sub"] == sub and t.get("part"))
    expect(det.locator(".pt").first).to_have_text(f"{p0['head']} · portion 1 of {p0['part'][1]}"); no_sideways(pg)
    assert not pg.errors
    ctx.close()


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_my_papers_only_the_papers_i_take_are_in_the_plan(site, browser, scheme):
    _, url = site
    ctx, pg = phone(browser, scheme)
    start_en(pg, url, "ts-dsc-sa")                                             # 7 papers: the common parts + six subjects; a candidate takes one subject
    kit = json.loads(pg.evaluate("fetch('kit.json').then(r=>r.text())"))
    per = [sum(1 for t in kit["topics"] if kit["subjects"][t["sub"]]["p"] == i) for i in range(len(kit["papers"]))]
    assert kit["pick"] and len(kit["papers"]) == 7
    expect(pg.locator(".card.papers-ask")).to_contain_text("This kit covers 7 papers")
    pg.get_by_role("button", name="Choose my papers").click()
    boxes = pg.locator("#dlg input[id^='pk-']")
    expect(boxes).to_have_count(7)
    for row in pg.locator("#dlg label.pk").all():                              # every row is a full-size tap target inside the screen
        b = row.bounding_box(); assert b["height"] >= 44 and b["x"] >= 0 and b["x"] + b["width"] <= 390, b
    for i in range(7):
        boxes.nth(i).uncheck()
    pg.get_by_role("button", name="Save my papers").click()
    expect(pg.locator("#dlg")).to_contain_text("Keep at least one paper ticked.")   # nothing ticked: refused, dialog stays
    boxes.nth(0).check(); boxes.nth(1).check()                                  # common parts + Mathematics
    pg.get_by_role("button", name="Save my papers").click(); expect(pg.locator("#dlg")).not_to_be_visible()
    expect(pg.locator(".card.papers-ask")).to_have_count(0)
    pg.get_by_role("button", name="Progress").click()
    expect(pg.locator(".overall")).to_contain_text(f"of {per[0] + per[1]} topics")
    expect(pg.get_by_role("button", name="My papers: 2 of 7")).to_be_visible()
    expect(pg.locator("h3.paper.off")).to_have_count(5); expect(pg.locator("h3.paper.off").first).to_contain_text("Not in your plan")
    expect(pg.locator(".card.plan")).to_contain_text("ends around"); no_sideways(pg)
    pg.reload(); expect(pg.locator(".overall")).to_contain_text(f"of {per[0] + per[1]} topics")   # the choice is saved
    pg.locator("nav button").nth(3).click(); pg.get_by_role("button", name="My papers: 2 of 7").click()
    pg.locator("#dlg input[id^='pk-']").nth(2).check(); pg.get_by_role("button", name="Save my papers").click()
    pg.locator("nav button").nth(1).click(); expect(pg.locator(".overall")).to_contain_text(f"of {per[0] + per[1] + per[2]} topics")   # ticked again: back in the plan
    assert not pg.errors; ctx.close()
    ctx, pg = phone(browser, scheme)
    start_en(pg, url, "tg-tet")                                                # Paper II: Mathematics and Science OR Social Studies
    kit = json.loads(pg.evaluate("fetch('kit.json').then(r=>r.text())"))
    soc = next(i for i, x in enumerate(kit["subjects"]) if "Social" in x["en"] and x["p"] == 1)
    n_soc = sum(1 for t in kit["topics"] if t["sub"] == soc)
    expect(pg.locator(".card.papers-ask li")).to_have_text(["Paper I (Classes I to V)", "Paper II (Classes VI to VIII)"])   # both papers named up front
    pg.get_by_role("button", name="Choose my papers").click()
    pg.locator(f"#pks-{soc}").uncheck(); pg.get_by_role("button", name="Save my papers").click()
    pg.get_by_role("button", name="Progress").click()
    expect(pg.locator(".overall")).to_contain_text(f"of {len(kit['topics']) - n_soc} topics")
    expect(pg.locator(".subj-off")).to_contain_text("Not in your plan"); no_sideways(pg)
    assert not pg.errors; ctx.close()
    ctx, pg = phone(browser, scheme)
    start(pg, url)                                                             # GATE: one paper, nothing to choose
    expect(pg.locator(".card.papers-ask")).to_have_count(0)
    pg.locator("nav button").nth(3).click(); expect(pg.get_by_role("button", name=re.compile("My papers"))).to_have_count(0)
    ctx.close()


def test_every_kit_opens_in_three_languages_with_its_full_name_and_no_errors(site, browser):
    """Production sweep, slim: all 28 kits, the language rotating, Today + the first topic sheet at 390 px.
    (The full sweep of every screen x language was run by hand on 5 Dec 2026: 864 checks, 0 problems.)"""
    out, url = site
    kits = sorted(p.name for p in out.iterdir() if (p / "kit.json").exists()); assert len(kits) == 28
    clip = """() => [...document.querySelectorAll('body *')].filter(e => e.offsetParent && [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())
      && getComputedStyle(e).overflow !== 'visible' && e.scrollWidth > e.clientWidth + 1).map(e => (e.className || e.tagName) + ': ' + e.textContent.trim().slice(0, 40))"""
    bad = []
    for i, kid in enumerate(kits):
        lang = ("en", "te", "hi")[i % 3]
        ctx, pg = phone(browser, "dark" if i % 2 else "light")
        st = {"v": 2, "exam": kid, "lang": lang, "theme": "system", "welcomed": True, "start": "2026-11-20", "topics": {}, "days": [], "mocks": [], "tm": {}, "mins": {}, "timer": None}
        pg.add_init_script("localStorage.setItem('kalpa-tracker:%s:v2', JSON.stringify(%s))" % (kid, json.dumps(st)))
        pg.goto(url + kid + "/"); expect(pg.locator(".screen")).to_be_visible()
        name = json.loads((out / kid / "kit.json").read_text(encoding="utf-8"))["short"]
        h1 = pg.locator("h1")
        expect(h1).to_have_count(1); expect(h1).to_have_text(name)                 # one page heading: the exam's full name
        assert h1.evaluate("e => e.scrollHeight <= e.clientHeight + 1"), f"{kid}: name cut off in the header"
        bad += [f"{kid}/{lang}: clipped {x}" for x in pg.evaluate(clip)]
        if pg.evaluate("document.scrollingElement.scrollWidth") > 391: bad.append(f"{kid}/{lang}: scrolls sideways")
        if pg.locator(".how").count():
            pg.locator(".how").first.click(); expect(pg.locator("#dlg[open] .days li").first).to_be_visible()
            if pg.evaluate("document.querySelector('#dlg').scrollWidth") > 391: bad.append(f"{kid}/{lang}: topic sheet wider than the screen")
        bad += [f"{kid}/{lang}: {e}" for e in pg.errors]
        ctx.close()
    assert not bad, "\n".join(bad)


def test_keyboard_only_tick_keeps_your_place_and_the_sheet_gives_focus_back(site, browser):
    _, url = site
    ctx, pg = phone(browser)
    start(pg, url)
    first = pg.locator(".task").first; first.focus(); key = first.get_attribute("data-fk")
    pg.keyboard.press("Enter"); pg.wait_for_timeout(400)
    expect(pg.locator(".task.done")).to_have_count(1)
    assert pg.evaluate("document.activeElement.getAttribute('data-fk')") == key       # the redraw did not throw the focus away
    pg.keyboard.press("Tab"); assert pg.evaluate("document.activeElement.classList.contains('how')")
    pg.keyboard.press("Enter"); expect(pg.locator("#dlg[open]")).to_be_visible()
    assert pg.evaluate("document.querySelector('#dlg').contains(document.activeElement)")
    pg.keyboard.press("Escape"); expect(pg.locator("#dlg[open]")).to_have_count(0)
    assert pg.evaluate("document.activeElement.classList.contains('how')")              # back where the student was
    assert not pg.errors; ctx.close()


def live_file(out, kid, **change):
    f = out / kid / "live.json"; d = json.loads(f.read_text(encoding="utf-8")); d.update(change)
    f.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_live_update_new_official_date_reaches_a_student_who_already_has_the_app(site, browser, scheme):
    out, url = site
    kid = "tgpsc-group-4"; keep = (out / kid / "live.json").read_text(encoding="utf-8")
    try:
        ctx, pg = phone(browser, scheme)
        start_en(pg, url, kid)                                                  # first open: app and server agree, nothing to show
        expect(pg.locator(".card.live")).to_have_count(0)
        expect(pg.locator(".hero")).to_contain_text("Exam date not announced yet")
        live_file(out, kid, rev="feedc0de01", dates=[{"date": "2027-03-14", "event": "Exam day", "source": "https://websitenew.tgpsc.gov.in/notifications", "exam": True},
                                                     {"date": "2027-03-01", "event": "Hall ticket", "source": "https://websitenew.tgpsc.gov.in/notifications", "exam": False}])
        pg.locator("nav button").nth(3).click()
        expect(pg.locator(".live-status")).to_contain_text("Checked for official updates: 4 Dec 2026")
        pg.get_by_role("button", name="Check for updates now").click()           # the student asks; no reload, no reinstall
        pg.locator("nav button").nth(0).click()
        card = pg.locator(".card.live")
        expect(card).to_contain_text("New from the official site"); expect(card).to_contain_text("14 Mar 2027"); expect(card).to_contain_text("Hall ticket")
        link = card.locator("a").first
        assert link.get_attribute("href").startswith("https://websitenew.tgpsc.gov.in/") and link.get_attribute("rel") == "noopener noreferrer"
        expect(pg.locator(".hero")).to_contain_text("100"); expect(pg.locator(".hero")).to_contain_text("days to the exam")   # countdown and plan use it at once
        for b in card.locator("button, a").all():
            box = b.bounding_box(); assert round(box["height"], 2) >= 44 and box["x"] >= 0 and box["x"] + box["width"] <= 390   # CI Chromium gave 43.99997 px: float noise, not a short target
        no_sideways(pg)
        ctx.set_offline(True); pg.reload()                                      # offline next morning: the news and the date are still there
        expect(pg.locator(".card.live")).to_contain_text("14 Mar 2027"); expect(pg.locator(".hero")).to_contain_text("days to the exam")
        pg.get_by_role("button", name="Got it").click(); expect(pg.locator(".card.live")).to_have_count(0)
        pg.reload(); expect(pg.locator(".card.live")).to_have_count(0); expect(pg.locator(".hero")).to_contain_text("days to the exam")   # dismissed, date stays
        pg.locator("nav button").nth(3).click(); expect(pg.locator(".live-status")).to_contain_text("You are offline. The app works as usual.")
        pg.get_by_role("button", name="Check for updates now").click(); expect(pg.locator("#toast")).to_contain_text("You are offline")
        assert not pg.errors; ctx.close()
        ctx, pg = phone(browser, scheme)                                        # own date + official date: the student chooses; a changed syllabus offers a refresh
        start_en(pg, url, kid)                                                  # a new student gets the official date straight away
        expect(pg.locator(".hero")).to_contain_text("days to the exam")
        pg.get_by_role("button", name="Got it").click()
        pg.locator("nav button").nth(3).click(); set_date(pg, "2027-05-01")
        live_file(out, kid, rev="feedc0de02", trev="0000000001")
        pg.locator("nav button").nth(3).click(); pg.get_by_role("button", name="Check for updates now").click(); pg.locator("nav button").nth(0).click()
        card = pg.locator(".card.live")
        expect(card).to_contain_text("You set your own date (1 May 2027)"); expect(card).to_contain_text("The syllabus list was also updated")
        expect(card.get_by_role("button", name="Refresh the app")).to_be_visible()
        card.get_by_role("button", name="Use the official date").click()
        expect(pg.locator(".hero")).to_contain_text("14 Mar 2027")
        assert not pg.errors; ctx.close()
    finally:
        (out / kid / "live.json").write_text(keep, encoding="utf-8")


def test_live_update_hostile_or_broken_file_changes_nothing(site, browser):
    out, url = site
    kid = "tgpsc-group-4"; keep = (out / kid / "live.json").read_text(encoding="utf-8")
    try:
        ctx, pg = phone(browser)
        start_en(pg, url, kid)
        evil = [{"date": "2027-03-14", "event": "<img src=x onerror=window.pwned=1>", "source": "javascript:window.pwned=1", "exam": True}]
        for body in ('{"v":1', "[]", json.dumps({"v": 1, "id": "other-exam", "rev": "aaaaaa", "trev": "bbbbbb", "checked": "2026-12-05", "dates": []}),
                     json.dumps({"v": 1, "id": kid, "rev": "feedc0de03", "trev": "bbbbbb", "checked": "2026-12-05", "dates": evil}), "x" * 700000):
            (out / kid / "live.json").write_text(body, encoding="utf-8")
            pg.locator("nav button").nth(3).click(); pg.get_by_role("button", name="Check for updates now").click()
            expect(pg.locator("#toast")).to_contain_text("Could not check just now")
            pg.locator("nav button").nth(0).click()
            expect(pg.locator(".card.live")).to_have_count(0); expect(pg.locator(".hero")).to_contain_text("Exam date not announced yet")
        good_but_scripty = [{"date": "2027-03-14", "event": "<b>Exam</b> day & more", "source": "https://websitenew.tgpsc.gov.in/n", "exam": True}]
        (out / kid / "live.json").write_text(json.dumps({"v": 1, "id": kid, "rev": "feedc0de04", "trev": json.loads(keep)["trev"], "checked": "2026-12-05", "dates": good_but_scripty}), encoding="utf-8")
        pg.locator("nav button").nth(3).click(); pg.get_by_role("button", name="Check for updates now").click(); pg.locator("nav button").nth(0).click()
        expect(pg.locator(".card.live")).to_contain_text("<b>Exam</b> day & more")       # shown as text, never run as markup
        assert pg.evaluate("window.pwned") is None and pg.locator(".card.live b b").count() == 0 and not pg.errors
        ctx.close()
    finally:
        (out / kid / "live.json").write_text(keep, encoding="utf-8")


def test_group3_and_ssc_cgl_carry_the_exam_guide_links_and_notes(site, browser):
    """Content pass, 5 Dec 2026: Group 3 is at the Group 2 standard; SSC CGL has its guide, links and a note on every portion."""
    out, url = site
    g3 = json.loads((out / "tgpsc-group-3" / "kit.json").read_text(encoding="utf-8")); cgl = json.loads((out / "ssc-cgl" / "kit.json").read_text(encoding="utf-8"))
    assert all(t.get("mem", {}).get("en") and t["mem"].get("te") for t in g3["topics"]) and len(g3["topics"]) == 46       # every official item has notes, both languages
    assert g3["target"] == 67 and g3["guide_checked"] == "2026-12-05" and len(g3["res"]["papers"]) == 2 and len(g3["res"]["read"]) == 5
    assert len(cgl["res"]["channels"]) == 8 and len(cgl["res"]["papers"]) == 2 and cgl["target"] == 0                    # no target without numbers to base it on
    assert len(cgl["topics"]) == 126 and all(t.get("mem", {}).get("en") and t["mem"].get("te") for t in cgl["topics"])    # a split line carries its note on every portion
    two = [t for t in cgl["topics"] if t.get("part")]; assert len(two) == 17 and two[0]["mem"] == two[1]["mem"]
    for kit in (g3, cgl):
        lines = [it for sec in kit["guide"] for it in sec["items"]]
        assert len(lines) >= 15 and all(it["en"] and it["te"] for it in lines) and all(sec["en"] and sec["te"] for sec in kit["guide"])
        assert not re.search(r"guarantee|100%|sure shot", json.dumps(kit["guide"]), re.I)
    ctx, pg = phone(browser)
    start_en(pg, url, "tgpsc-group-3")
    pg.locator(".how").first.click(); expect(pg.locator("#dlg[open] .mem")).to_be_visible(); pg.keyboard.press("Escape")
    pg.get_by_role("button", name=re.compile("Know your exam")).click()
    body = pg.locator("main")
    for fact in ("Total: 450 marks", "1,370 were selected", "Aim for 300 out of 450", "No. 29/2022"):
        expect(body).to_contain_text(fact)
    no_sideways(pg); ctx.close()
    ctx, pg = phone(browser)
    start_en(pg, url, "ssc-cgl")
    pg.locator(".how").first.click(); note = pg.locator("#dlg[open] .mem p"); expect(note).to_be_visible()
    assert len(note.inner_text()) > 60 and note.evaluate("e => e.scrollWidth <= e.clientWidth + 1"); pg.keyboard.press("Escape")
    pg.get_by_role("button", name=re.compile("Know your exam")).click()
    for fact in ("Each subject has its own 15-minute timer", "Each wrong answer costs 0.50 marks", "30% for unreserved", "30 September to 28 October 2026"):
        expect(pg.locator("main")).to_contain_text(fact)
    no_sideways(pg); assert not pg.errors; ctx.close()
    gate = json.loads((out / "gate-2027-cs" / "kit.json").read_text(encoding="utf-8"))      # a YAML-only kit carries its guide, links and notes too
    assert len(gate["guide"]) == 5 and len(gate["res"]["papers"]) == 4 and len(gate["res"]["read"]) == 4 and gate["target"] == 0
    assert len(gate["topics"]) == 71 and all(t.get("mem", {}).get("en") for t in gate["topics"])
    ctx, pg = phone(browser, "dark")
    start(pg, url)
    pg.locator(".how").first.click(); expect(pg.locator("#dlg[open] .mem p")).to_be_visible()
    expect(pg.locator("#dlg[open]")).to_contain_text("real GATE CS questions"); pg.keyboard.press("Escape")   # past papers: no year in "real ... questions"
    pg.get_by_role("button", name=re.compile("Know your exam")).click()
    for fact in ("3 hours, 65 questions, 100 marks", "loses 1/3 mark", "30 for General", "does not guarantee admission"):
        expect(pg.locator("main")).to_contain_text(fact)
    no_sideways(pg); assert not pg.errors; ctx.close()


def test_tgpsc_group1_and_group4_are_complete(site, browser):
    """6 Dec 2026: every TGPSC kit has a note on every portion, an exam guide and links; Group 4 topics are in Telugu too."""
    out, url = site
    kits = {k: json.loads((out / k / "kit.json").read_text(encoding="utf-8")) for k in ("tgpsc-group-1", "tgpsc-group-2", "tgpsc-group-3", "tgpsc-group-4")}
    for k, kit in kits.items():
        assert all(t.get("mem", {}).get("en") and t["mem"].get("te") for t in kit["topics"]), k
        assert len(kit["guide"]) >= 5 and len(kit["res"]["channels"]) == 5 and len(kit["res"]["read"]) >= 5, k
    g1, g4 = kits["tgpsc-group-1"], kits["tgpsc-group-4"]
    assert len(g1["topics"]) == 102 and all(t.get("te") and "part" not in t for t in g1["topics"]) and len(g4["topics"]) == 16 and all(t.get("te") and "part" not in t for t in g4["topics"]) and g1["target"] == g4["target"] == 0
    ctx, pg = phone(browser); pg.goto(url + "tgpsc-group-4/")                 # Telugu first
    for _ in range(4):
        pg.locator(".welcome .btn.primary").click()
    pg.locator(".how").first.click()
    dlg = pg.locator("#dlg[open]"); assert re.search(r"[ఀ-౿]", dlg.locator("h2, h3").first.inner_text()) and re.search(r"[ఀ-౿]", dlg.locator(".mem p").inner_text())
    no_sideways(pg); ctx.close()
    for exam, facts in (("tgpsc-group-4", ("Total: 300 marks", "7,62,872", "about 93 people", "No. 19/2022")),
                        ("tgpsc-group-1", ("900 marks", "qualifying paper", "563 posts", "5 February 2026"))):
        ctx, pg = phone(browser, "dark"); start_en(pg, url, exam)
        pg.locator(".how").first.click(); expect(pg.locator("#dlg[open] .mem p")).to_be_visible(); pg.keyboard.press("Escape")
        pg.get_by_role("button", name=re.compile("Know your exam")).click()
        for fact in facts:
            expect(pg.locator("main")).to_contain_text(fact)
        no_sideways(pg); assert not pg.errors; ctx.close()


def test_practice_paper_group4(site, browser):
    """6 Dec 2026: TGPSC Group 4 has a 150-question practice paper. Start, answer, leave, come back, submit, see the
    score per topic and the right answers with reasons; the score lands in the mock test list. Light and dark, 390 px."""
    out, url = site
    kit = json.loads((out / "tgpsc-group-4" / "kit.json").read_text(encoding="utf-8"))
    assert kit["tests"] == [{"id": "p2-1", "file": "test-p2-1.json", "n": 150, "minutes": 150, "title": kit["tests"][0]["title"]}]
    assert "'test-p2-1.json'" in (out / "tgpsc-group-4" / "sw.js").read_text(encoding="utf-8")   # kept for offline use
    g2_kit = json.loads((out / "tgpsc-group-2" / "kit.json").read_text(encoding="utf-8"))
    assert g2_kit["tests"] == [{"id": "p4-1", "file": "test-p4-1.json", "n": 15, "minutes": 20, "title": g2_kit["tests"][0]["title"]}]
    assert "tests" not in json.loads((out / "ssc-cgl" / "kit.json").read_text(encoding="utf-8"))
    for scheme in ("light", "dark"):
        ctx, pg = phone(browser, scheme); start_en(pg, url, "tgpsc-group-4")
        pg.get_by_role("button", name="Mock tests").click()
        pg.get_by_role("button", name="Start the paper").click()
        expect(pg.locator(".topt")).to_have_count(4); expect(pg.locator(".tclock")).to_have_text("150:00")
        pg.locator(".topt").nth(0).click(); expect(pg.locator(".topt").nth(0)).to_have_attribute("aria-checked", "true")
        pg.get_by_role("button", name="Next").click(); expect(pg.locator(".tq")).not_to_have_text("")
        pg.get_by_role("button", name="All questions").click(); expect(pg.locator(".tcell")).to_have_count(150)
        pg.locator(".tcell").nth(60).click(); expect(pg.locator(".tpass")).to_be_visible()         # comprehension shows its passage
        pg.locator(".topt").nth(2).click()
        pg.get_by_role("button", name="Save and leave").click()
        expect(pg.get_by_role("button", name=re.compile(r"Continue \(2 answered\)"))).to_be_visible()
        pg.reload(); pg.get_by_role("button", name=re.compile("Continue")).click()
        expect(pg.locator(".topt[aria-checked=true]")).to_have_count(1)                          # back on question 61, answer kept
        pg.get_by_role("button", name="Submit").click(); pg.locator("#dlg .btn.primary").click()
        expect(pg.locator(".tres")).to_contain_text("/ 150")
        expect(pg.locator(".trow")).to_have_count(5)
        expect(pg.locator(".trev").first).to_contain_text("Why")
        pg.get_by_role("button", name="All", exact=True).click(); expect(pg.locator(".trev")).to_have_count(150)
        no_sideways(pg)
        small = pg.evaluate("""() => [...document.querySelectorAll('button,summary')].filter(e => { const r = e.getBoundingClientRect(); return r.width && (r.height < 43.5 || r.width < 43.5); }).length""")
        assert small == 0
        pg.get_by_role("button", name="Back to mock tests").click()
        expect(pg.locator(".mock")).to_have_count(1)
        assert not pg.errors; ctx.close()


def test_fresh_start_getting_started_and_subject_badge(site, browser, tmp_path):
    """Planner upgrades (22 Dec 2026): choose the start day (today, next Monday, the 1st of next month), a "Getting started"
    card that ticks only true steps, and an earned badge on a finished subject that goes away when a topic is unticked."""
    _, url = site
    for scheme in ("light", "dark"):
        ctx, pg = phone(browser, scheme)
        pg.goto(url + "gate-2027-cs/")
        for _ in range(3):
            pg.locator(".welcome .btn.primary").click()
        starts = pg.locator(".starts button")                                     # pinned clock: Friday 4 Dec 2026
        expect(starts).to_have_count(3)
        expect(starts.nth(0)).to_contain_text("4 Dec"); expect(starts.nth(0)).to_have_attribute("aria-pressed", "true")   # today stays the default
        expect(starts.nth(1)).to_contain_text("Next Monday"); expect(starts.nth(1)).to_contain_text("7 Dec")
        expect(starts.nth(2)).to_contain_text("The 1st of next month"); expect(starts.nth(2)).to_contain_text("1 Jan")
        starts.nth(1).click()
        expect(pg.locator(".starts button").nth(1)).to_have_attribute("aria-pressed", "true")
        expect(pg.locator(".welcome")).to_contain_text("Your plan starts on")
        no_sideways(pg)
        pg.get_by_role("button", name="Start studying").click()
        expect(pg.locator("#app")).to_contain_text("Fresh start on"); expect(pg.locator(".task")).to_have_count(0)
        gs = pg.locator(".gs")
        expect(gs).to_contain_text("2 of 4 done"); expect(gs.locator("li.ok")).to_have_count(2)
        expect(gs).to_contain_text("Kit unlocked"); expect(gs).to_contain_text("Syllabus loaded (")
        bad = [x for x in TAP.sweep(pg)]; assert not bad, bad; no_sideways(pg)
        pg.get_by_role("button", name="More").click()                             # the calendar starts on the chosen day
        expect(pg.locator("#app")).to_contain_text("Reminders start on")
        with pg.expect_download() as dl:
            pg.get_by_role("button", name="Add to my calendar").click()
        f = tmp_path / f"r-{scheme}.ics"; dl.value.save_as(f)
        assert parse_ics(f.read_bytes().decode("utf-8"))[0]["DTSTART"] == "20261207T070000"
        pg.get_by_role("button", name="Today", exact=True).click()
        expect(gs).to_contain_text("3 of 4 done")
        pg.get_by_role("button", name="Start today instead").click()
        expect(pg.locator(".task")).to_have_count(2)
        pg.locator(".task").first.click(); pg.wait_for_timeout(400)
        expect(pg.locator(".gs")).to_have_count(0)                                 # every step done: the card goes
        pg.get_by_role("button", name="Progress", exact=True).click()             # the badge: earned, then taken back
        pg.locator(".subj summary").first.click()
        sels = pg.locator(".subj").first.locator("select")
        expect(sels.first).to_be_visible()                                      # topics are added on the toggle event
        for i in range(sels.count()):
            sels.nth(i).select_option("2")
        b = pg.locator(".subj").first.locator(".badge")
        expect(b).to_have_count(1); expect(b).to_contain_text("Subject complete")
        assert "subject complete" in b.get_attribute("aria-label")
        sels.nth(0).select_option("0")
        expect(b).to_have_count(0)
        assert not pg.errors, pg.errors
        ctx.close()
    ctx, pg = phone(browser); start(pg, url)                                       # closing the card keeps it closed
    pg.get_by_role("button", name="Hide getting started").click()
    expect(pg.locator(".gs")).to_have_count(0); pg.reload(); expect(pg.locator(".gs")).to_have_count(0)
    ctx.close()
    ctx, pg = phone(browser); start(pg, url)                                       # Telugu words for the new parts
    pg.get_by_role("button", name="More").click(); pg.get_by_role("button", name="తెలుగు").click()
    expect(pg.locator(".starts")).to_contain_text("వచ్చే సోమవారం")
    pg.locator("nav button").first.click(); expect(pg.locator(".gs")).to_contain_text("మొదలుపెట్టడం")
    ctx.close()
