"""TGPSC Group-IV: the kit's topics are the official syllabus items, one for one.

Source: research/official/tgpsc-group4-scheme-syllabus-2022.txt (Annexure-III of TGPSC Notification 19/2022,
downloaded 5 Dec 2026 from websitenew.tgpsc.gov.in; the PDF's sha256 is in that file's header).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tgpsc-group4-scheme-syllabus-2022.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/tgpsc-group-4.json").read_text(encoding="utf-8"))
SKIP = {"a", "the", "with", "on", "of", "and", "to", "view", "improving", "improve", "analysis", "indian", "national"}


def _words(s):
    return {w for w in re.sub(r"[^a-z]+", " ", s.lower()).split() if w not in SKIP}


def _official_items():
    body = OFFICIAL[OFFICIAL.index("SYLLABUS", OFFICIAL.index("SCHEME OF EXAMINATION")):]
    return [m.group(1).strip() for m in re.finditer(r"^\s*\d{1,2}[.)]\s+(.+?)\s*$", body, re.M) if not m.group(1).strip().isdigit()]


def test_official_text_is_the_group4_annexure():
    flat = " ".join(OFFICIAL.split())
    assert "19/2022" in flat and "GROUP – IV SERVICES" in flat and "Total Marks 300" in flat
    assert "GENERAL STUDIES 150 150 150" in flat and "SECRETARIAL ABILITIES 150 150 150" in flat


def test_topics_are_the_official_items_one_for_one():
    official = _official_items(); kit = [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]
    assert len(official) == 16 and len(kit) == 16
    for o, k in zip(official, kit):
        assert _words(o) == _words(k), (o, k)


def test_papers_and_marks_match_the_scheme():
    assert [p["name"] for p in SHEET["papers"]] == ["Paper I: General Studies", "Paper II: Secretarial Abilities"]
    assert [sum(s["marks"] for s in p["sections"]) for p in SHEET["papers"]] == [150, 150]


def test_no_negative_marking_claim_the_notification_does_not_make():
    assert not re.search(r"0\.25|1/4|per wrong", SHEET["pattern"]) and "no rule on marks for wrong answers" in SHEET["pattern"]
