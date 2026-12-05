"""SBI PO: the kit holds the official tests of advertisement CRPD/PO/2026-27/09 and nothing else.

Source: research/official/sbi-po-official-2026.txt = State Bank of India detailed advertisement "RECRUITMENT OF PROBATIONARY
OFFICERS (ADVERTISEMENT NO: CRPD/PO/2026-27/09)", dated 18.06.2026, downloaded 5 Dec 2026 from sbi.bank.in (the PDF's sha256
is in that file's header). It is the newest Probationary Officers entry on SBI's "current openings" page on that day.
The advertisement gives the NAMES of the tests only: there is no topic-level syllabus. So the kit's topics are the official
test names, the three parts of the one test name joined by "/", and the three Descriptive Paper items, one for one.
Coaching-site topic lists (puzzles, syllogism, cloze test, letter writing, essay...) are not official and must not come back.
EXTRACTS 5 and 6 of the file (SBI's two "Acquaint Yourself" booklets) are only used to cross-check the advertisement.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/sbi-po-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/sbi-po.json").read_text(encoding="utf-8"))
HEADER, BODY = OFFICIAL.split("=====", 1)
ADV, BOOKLETS = BODY.split("===== EXTRACT 5", 1)            # ADV = EXTRACTS 1-4, the advertisement itself
FLAT, BOOKFLAT = " ".join(ADV.split()), " ".join(BOOKLETS.split())
PRELIM = ADV[ADV.index("Phase-I: Preliminary Examination:"):ADV.index("SELECTION CRITERIA FOR MAIN EXAMINATION")]
MAIN = ADV[ADV.index("PHASE-II: MAIN EXAMINATION:"):ADV.index("SELECTION CRITERIA FOR PHASE-III")]
DESC = MAIN[MAIN.index("(ii) Descriptive Paper"):MAIN.index("Grand Total")]
P1, P2, P3 = "Phase-I: Preliminary Examination", "Phase-II: Main Examination", "Phase-III: Psychometric Test, Group Exercise & Personal Interview"
AWARE, DESCRIPTIVE = "General Awareness / Economy/ Banking Knowledge", "Descriptive Paper: Communication Skills"
PAPERS = {p["name"]: p["sections"] for p in SHEET["papers"]}
COACHING = ["puzzle", "seating", "syllogism", "inequality", "blood relation", "coding", "cloze", "error spotting", "para jumble",
            "simplification", "number series", "quadratic", "percentage", "profit", "input-output", "data sufficiency", "probability",
            "caselet", "static gk", "letter writing", "essay", "vocabulary", "grammar", "current affairs", "rbi", "last 6 months"]


def _words(s):
    return set(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def _prelim_rows():
    """(test name, questions, minutes) for the numbered rows of the Phase-I table; it has no marks per test."""
    return [(n.strip(), int(q), int(t)) for n, q, t in re.findall(r"^\s*\d\.\s+([A-Za-z ]+?)\s{2,}(\d+)\s+(\d+) minutes\s*$", PRELIM, re.M)]


def _main_rows():
    """(test name, questions, marks, minutes) for Tests I to IV of the Phase-II objective table."""
    rows = re.findall(r"^\s*(?:I|II|III|IV)\s+([A-Za-z][A-Za-z&/ ]*?)\s{2,}(\d+)\s+(\d+)\s+(\d+) minutes\s*$", MAIN, re.M)
    return [(n.strip(), int(q), int(m), int(t)) for n, q, m, t in rows]


def _descriptive_items():
    """the three lines of the Descriptive Paper cell, without their bullet sign and the figures of the other columns"""
    lines = [re.split(r"\s{2,}", re.sub(r"^[^A-Za-z0-9]+", "", l))[0].rstrip(",.") for l in DESC.split("\n")[1:]]
    return [l for l in lines if l and not re.fullmatch(r"\d+ minutes", l)]


def _topics():
    return [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]


def test_official_text_is_the_2026_27_po_advertisement():
    assert "RECRUITMENT OF PROBATIONARY OFFICERS (ADVERTISEMENT NO: CRPD/PO/2026-27/09)" in FLAT
    assert "State Bank of India Central Recruitment & Promotion Department" in FLAT and "Mumbai Date: 18.06.2026 General Manager (RP&PM)" in FLAT
    assert "https://sbi.bank.in/documents/77530/57941/18062026_1_Detailed_Adv.2026.pdf/1f1a9532-8a2f-6e59-08a0-616d62a497b1" in HEADER
    assert "22dd33b5141eeb8214937dd4af5121d715bdf85f4a05a2cffdecda3ffe7b509b" in HEADER and "Downloaded: 2026-12-05" in HEADER
    assert "Total 100 1 hour" in FLAT and "Total 170 200 3 hours" in FLAT and "Grand Total 230 3 hours 30 minutes" in FLAT
    assert "The selection for Probationary Officers will be done through a three-Phase process" in FLAT


def test_the_advertisement_has_no_topic_level_syllabus():
    # the reason the kit cannot list topics inside a test: the official text names the tests and stops there
    assert "syllabus" not in BODY.lower() and "NO topic-level syllabus" in HEADER
    assert not [w for w in COACHING if w in ADV.lower()]
    # SBI's own booklets do not add one either: they call their sample questions illustrative
    assert BOOKFLAT.count("only illustrative and not exhaustive") >= 3


def test_sections_are_the_official_tests_with_official_questions_and_marks():
    assert list(PAPERS) == [P1, P2, P3]
    assert P1 + ":" in FLAT and P2.upper() + ":" in FLAT
    assert "PHASE-III: COMPRISE OF PSYCHOMETRIC TEST, GROUP EXERCISE & PERSONAL INTERVIEW" in FLAT and P3.upper() == "PHASE-III: PSYCHOMETRIC TEST, GROUP EXERCISE & PERSONAL INTERVIEW"
    pre, main = _prelim_rows(), _main_rows()
    assert [(s["name"], s["questions"]) for s in PAPERS[P1]] == [r[:2] for r in pre] and len(pre) == 3
    assert [r[2] for r in pre] == [20, 20, 20]
    # Phase-I: the three tests share one marks cell, so no test has marks of its own
    assert "Total Maximum Marks 100" in FLAT and all(s["marks"] is None for s in PAPERS[P1])
    assert [(s["name"], s["questions"], s["marks"]) for s in PAPERS[P2][:4]] == [r[:3] for r in main] and len(main) == 4
    assert [r[3] for r in main] == [50, 45, 45, 40]
    assert "(ii) Descriptive Paper: Communication Skills:" in FLAT and PAPERS[P2][4]["name"] == DESCRIPTIVE
    assert "Situation Analysis (1 out of 2 options) 3 30" in FLAT and (PAPERS[P2][4]["questions"], PAPERS[P2][4]["marks"]) == (3, 30)
    assert "PSYCHOMETRIC TEST:" in FLAT and "GROUP EXERCISE & PERSONAL INTERVIEW:" in FLAT
    assert "TEST STRUCTURE GROUP EXERCISE INTERVIEW TOTAL Maximum Marks 20 30 50" in FLAT
    assert [(s["name"], s["questions"], s["marks"]) for s in PAPERS[P3]] == [("Psychometric Test", None, None), ("Group Exercise", None, 20), ("Personal Interview", None, 30)]


def test_marks_and_questions_add_up_to_the_official_totals():
    pre, main, ph3 = PAPERS[P1], PAPERS[P2], PAPERS[P3]
    assert sum(s["questions"] for s in pre) == 100 and "Objective Test for 100 marks" in FLAT
    assert (sum(s["questions"] for s in main[:4]), sum(s["marks"] for s in main[:4])) == (170, 200)
    assert "Objective tests for 200 marks and Descriptive test for 30 marks" in FLAT
    assert sum(s["marks"] for s in main) == 230 and sum(s["marks"] for s in ph3 if s["marks"]) == 50
    assert "Maximum Marks 230 50 280" in FLAT and "Normalized Marks 75 25 100" in FLAT


def test_topics_are_the_official_items_one_for_one():
    main = {s["name"]: s["topics"] for s in PAPERS[P2]}
    for p in SHEET["papers"]:
        for s in p["sections"]:
            if s["name"] not in (AWARE, DESCRIPTIVE):
                assert s["topics"] == [s["name"]], s                       # one official test = one topic, same words
    # the awareness test: one topic per part of its official name, cut at the "/" signs
    assert main[AWARE] == [x.strip() for x in AWARE.split("/")] == ["General Awareness", "Economy", "Banking Knowledge"]
    # the descriptive paper: the three official lines; only "Anyone" is written as "any one"
    official = _descriptive_items()
    assert official == ["Emails (1 out of 2 options)", "Situation Analysis (1 out of 2 options)",
                        "Either Reports writing or Precis Writing (Anyone out of 2 options)"]
    assert main[DESCRIPTIVE] == [x.replace("Anyone", "any one") for x in official]
    assert len(_topics()) == 15


def test_nothing_outside_the_official_text():
    official = _words(ADV)
    for t in _topics():
        assert _words(t.replace("any one", "anyone")) <= official, (t, _words(t) - official)
        assert not any(w in t.lower() for w in COACHING), t


def test_pattern_claims_only_what_the_advertisement_states():
    p = SHEET["pattern"]
    assert "There will be penalty for wrong answers marked in Objective Tests." in FLAT and "objective test" in p
    assert "1/4th of marks assigned to that question will be deducted as penalty" in FLAT
    assert "1/4th of that question's marks" in p and not re.search(r"[−-]\s?0\.25|0\.25|per wrong", p)
    assert "If a question is left blank, i.e. if no answer is marked by candidate, there will be no penalty for that question." in FLAT
    assert "a blank answer costs nothing" in p
    assert "will be conducted online" in FLAT and "The examinations will be conducted online at venues" in FLAT
    assert p.startswith("Online exam") and not re.search(r"OMR|CBT", p)
    assert "have to type their Descriptive test answers on the computer" in FLAT and "typed on the computer" in p
    assert "The marks obtained in the Preliminary Examination (Phase-I) will not be added for preparing the final merit list" in FLAT
    assert "Preliminary marks are not added" in p and "qualifying" not in p
    assert "will be normalized to 100 marks" in FLAT and "normalized to 75 and 25 out of 100" in p
    assert "marks per test are not stated" in p and "no marks stated" in p and "no topic-wise syllabus" in p
    for n in re.findall(r"\d[\d.:]*\d|\d", p):                                # every figure in the pattern is in the advertisement
        assert n in FLAT, n
    for claim in ("3 objective tests of 20 minutes each, 100 questions, 100 marks in all", "4 objective tests, 170 questions, 200 marks, 3 hours",
                  "3 questions, 30 marks, 30 minutes", "Group Exercise of 20 marks and Interview of 30 marks", "out of 230", "out of 50"):
        assert claim in p, claim
    assert "The duration of objective test is 3 hours and consists of 4 Sections of total 200 marks" in FLAT
    assert "Psychometric test for personality profiling" in FLAT and not re.search(r"psychometric[^.]*\d+ marks", FLAT, re.I)


def test_sbi_booklets_repeat_the_same_structure():
    # cross-check only: SBI's Acquaint Yourself booklets for this advertisement carry the same tables
    assert BOOKFLAT.count("[ CRPD/PO/2026-27/09 ]") + BOOKFLAT.count("[CRPD/PO/2026-27/09]") == 2
    assert "1 English Language 40 20 minutes" in BOOKFLAT and "Total 100 1 Hour" in BOOKFLAT
    for name, q, m, t in _main_rows():
        if "/" not in name:                                                    # the awareness name wraps over two lines there
            assert f"{name} {q} {m} {t} minutes" in BOOKFLAT, name
    assert "General Awareness/ Economy/ Banking III 60 60 45 minutes Bilingual Knowledge" in BOOKFLAT
    assert "TOTAL 170 200 3 hours" in BOOKFLAT and "Communication Skills : 3 out of 6 30" in BOOKFLAT
    assert BOOKFLAT.count("1/4th of marks assigned to that question will be deducted as penalty") == 2


def test_sources_are_official_and_dated():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://sbi.co.in/web/careers" and len(SHEET["sources"]) >= 3
    assert all(re.match(r"https://sbi\.(co|bank)\.in/", u) for u in SHEET["sources"])
    assert SHEET["sources"][1] in HEADER and SHEET["sources"][2] in HEADER and SHEET["sources"][0] in HEADER
    assert SHEET["checked"] == "2026-12-05" and SHEET["id"] == "sbi-po"
