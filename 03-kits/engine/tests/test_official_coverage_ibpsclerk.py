"""IBPS Clerk (now Customer Service Associate): the kit holds the official tests of the CRP CSA-XVI notification and nothing else.

Source: research/official/ibps-clerk-official-2026.txt = IBPS Notification "CRP CSA -XVI" (Vacancies of 2027-28), dated
01.08.2026, downloaded 5 Dec 2026 from ibps.in (the PDF's sha256 is in that file's header). It is the latest CSA/Clerk
process listed on ibps.in on that day.
The notification gives the NAMES of the tests only: there is no topic-level syllabus. So the kit's topics are the official
test names, the two parts of "General/ Financial Awareness", and the four skills the Local Language Proficiency Test clause
names (reading, writing, speaking, understanding), one for one.
Coaching-site topic lists (puzzles, syllogism, cloze test, static GK, computer basics...) are not official and must not come back.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ibps-clerk-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ibps-clerk.json").read_text(encoding="utf-8"))
HEADER, BODY = OFFICIAL.split("=====", 1)
FLAT = " ".join(BODY.split())
PRELIM = BODY[BODY.index("a. Preliminary Examination (Objective Test)"):BODY.index("b. Main Examination (Objective Test)")]
MAIN = BODY[BODY.index("b. Main Examination (Objective Test)"):BODY.index("Any change in the structure")]
PAPERS = {p["name"]: p["sections"] for p in SHEET["papers"]}
LLPT = "Local Language Proficiency Test (LLPT)"
# words of the two tables that are column headings or page furniture, not test names
TABLE_WORDS = set("a b sr no name of tests medium examination questions maximum marks time allotted for each test separately timed "
                  "total minutes not by sequence candidates have to qualify in the three securing cut off be decided ibps adequate number "
                  "category as depending upon requirements will shortlisted online main preliminary objective".split())
COACHING = ["puzzle", "seating", "syllogism", "inequality", "blood relation", "coding", "ranking", "cloze", "error spotting",
            "para jumble", "simplification", "number series", "quadratic", "percentage", "profit", "data interpretation",
            "static gk", "current affairs", "banking awareness", "computer", "vocabulary", "grammar"]


def _words(s):
    return set(re.sub(r"[^a-z]+", " ", s.lower()).split())


def _rows(table):
    """(first line of the test name, questions, marks, minutes) for every numbered row of an official table."""
    rows = re.findall(r"^\s*\d\s+([A-Za-z][A-Za-z/ ]*?)\s{2,}(?:English|\*)\s+(\d+)\s+(\d+)\s+(\d+) minutes\s*$", table, re.M)
    return [(n.strip(), int(q), int(m), int(t)) for n, q, m, t in rows]


def _topics():
    return [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]


def test_official_text_is_the_csa_xvi_notification():
    assert "CRP CSA -XVI" in FLAT and "(Vacancies of 2027-28)" in FLAT and "Date: 01.08.2026" in FLAT
    assert "RECRUITMENT OF CUSTOMER SERVICE ASSOCIATES (CSA)" in FLAT
    assert "https://www.ibps.in/wp-content/uploads/Notification_CRP_CSA_XVI-Final.pdf" in HEADER
    assert "1c10773a0e692e0bfd7e0565724420ed4d05756420a88eb5805c684876c0f084" in HEADER and "Downloaded: 2026-12-05" in HEADER
    assert "Total 100 100 60 minutes" in FLAT and "Total 160 200 125 minutes" in FLAT


def test_the_notification_has_no_topic_level_syllabus():
    # the reason the kit cannot list topics inside a test: the official text names the tests and stops there
    assert "syllabus" not in BODY.lower() and "NO topic-level syllabus" in HEADER
    assert not [w for w in COACHING if w in BODY.lower()]


def test_sections_are_the_official_tests_with_official_questions_and_marks():
    assert list(PAPERS) == ["Preliminary Examination (Objective Test)", "Main Examination (Objective Test)", LLPT]
    for table, paper, count in ((PRELIM, "Preliminary Examination (Objective Test)", 3), (MAIN, "Main Examination (Objective Test)", 4)):
        rows = _rows(table)
        assert len(rows) == count == len(PAPERS[paper]), rows
        for (first, q, m, _), s in zip(rows, PAPERS[paper]):
            assert s["name"].startswith(first) and (s["questions"], s["marks"]) == (q, m), (first, q, m, s["name"])
        kit = set().union(*(_words(s["name"]) for s in PAPERS[paper]))
        assert _words(table) - TABLE_WORDS == kit, (_words(table) - TABLE_WORDS - kit, kit - _words(table))
    assert [r[3] for r in _rows(PRELIM)] == [20, 20, 20] and [r[3] for r in _rows(MAIN)] == [20, 35, 35, 35]


def test_marks_and_questions_add_up_to_the_official_totals():
    pre, main = PAPERS["Preliminary Examination (Objective Test)"], PAPERS["Main Examination (Objective Test)"]
    assert (sum(s["questions"] for s in pre), sum(s["marks"] for s in pre)) == (100, 100)
    assert (sum(s["questions"] for s in main), sum(s["marks"] for s in main)) == (160, 200)
    assert "The total marks allotted for Online Main Examination are 200." in FLAT
    # the language test is "marks based and qualifying" but no marks or question count is stated, so the kit states none
    assert "will be marks based and qualifying in nature" in FLAT and not re.search(r"LLPT\)?[^.]*\b\d+ marks", FLAT)
    assert [(s["questions"], s["marks"]) for s in PAPERS[LLPT]] == [(None, None)]


def test_topics_are_the_official_items_one_for_one():
    aware = "General/ Financial Awareness"
    for p in ("Preliminary Examination (Objective Test)", "Main Examination (Objective Test)"):
        for s in PAPERS[p]:
            if s["name"] != aware:
                assert s["topics"] == [s["name"]], s                       # one official test = one topic, same words
    assert PAPERS["Main Examination (Objective Test)"][0]["topics"] == ["General Awareness", "Financial Awareness"]
    # the language test: the four skills, in the order the clause gives them
    clause = re.search(r"proficient in \(([a-z, ]+)\) the specified / opted local language of that State/UT", FLAT).group(1)
    skills = re.split(r", | and ", clause)
    assert skills == ["reading", "writing", "speaking", "understanding"]
    assert PAPERS[LLPT][0]["name"] == "Specified/ opted local language of the State/UT"
    assert PAPERS[LLPT][0]["topics"] == [f"{x.capitalize()} the local language" for x in skills]
    assert len(_topics()) == 12


def test_nothing_outside_the_official_text():
    official = _words(BODY)
    for t in _topics():
        assert _words(t) <= official, (t, _words(t) - official)
        assert not any(w in t.lower() for w in COACHING), t


def test_pattern_claims_only_what_the_notification_states():
    p = SHEET["pattern"]
    assert "one fourth or 0.25 of the marks assigned to that question will be deducted as penalty" in FLAT
    assert "one fourth (0.25) of that question's marks" in p and not re.search(r"[−-]\s?0\.25|per wrong", p)
    assert "which will be conducted online" in FLAT and p.startswith("Online exam") and not re.search(r"OMR|CBT|computer", p, re.I)
    assert "MARKS OBTAINED IN THE ONLINE MAIN EXAMINATION ONLY WILL BE CONSIDERED FOR FINAL MERIT LISTING" in FLAT
    assert "only Main marks count for the merit list" in p
    # no interview and no descriptive test anywhere in the scheme, so the pattern may say the notification lists no interview
    assert "interview" not in BODY.lower() and "descriptive" not in BODY.lower() and "lists no interview" in p
    assert "qualifying Local Language Proficiency Test" in p and "marks and format are not stated" in p
    assert "no topic-wise syllabus" in p
    for n in re.findall(r"\d[\d.:]*\d|\d", p):                                # every figure in the pattern is in the notification
        assert n in FLAT, n
    for claim in ("3 objective tests of 20 minutes each, 100 marks", "4 objective tests, 200 marks, 125 minutes"):
        assert claim in p, claim


def test_sources_are_official_and_dated():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://www.ibps.in" and len(SHEET["sources"]) >= 3
    assert all(u.startswith("https://www.ibps.in") for u in SHEET["sources"]) and SHEET["sources"][2] in HEADER and SHEET["sources"][1] in HEADER
    assert SHEET["checked"] == "2026-12-05" and SHEET["id"] == "ibps-clerk"
