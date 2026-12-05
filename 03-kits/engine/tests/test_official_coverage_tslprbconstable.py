"""Telangana Police Constable (Civil): the kit's topics are the official syllabus items, one for one.

Source: research/official/tslprb-constable-official-2026.txt (TSLPRB Notification Rc No. 189 / Rect. / Rect.2 / 2026 dated
29 July 2026: para 16 scheme, Annexure II and Annexure III; downloaded 5 Dec 2026 from the link on www.tgprb.in; the PDF's
sha256 is in that file's header). The notification gives no marks split between subjects, so each test is one section.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tslprb-constable-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/tslprb-constable.json").read_text(encoding="utf-8"))
FLAT = " ".join(OFFICIAL.split())
SKIP = {"a", "the", "of", "and", "to", "will", "be"}
PWT_ANNEX = OFFICIAL[OFFICIAL.index("ANNEXURE - II\n"):OFFICIAL.index("ANNEXURE - III\n")]
FWE_ANNEX = OFFICIAL[OFFICIAL.index("ANNEXURE - III\n"):]


def _words(s):
    return {w for w in re.sub(r"[^a-z]+", " ", s.lower()).split() if w not in SKIP}


def _official_items(annexure):
    items = []; open_item = False
    for line in annexure.splitlines():
        m = re.match(r"\s*\d\.\s+(.+?)\s*$", line)
        if m:
            items.append(m.group(1)); open_item = True
        elif open_item and line.strip() and not line.strip().startswith("*"):
            items[-1] += " " + line.strip()                      # an item that runs on to a second line
        else:
            open_item = False
    return items


def _between(start, end):
    return FLAT[FLAT.index(start):FLAT.index(end)]


def test_official_text_is_the_2026_constable_notification():
    head = OFFICIAL.split("\n\n")[0]
    assert "Rc No. 189 / Rect. / Rect.2 / 2026 dated 29th July 2026" in head and re.search(r"PDF sha256: [0-9a-f]{64}\n", head)
    assert "URL: " + SHEET["sources"][-1] + "\n" in head and "Downloaded 2026-12-05" in head
    assert "Rc No. 189 / Rect. / Rect-2 / 2026 dated 29th July 2026 Page 25 of 57" in FLAT          # the PDF's own page footer
    assert "SYLLABUS FOR PRELIMINARY WRITTEN TEST (INTERMEDIATE STANDARD) (OBJECTIVE TYPE) (200 QUESTIONS)" in FLAT
    assert "SYLLABUS FOR FINALWRITTEN EXAMINATION (INTERMEDIATE STANDARD) (OBJECTIVE TYPE) (200 QUESTIONS)" in FLAT


def test_topics_are_the_official_items_one_for_one():
    for paper, annexure, count in zip(SHEET["papers"], (PWT_ANNEX, FWE_ANNEX), (8, 9)):
        official = _official_items(annexure); kit = [t for s in paper["sections"] for t in s["topics"]]
        assert len(official) == count and len(kit) == count, (paper["name"], official, kit)
        for o, k in zip(official, kit):
            assert _words(o) <= _words(k), (o, k)                    # every official word is in the topic
            assert _words(k) <= _words(annexure), (k, _words(k) - _words(annexure))   # and the topic adds nothing from outside the annexure
    assert any("personality test" in t.lower() for t in SHEET["papers"][1]["sections"][0]["topics"])
    assert not any("personality" in t.lower() for t in SHEET["papers"][0]["sections"][0]["topics"])    # FWE only


def test_papers_and_marks_match_the_scheme():
    assert [p["name"] for p in SHEET["papers"]] == ["Preliminary Written Test (PWT)", "Final Written Examination (FWE)"]
    assert all(p["name"] in FLAT for p in SHEET["papers"])
    assert "Preliminary Written Test in one paper (three hours duration) for 200 marks (200 Questions)" in FLAT
    assert "Final Written Examination for 1(one) paper of 3 (three) hours duration" in FLAT
    assert "Post Code Nos. 21, 26, 27 and 28 200 Post Code Nos. 22, 23 and 25 100" in FLAT            # Civil is Post Code 21
    assert [len(p["sections"]) for p in SHEET["papers"]] == [1, 1]                                    # no subject-wise split is notified
    assert [(s["questions"], s["marks"]) for p in SHEET["papers"] for s in p["sections"]] == [(200, 200), (200, 200)]


def test_pattern_says_only_what_the_notification_states():
    p = SHEET["pattern"]
    pwt = _between("A) Preliminary Written Test (PWT)", "B) Sequence of Physical Efficiency Test")
    fwe = _between("C) Final Written Examination (FWE)", "E) Final Selection")
    # negative marking: stated once, for the PWT only, as 20% of the question's marks
    assert FLAT.split("Text below is pdftotext")[1].count("negative") == 1
    assert "In all other cases, 20% of full marks shall be awarded as negative mark for that question." in pwt and "negative" not in fwe
    assert "loses 20% of that question's marks" in p and "only for the PWT and none for the FWE" in p
    assert not re.search(r"no negative|0\.\d|1/4|1/3|per wrong", p, re.I)
    # mode: OMR in both tests, nothing about computers
    assert "OMR answer sheet" in pwt and "OMR answer sheet" in fwe and p.count("OMR") == 2
    assert not re.search(r"computer|CBT|online", p, re.I) and not re.search(r"computer based|CBT|online (test|exam)", FLAT, re.I)
    # every percentage in the pattern is in the PWT notes; no made-up subject split
    assert set(re.findall(r"\d+%", p)) == {"20%", "30%", "25%"} and all(x in pwt for x in ("30% for OCs including EWS", "25% for BCs", "20% for SCs / STs"))
    assert not re.search(r"\b(100|50|150)\b", p) and "General Studies" not in p
    assert "PMT / PET" in p and "PMT / PET" in FLAT


def test_sources_are_official_and_checked_today():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://www.tgprb.in" and len(SHEET["sources"]) >= 3
    assert all(re.match(r"https://(www|doc)\.tgprb\.in(/|$)", u) for u in SHEET["sources"]) and SHEET["checked"] == "2026-12-05"
