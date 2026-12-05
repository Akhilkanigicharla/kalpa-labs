"""IBPS PO: the kit holds the official tests of the CRP PO/MT-XVI notification and nothing else.

Source: research/official/ibps-po-official-2026.txt = IBPS Notification "CRP PO/MT -XVI" (Vacancies of 2027-28), dated
01.07.2026, downloaded 5 Dec 2026 from ibps.in (the PDF's sha256 is in that file's header). It is the latest PO/MT process
listed on ibps.in on that day.
The notification gives the NAMES of the tests only: there is no topic-level syllabus. So the kit's topics are the official
test names, the parts of the two test names that are joined by "/", and the Descriptive Paper footnote, one for one.
Coaching-site topic lists (puzzles, syllogism, cloze test, letter writing...) are not official and must not come back.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ibps-po-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ibps-po.json").read_text(encoding="utf-8"))
HEADER, BODY = OFFICIAL.split("=====", 1)
FLAT = " ".join(BODY.split())
PRELIM = BODY[BODY.index("a. Preliminary Examination (Objective Test)"):BODY.index("b. Main Examination (Objective and Descriptive)")]
MAIN = BODY[BODY.index("b. Main Examination (Objective and Descriptive)"):BODY.index("Any change in the structure")]
PAPERS = {p["name"]: p["sections"] for p in SHEET["papers"]}
# words of the two tables that are column headings, medium of exam or page furniture, not test names
TABLE_WORDS = set("a b sr no name of tests questions maximum maximu m marks medium exam time allotted for each test separately timed and "
                  "hindi total minutes not by sequence go to index candidates have qualify in the three securing minimum cut off decided ibps "
                  "adequate number category as depending upon requirements will be shortlisted online main preliminary examination objective "
                  "descriptive broadly etc".split())
COACHING = ["puzzle", "seating", "syllogism", "inequality", "blood relation", "coding", "cloze", "error spotting", "para jumble",
            "simplification", "number series", "quadratic", "percentage", "profit", "input-output", "data sufficiency", "probability",
            "caselet", "static gk", "letter writing", "vocabulary", "grammar", "last 6 months", "computer"]


def _words(s):
    return set(re.sub(r"[^a-z]+", " ", s.lower()).split())


def _rows(table):
    """(first line of the test name, questions, marks, minutes) for every numbered row of an official table."""
    rows = re.findall(r"^\s*\d\s+([A-Za-z][A-Za-z&/ ]*?)\s{2,}(\d+)\s+(\d+)\s+English.*?\s(\d+) minutes\s*$", table, re.M)
    return [(n.strip(), int(q), int(m), int(t)) for n, q, m, t in rows]


def _topics():
    return [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]


def test_official_text_is_the_po_mt_xvi_notification():
    assert "CRP PO/MT -XVI" in FLAT and "(Vacancies of 2027-28)" in FLAT and "Date: 01.07.2026" in FLAT
    assert "RECRUITMENT OF PROBATIONARY OFFICERS/MANAGEMENT TRAINEES" in FLAT
    assert "https://www.ibps.in/wp-content/uploads/Detailed-Notification_CRP-PO-XVI_Final_V1_30.06.2026.pdf" in HEADER
    assert "9379acfcad5750585ead182b5b0660fde89b324a8a2fa79dce9a9a9e69f73ebe" in HEADER and "Downloaded: 2026-12-05" in HEADER
    assert "Total 100 100 60 Minutes" in FLAT and "TOTAL 170 200 160 minutes" in FLAT


def test_the_notification_has_no_topic_level_syllabus():
    # the reason the kit cannot list topics inside a test: the official text names the tests and stops there
    assert "syllabus" not in BODY.lower() and "NO topic-level syllabus" in HEADER
    assert not [w for w in COACHING if w in BODY.lower()]


def test_sections_are_the_official_tests_with_official_questions_and_marks():
    assert list(PAPERS) == ["Preliminary Examination (Objective Test)", "Main Examination (Objective and Descriptive)", "Personality Test", "Interview"]
    for table, paper, count in ((PRELIM, "Preliminary Examination (Objective Test)", 3), (MAIN, "Main Examination (Objective and Descriptive)", 5)):
        rows = _rows(table)
        assert len(rows) == count == len(PAPERS[paper]), rows
        for (first, q, m, _), s in zip(rows, PAPERS[paper]):
            assert s["name"].startswith(first) and (s["questions"], s["marks"]) == (q, m), (first, q, m, s["name"])
        kit = set().union(*(_words(s["name"]) | _words(" ".join(s["topics"])) for s in PAPERS[paper]))   # Main: + footnote items
        assert _words(table) - TABLE_WORDS <= kit and kit <= _words(table), (_words(table) - TABLE_WORDS - kit, kit - _words(table))
    assert [r[3] for r in _rows(PRELIM)] == [20, 20, 20] and [r[3] for r in _rows(MAIN)] == [45, 35, 35, 45, 30]


def test_marks_and_questions_add_up_to_the_official_totals():
    pre, main = PAPERS["Preliminary Examination (Objective Test)"], PAPERS["Main Examination (Objective and Descriptive)"]
    assert (sum(s["questions"] for s in pre), sum(s["marks"] for s in pre)) == (100, 100)
    assert (sum(s["questions"] for s in main[:4]), sum(s["marks"] for s in main[:4])) == (170, 200)
    assert (main[4]["name"], main[4]["questions"], main[4]["marks"]) == ("Descriptive Paper (Essay and Comprehension)", 2, 25)
    assert "The total marks allotted for Interview are 100." in FLAT and PAPERS["Interview"][0]["marks"] == 100
    assert "The Personality Test will be non-qualifying in nature." in FLAT and PAPERS["Personality Test"][0]["marks"] is None


def test_topics_are_the_official_items_one_for_one():
    main = {s["name"]: s["topics"] for s in PAPERS["Main Examination (Objective and Descriptive)"]}
    aware = "General/ Economy/ Banking Awareness/ Digital/ Financial Awareness including RBI circulars"
    desc = "Descriptive Paper (Essay and Comprehension)"
    for p in SHEET["papers"]:
        for s in p["sections"]:
            if s["name"] not in (aware, desc):
                assert s["topics"] == [s["name"]], s                       # one official test = one topic, same words
    # the awareness test: one topic per part of its official name, no word added but none lost
    assert main[aware] == ["General Awareness", "Economy Awareness", "Banking Awareness", "Digital Awareness", "Financial Awareness", "RBI circulars"]
    assert set().union(*map(_words, main[aware])) == _words(aware) - {"including"}
    # the descriptive paper: Essay, Comprehension and the four items of the official footnote
    note = FLAT[FLAT.index("* May be broadly based on") + len("* May be broadly based on"):]
    items = [x.strip() for x in note[:note.index(" etc.")].split(",")]
    assert items == ["Economic and Social issues", "emerging trends in Banking and Technology", "Current events", "Ethics"]
    assert main[desc] == ["Essay", "Comprehension"] + [f"May be based on: {x}" for x in items]
    assert len(_topics()) == 20


def test_nothing_outside_the_official_text():
    official = _words(BODY)
    for t in _topics():
        assert _words(t) <= official, (t, _words(t) - official)
        assert not any(w in t.lower() for w in COACHING), t


def test_pattern_claims_only_what_the_notification_states():
    p = SHEET["pattern"]
    assert "one fourth or 0.25 of the marks assigned to that question will be deducted as penalty" in FLAT
    assert "one fourth (0.25) of that question's marks" in p and not re.search(r"[−-]\s?0\.25|per wrong", p)
    assert "penalty for wrong answers marked in the Objective Tests" in FLAT and "objective test" in p
    assert "which will be conducted online" in FLAT and p.startswith("Online exam") and not re.search(r"OMR|CBT|computer", p, re.I)
    assert "weightage (ratio) of Online Main Exam and interview will be 80:20" in FLAT and "80:20" in p
    assert "no topic-wise syllabus" in p
    for n in re.findall(r"\d[\d.:]*\d|\d", p):                                # every figure in the pattern is in the notification
        assert n in FLAT, n
    for claim in ("3 objective tests of 20 minutes each, 100 marks", "4 objective tests, 200 marks, 160 minutes",
                  "Descriptive Paper, 25 marks, 30 minutes", "Interview of 100 marks"):
        assert claim in p, claim
    assert "5 Descriptive 02 25 English 30 minutes" in FLAT


def test_sources_are_official_and_dated():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://www.ibps.in" and len(SHEET["sources"]) >= 3
    assert all(u.startswith("https://www.ibps.in") for u in SHEET["sources"]) and SHEET["sources"][2] in HEADER and SHEET["sources"][1] in HEADER
    assert SHEET["checked"] == "2026-12-05" and SHEET["id"] == "ibps-po"
