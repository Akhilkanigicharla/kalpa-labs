"""IBPS RRB Office Assistant (Multipurpose): the kit's rows are the official test names of CRP RRBs XV, one for one.

Source: research/official/ibps-rrb-clerk-official-2026.txt (IBPS detailed Notification CRP RRBs XV dated 01.09.2026: clauses
B.VI, D, E, F and G, then the CRP RRBs XV Information Handout for the Office Assistant Online Preliminary Examination listed
28 Nov 2026; both downloaded 5 Dec 2026 from the CRP RRBs XV page on www.ibps.in; each PDF's sha256 is in that file's header).
Neither document has a topic-wise syllabus (the handout's sample questions are "only illustrative and not exhaustive"),
so no coaching-site topic may be in the kit. There is no interview for this post.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ibps-rrb-clerk-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ibps-rrb-clerk.json").read_text(encoding="utf-8"))
HEAD, BODY = OFFICIAL.split("\n\n", 1)
NOTIFICATION, HANDOUT = BODY.split("INFORMATION HANDOUT", 1)
FLAT = " ".join(NOTIFICATION.split())
HFLAT = " ".join(HANDOUT.split())
POST = "Office Assistants (Multipurpose)"
PRELIM, MAIN, QUALS = SHEET["papers"]
ROW = re.compile(r"^\s*(\d(?: [ab])?)\W?\s+(\S.*?)\s+(\*|English|Hindi)\s+(\d+)\s+(\d+)\s+(\d+) minutes\s*$")
TOTAL = re.compile(r"^\s*Total\s+(\d+)\s+(\d+)\s+(\d+) minutes\s*$")


def _table(exam_heading, next_heading, text=NOTIFICATION, post="\n" + POST + "\n"):
    """Rows (no, test name, medium, questions, marks, minutes) and the Total row of this post's table under one heading."""
    block = text[text.index(exam_heading):text.index(next_heading)]
    rows = []
    for line in block[block.index(post):].splitlines():
        m, t = ROW.match(line), TOTAL.match(line)
        if m:
            rows.append([m.group(1), m.group(2), m.group(3)] + [int(x) for x in m.group(4, 5, 6)])
        elif t:
            return rows, [int(x) for x in t.groups()]
    raise AssertionError("no Total row")


PRE_ROWS, PRE_TOTAL = _table("Preliminary Examination (objective) **", "Main Examination (objective)")
MAIN_ROWS, MAIN_TOTAL = _table("Main Examination (objective)", "Candidates can opt either 4 a or 4 b.")


def _words(s):
    return set(re.sub(r"[^a-z0-9]+", " ", s.lower()).split())


def _topics(paper):
    return [t for s in paper["sections"] for t in s["topics"]]


def test_official_text_is_the_crp_rrbs_xv_notification_and_handout():
    assert "CRP RRBs XV" in HEAD and "Date: 01.09.2026" in HEAD and "Downloaded 2026-12-05" in HEAD
    assert len(re.findall(r"PDF sha256: [0-9a-f]{64}\b", HEAD)) == 2
    assert "URL: " + SHEET["sources"][3] + "\n" in HEAD and SHEET["sources"][4] in HEAD
    assert FLAT.startswith("CRP RRBs XV Common Recruitment Process for Recruitment of Officers (Scale-I, II & III) and Office Assistants")
    assert "D. ONLINE EXAMINATION STRUCTURE" in FLAT and "E. PENALTY FOR WRONG ANSWERS" in FLAT and "Mumbai Director Date: 01.09.2026" in FLAT
    assert NOTIFICATION.rstrip().endswith("CRP RRBs - XV")                                 # the handout's own cover line
    assert HFLAT.startswith("ONLINE PRELIMINARY EXAMINATION FOR RECRUITMENT FOR THE POST OF OFFICE ASSISTANTS (MULTIPURPOSE) IN REGIONAL RURAL BANKS")
    assert SHEET["sources"][0] == SHEET["official_url"] and all(u.startswith("https://www.ibps.in") for u in SHEET["sources"])
    assert SHEET["checked"] == "2026-12-05"


def test_no_syllabus_in_either_document_so_the_kit_has_only_official_words():
    assert "syllabus" not in BODY.lower() and "Syllabus: NOT stated" in HEAD
    assert "the types of questions in this handout are only illustrative and not exhaustive" in HFLAT
    extra = {t: sorted(_words(t) - _words(NOTIFICATION) - {"this"}) for p in SHEET["papers"] for t in _topics(p)}
    assert not any(extra.values()), {t: w for t, w in extra.items() if w}                # no word from outside the notification
    old = ("puzzle", "syllogism", "seating", "coding", "simplification", "data interpretation", "caselet", "cloze", "static gk", "ms office")
    assert not [t for p in SHEET["papers"] for t in _topics(p) for w in old if w in t.lower()]


def test_rows_are_the_official_tests_one_for_one():
    assert [r[1] for r in PRE_ROWS] == ["Reasoning", "Numerical Ability"]
    assert [r[1] for r in MAIN_ROWS] == ["Reasoning", "Computer Knowledge", "General Awareness", "English Language", "Hindi Language", "Numerical Ability"]
    for paper, rows, exam in ((PRELIM, PRE_ROWS, "Preliminary"), (MAIN, MAIN_ROWS, "Main")):
        topics = _topics(paper)
        assert len(topics) == len(rows), (paper["name"], topics)
        for (no, name, medium, q, m, mins), topic in zip(rows, topics):
            want = f"{name} ({exam} Examination test {no}" + (f", medium {medium}" if medium != "*" else "") + f"): {q} questions, {m} marks, {mins} minutes"
            assert topic == want, (topic, want)
    assert [s["name"] for s in QUALS["sections"]] == ["Proficiency in local language (essential qualification)", "Working knowledge of Computer (desirable)"]
    assert "(not tests)" in QUALS["name"] and all("marks" not in s and "questions" not in s for s in QUALS["sections"])
    assert "(a) Proficiency in local language as prescribed by the participating RRB/s*" in FLAT and "(b) Desirable: Working knowledge of Computer." in FLAT
    assert "studied the language of the State in standard VIII" in FLAT and "six months from the date of joining to acquire the proficiency" in FLAT
    assert len(SHEET["papers"]) == 3 and not any("interview" in p["name"].lower() for p in SHEET["papers"])


def test_sections_and_marks_match_the_official_scheme():
    assert [p["name"] for p in SHEET["papers"][:2]] == ["Preliminary Examination (objective)", "Main Examination (objective)"]
    assert PRE_TOTAL == [80, 80, 45] and MAIN_TOTAL == [200, 200, 120]
    assert [(s["name"], s["questions"], s["marks"]) for s in PRELIM["sections"]] == [(r[1], r[3], r[4]) for r in PRE_ROWS]
    either = [r for r in MAIN_ROWS if r[0] in ("4 a", "4 b")]
    assert len(either) == 2 and either[0][3:] == either[1][3:]                             # 4 a and 4 b: same questions, marks, time
    single = [(r[1], r[3], r[4]) for r in MAIN_ROWS if r[0] != "4 b"]
    single[3] = ("English Language or Hindi Language (opt either 4 a or 4 b)",) + single[3][1:]
    assert [(s["name"], s["questions"], s["marks"]) for s in MAIN["sections"]] == single
    assert [sum(s["questions"] for s in p["sections"]) for p in (PRELIM, MAIN)] == [PRE_TOTAL[0], MAIN_TOTAL[0]]
    assert [sum(s["marks"] for s in p["sections"]) for p in (PRELIM, MAIN)] == [PRE_TOTAL[1], MAIN_TOTAL[1]]


def test_handout_gives_the_same_preliminary_scheme():
    rows = [m.groups() for m in re.finditer(r"(\d)\. (Reasoning|Numerical Ability) \* (\d+) (\d+) (\d+) minutes", HFLAT)]
    assert [(n, int(q), int(m), int(t)) for _, n, q, m, t in rows] == [(r[1], r[3], r[4], r[5]) for r in PRE_ROWS]
    assert "Total 80 80 45 minutes" in HFLAT and "(Separately timed)" in HFLAT


def test_pattern_says_only_what_the_documents_state():
    pat = SHEET["pattern"]
    assert pat.startswith("Online exam (IBPS CRP RRBs XV notification, 01.09.2026). ")
    assert "conducted online" in FLAT and "Preliminary Examination (objective)" in FLAT and "Main Examination (objective)" in FLAT
    assert "Preliminary: 2 objective tests, separately timed, 80 questions, 80 marks, 45 minutes." in pat and len(PRE_ROWS) == 2
    assert "Main: 5 objective tests, 200 questions, 200 marks, 120 minutes;" in pat and len({r[0][0] for r in MAIN_ROWS}) == 5
    assert "only Main marks count for the final merit list." in pat
    assert "For the post of Office Assistants (Multipurpose) – Marks obtained only in the online main examination will be considered for final merit listing." in FLAT
    assert "A wrong answer costs one fourth (0.25) of that question's marks; a blank costs nothing." in pat
    assert "one fourth or 0.25 of the marks assigned to that question will be deducted as penalty" in FLAT
    assert "If a question is left blank, i.e. no answer is marked by the candidate; there will be no penalty for that question." in FLAT
    assert "For every wrong answer marked by you, 1/4 of the marks assigned to that question will be deducted as penalty." in HFLAT
    assert "The notification lists no interview for this post." in pat
    assert "inform the shortlisted candidates about the interview in the case of Officers Scale I, II and III." in FLAT
    assert "For Office Assistants (Multipurpose), the provisional allotment will be done on the basis of the candidate’s performance in the Online Main Examination" in FLAT
    assert "It and the preliminary Information Handout give the test names only, no topic-wise syllabus." in pat
    assert "Telangana: English, Hindi, Telugu and Urdu; for Andhra Pradesh: English, Hindi and Telugu." in pat
    assert "1 Andhra Pradesh English, Hindi and Telugu" in FLAT and "24 Telangana English, Hindi, Telugu and Urdu" in FLAT
    numbers = set(re.findall(r"\d+(?:[.:]\d+)*", pat))
    assert numbers == {"01.09.2026", "2", "5", "80", "45", "200", "120", "0.25"}, numbers             # nothing else is claimed
    assert not re.search(r"cut-?off|sectional|OMR|descriptive|last cycle|confirm", pat, re.I)
