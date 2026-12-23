"""Tests for the TG/AP job-alert bot (A525). Run: python3 -m pytest -q 03-kits/job-alerts/test_alerts.py"""
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import alerts as A  # noqa: E402

CFG = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
SRC = {s["id"]: s for s in CFG["sources"]}
TG = SRC["tgpsc"]
B64 = "UFJFU1NOT1RFLzA4R01TMjAyNi1XRUJOT1RFMjAyNjEyMjEyMDAyNTUucGRmYWNjZXNzdGltZT0yMDI3LTAxLTI0r95v17a0y2d8i13v"
NOW = datetime(2026, 12, 22, 9, 30, tzinfo=timezone.utc)

PAGE = """<html><body><nav><a href="/notifications">Notifications</a><a href="/">Home</a></nav>
<table>
<tr><td>Notification No.08/G/MS/2026 General Recruitment for Technical Posts - Web Note</td>
    <td><a href="/preview/{b64}">Click here</a></td></tr>
<tr><td><a href="https://websitenew.tgpsc.gov.in/files/Group-II-Notification-2026.pdf">Group-II Services Notification No. 09/2026</a></td></tr>
<tr><td><a href="https://fake-tgpsc-jobs.example.com/group1.pdf">Group-I Notification (mirror)</a></td></tr>
<tr><td><a href="http://websitenew.tgpsc.gov.in/files/old.pdf">Old notice over plain http</a></td></tr>
<tr><td><a href="javascript:void(0)">Notification popup</a></td></tr>
</table></body></html>""".replace("{b64}", B64)


def page_with(extra_row: str) -> str:
    return PAGE.replace("</table>", extra_row + "</table>")


def test_only_official_https_links_are_taken():
    found = A.candidates(TG, "https://websitenew.tgpsc.gov.in/notifications", PAGE)
    urls = [v["url"] for v in found.values()]
    assert any("Group-II-Notification-2026.pdf" in u for u in urls)
    assert not any("fake-tgpsc" in u for u in urls)          # look-alike host refused
    assert not any(u.startswith("http://") for u in urls)    # plain http refused
    assert not any("javascript" in u for u in urls)


def test_click_here_takes_the_row_title_and_tgpsc_key_ignores_access_time():
    found = A.candidates(TG, "https://websitenew.tgpsc.gov.in/notifications", PAGE)
    key = "websitenew.tgpsc.gov.in/preview:PRESSNOTE/08GMS2026-WEBNOTE20261221200255.pdf"
    assert key in found
    assert found[key]["title"].startswith("Notification No.08/G/MS/2026 General Recruitment")
    assert "Click here" not in found[key]["title"]


def test_first_run_seeds_and_posts_nothing():
    state = {}
    found = A.candidates(TG, TG["page"], PAGE)
    assert A.step(state, TG, found, "t1", check=lambda u: 200) == []
    assert state["tgpsc"]["seeded"] and len(state["tgpsc"]["seen"]) == len(found)


def test_a_new_notice_posts_only_when_seen_twice_and_the_link_answers():
    state, ok = {}, (lambda u: 200)
    A.step(state, TG, A.candidates(TG, TG["page"], PAGE), "t1", check=ok)
    new = page_with('<tr><td><a href="/files/Group-III-Notification-10-2026.pdf">Group-III Services Notification No. 10/2026</a></td></tr>')
    f2 = A.candidates(TG, TG["page"], new)
    assert A.step(state, TG, f2, "t2", check=ok) == []                  # first sighting: pending only
    assert len(state["tgpsc"]["pending"]) == 1
    ready = A.step(state, TG, A.candidates(TG, TG["page"], new), "t3", check=ok)
    assert [r["title"] for r in ready] == ["Group-III Services Notification No. 10/2026"]
    A.mark_posted(state, ready[0], "t3")
    assert A.step(state, TG, A.candidates(TG, TG["page"], new), "t4", check=ok) == []   # never twice


def test_a_notice_that_vanishes_before_confirmation_is_dropped():
    state, ok = {}, (lambda u: 200)
    A.step(state, TG, A.candidates(TG, TG["page"], PAGE), "t1", check=ok)
    new = page_with('<tr><td><a href="/files/Typo-Notice.pdf">Notification with a typo, removed later</a></td></tr>')
    A.step(state, TG, A.candidates(TG, TG["page"], new), "t2", check=ok)
    assert A.step(state, TG, A.candidates(TG, TG["page"], PAGE), "t3", check=ok) == []
    assert state["tgpsc"]["pending"] == {}


def test_a_dead_link_is_held_then_dropped_never_posted():
    state = {}
    A.step(state, TG, A.candidates(TG, TG["page"], PAGE), "t1", check=lambda u: 200)
    new = page_with('<tr><td><a href="/files/Broken-Notification.pdf">Recruitment notification with a broken link</a></td></tr>')
    posted = []
    for i in range(2, 2 + A.MAX_LINK_TRIES + 2):
        posted += A.step(state, TG, A.candidates(TG, TG["page"], new), f"t{i}", check=lambda u: 404)
    assert posted == []
    assert state["tgpsc"]["pending"] == {} and state["tgpsc"]["dropped"]


def test_an_unreadable_page_changes_nothing():
    state = {}
    A.step(state, TG, A.candidates(TG, TG["page"], PAGE), "t1", check=lambda u: 200)
    before = json.dumps(state["tgpsc"]["seen"], sort_keys=True)
    assert A.step(state, TG, None, "t2") == []
    assert json.dumps(state["tgpsc"]["seen"], sort_keys=True) == before and state["tgpsc"]["last_error"] == "t2"


def test_message_escapes_board_text_links_the_kit_and_fits_telegram():
    alert = {"key": "k", "source": "tgpsc", "url": "https://websitenew.tgpsc.gov.in/files/g2.pdf?a=1&b=2",
             "title": "Group-II <script>alert(1)</script> & more", "first": "t1"}
    text = A.message(alert, TG, CFG["kits"], NOW)
    assert "<script>" not in text and "&lt;script&gt;" in text
    assert 'href="https://websitenew.tgpsc.gov.in/files/g2.pdf?a=1&amp;b=2"' in text
    assert "TGPSC Group 2 notes" in text and "utm_source=telegram" in text
    assert "Always read the official notice" in text
    assert len(text) <= A.TELEGRAM_LIMIT
    tags = set(re.findall(r"</?([a-z]+)", text))
    assert tags <= {"b", "i", "a"}                       # only tags Telegram's HTML mode accepts


def test_kit_links_only_for_the_right_state():
    ap = SRC["appsc"]
    assert A.kit_for("APPSC Group-II Services notification", ap, CFG["kits"]) is None   # TG notes not sold as AP's
    assert A.kit_for("TGPSC Group-II Services notification", TG, CFG["kits"])["label"] == "TGPSC Group 2 notes"
    assert A.kit_for("Assistant Engineer notification", TG, CFG["kits"]) is None


def test_every_source_is_an_official_government_host():
    for s in CFG["sources"]:
        for h in s["allowed_hosts"]:
            assert h.endswith((".gov.in", "tgprb.in")), h
        for url in [s["page"], *s.get("also", [])]:
            assert url.startswith("https://") and A.urllib.parse.urlsplit(url).hostname in s["allowed_hosts"]


def test_run_reports_unreachable_sources_and_caps_posts():
    state = {}
    pages = {TG["page"]: PAGE}
    get = lambda url: (200, pages[url]) if url in pages else (403, "")
    ready, report = A.run(CFG, state, NOW, get=get, check=lambda u: 200)
    assert ready == [] and any("APPSC: NOT READ" in line for line in report)
    assert state["appsc"]["seeded"] is False                       # an unread source is not seeded


def test_preview_is_phone_sized_and_keeps_only_safe_tags():
    alert = {"key": "k", "source": "tgpsc", "url": "https://websitenew.tgpsc.gov.in/a.pdf", "title": "Group-II <b>x</b>", "first": "t"}
    page = A.preview_html([A.message(alert, TG, CFG["kits"], NOW)])
    assert 'name="viewport"' in page and "noindex" in page and "prefers-color-scheme:dark" in page
    assert "&lt;b&gt;x&lt;/b&gt;" in page and 'rel="noopener noreferrer"' in page
    assert "<script" not in page


TGPRB_PAGE = """<main><h2>Police Recruitment — 2026</h2>
<div><h3>SCT PC Civil and / or Equivalent</h3><ul>
<li><a href="https://doc.tgprb.in/PC+(Civil+et+al)+2026+Notification+dated+29-07-2026.pdf">↗ Notification</a></li>
<li><a href=" https://www.tgprb.in/SI_PC_2026/SI PWT Preliminary Key.pdf">↗ PWT Preliminary Key New</a></li></ul></div>
<aside><div>Latest News</div>
<a href="https://www.tgprb.in/SI_PC_2026/Press%20Note%20dated%2020-12-2026.pdf"><span>20 Dec 2026</span> Police Recruitment — Press Release</a>
<a href="https://www.tslprb.in/account/login?Length=7">.</a></aside></main>"""


def test_tgprb_rendered_page_titles_come_from_headings_and_links_are_quoted():
    src = SRC["tgprb"]
    found = A.candidates(src, src["page"], TGPRB_PAGE)
    titles = sorted(v["title"] for v in found.values())
    assert "SCT PC Civil and / or Equivalent: Notification" in titles
    assert "20 Dec 2026 Police Recruitment — Press Release" in titles
    urls = [v["url"] for v in found.values()]
    assert "https://www.tgprb.in/SI_PC_2026/SI%20PWT%20Preliminary%20Key.pdf" in urls      # spaces quoted, no stray space
    assert not any("tslprb.in/account" in u for u in urls)                                 # login link is not a notice


def test_render_sources_use_the_browser_reader():
    calls = []
    def render(url):
        calls.append(url)
        return 200, TGPRB_PAGE
    cfg = {"sources": [SRC["tgprb"]], "kits": []}
    A.run(cfg, {}, NOW, get=lambda u: (403, ""), check=lambda u: 200, render=render)
    assert calls == [SRC["tgprb"]["page"]]


def test_channel_defaults_to_existing_kalplabs_and_rejects_junk():
    assert A.channel_id({}) == "@Kalplabs"
    assert A.channel_id({"TG_JOBS_CHANNEL_ID": "  "}) == "@Kalplabs"
    assert A.channel_id({"TG_JOBS_CHANNEL_ID": "-1001234567890"}) == "-1001234567890"
    assert A.channel_id({"TG_JOBS_CHANNEL_ID": "@TGJobsAlerts"}) == "@TGJobsAlerts"
    assert A.channel_id({"TG_JOBS_CHANNEL_ID": "https://t.me/x"}) == "@Kalplabs"     # not an id: falls back


def test_go_needs_the_live_file_or_the_variable(tmp_path):
    assert not A.is_go({}, tmp_path)
    assert A.is_go({"JOBS_LIVE": "GO "}, tmp_path)
    (tmp_path / "LIVE").write_text("maybe\n", encoding="utf-8")
    assert not A.is_go({}, tmp_path)
    (tmp_path / "LIVE").write_text("go\n", encoding="utf-8")
    assert A.is_go({}, tmp_path)
    assert not (Path(A.__file__).parent / "LIVE").exists()    # the repo ships switched off until Akhil's go
