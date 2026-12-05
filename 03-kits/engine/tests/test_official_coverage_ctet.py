"""CTET: the kit's topics are the official syllabus items of the CTET-September 2026 Information Bulletin, one for one.

Source: research/official/ctet-official-2026.txt (CBSE "INFORMATION BULLETIN CTET-SEPTEMBER, 2026", the bulletin of the
22nd edition held on 12 and 13 December 2026: paragraphs 4, 7, 8, 9, Appendix I and the OMR instructions; downloaded
5 Dec 2026 from the link on ctet.nic.in; the PDF's sha256 is in that file's header).
How it checks: each kit section is fenced by its official heading; the kit's topics must be found in that official text in
the same order, word for word, and the only official words left over are the pinned sub-headings.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ctet-official-2026.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ctet.json").read_text(encoding="utf-8"))
HEAD, SCHEDULE, SCHEME, APPENDIX, OMR = re.split(r"(?m)^===== EXTRACT \d: .*=====$", OFFICIAL)
P1, P2 = SHEET["papers"]
FOOT = re.compile(r"Page\s*\d+|CTET\s*–\s*SEPTEMBER,\s*2026")                      # page footers and page headers

# The bulletin's typing slips, and the standard form the kit uses instead.
SPELLING = [("Specially baled", "Specially abled"), ("back grounds", "backgrounds"), ("problem solve rand", "problem solver and"),
            ("(2-Dand3-D)", "(2-D and 3-D)"), ("multi lingual", "multilingual")]

# kit section -> its official heading in Appendix I, in the order the headings are printed
A, B, C = "Child Development and Pedagogy: ", "Either Mathematics and Science: ", "Or Social Studies/Social Science: "
INCL = "Concept of Inclusive education and understanding children with special needs"
PED15 = "Pedagogy of Language Development 15 Questions"
HEADINGS_P1 = [
    (A + "Child Development (Primary School Child)", "a) Child Development (Primary School Child) 15 Questions"),
    (A + INCL, "b) " + INCL + " 5 Questions"),
    (A + "Learning and Pedagogy", "c) Learning and Pedagogy 10 Questions"),
    ("Mathematics: Content", "II Mathematics 30 Questions a) Content 15 Questions"),
    ("Mathematics: Pedagogical issues", "b) Pedagogical issues 15 Questions"),
    ("Environmental Studies: Content", "III. Environmental Studies 30 Questions a) Content 15 Questions"),
    ("Environmental Studies: Pedagogical Issues", "b) Pedagogical Issues 15 Questions"),
    ("Language I: Language Comprehension", "IV. Language I 30 Questions a) Language Comprehension 15 Questions"),
    ("Language I: Pedagogy of Language Development", "b) " + PED15),
    ("Language II: Comprehension", "V. Language-II 30 Questions a) Comprehension 15 Questions"),
    ("Language II: Pedagogy of Language Development", "b) " + PED15)]
HEADINGS_P2 = [
    (A + "Child Development (Elementary School Child)", "a) Child Development(Elementary School Child) 15 Questions"),
    (A + INCL, "b) " + INCL + " 5 Questions"),
    (A + "Learning and Pedagogy", "c) Learning and Pedagogy 10 Questions"),
    (B + "Mathematics: Content", "II. Mathematics and Science 60 Questions (i) Mathematics 30 Questions a) Content 20 Questions"),
    (B + "Mathematics: Pedagogical issues", "b) Pedagogical issues 10 Questions"),
    (B + "Science: Content", "ii) Science 30 Questions (a) Content 20 Questions"),
    (B + "Science: Pedagogical issues", "b) Pedagogical issues 10 Questions"),
    (C + "Content", "III. Social Studies/Social Sciences 60 Questions a) Content 40 Questions"),
    (C + "Pedagogical issues", "II. Pedagogical issues 20 Questions"),
    ("Language I: Language Comprehension", "IV. Language I 30 Questions • Language Comprehension 15 Questions"),
    ("Language I: Pedagogy of Language Development", PED15),
    ("Language II: Comprehension", "V. Language-II 30 Questions • Comprehension 15 Questions"),
    ("Language II: Pedagogy of Language Development", PED15)]
# official sub-headings a kit topic carries as "Sub-heading: item"; they are the only official words not inside a topic
LEFT_P1 = {"Environmental Studies: Content": "i family and friends ii iii iv v vi"}
LEFT_P2 = {B + "Mathematics: Content": "number system algebra geometry", B + "Science: Content": "food materials how things work",
           C + "Content": "history geography social and political life"}
PREFIX = re.compile(r"^(Family and Friends|Number System|Algebra|Geometry|Food|Materials|How things work|History|Geography|Social and Political Life): ")
COUNTS_P1 = [13, 3, 7, 14, 8, 9, 12, 1, 9, 1, 9]                                   # official items per section, counted on the PDF pages
COUNTS_P2 = [13, 3, 7, 13, 7, 10, 10, 45, 8, 1, 9, 1, 9]


def _words(s):
    for wrong, right in SPELLING:
        s = s.replace(wrong, right)
    return re.sub(r"[^a-z0-9]+", " ", FOOT.sub(" ", s).lower()).split()


def _find(hay, needle, start=0):
    for i in range(start, len(hay) - len(needle) + 1):
        if hay[i:i + len(needle)] == needle:
            return i
    raise AssertionError(f"not in the official text after word {start}: {' '.join(needle)}")


def _papers():
    cut = APPENDIX.index("Paper II (for classes VI to VIII) Elementary Stage")
    return APPENDIX[:cut], APPENDIX[cut:APPENDIX.index("Note: For Detailed syllabus")]


def _fenced(text, headings):
    """{kit section: (official words between its heading and the next one, questions stated in its heading)}"""
    hay, at, marks = _words(text), 0, []
    for name, heading in headings:
        h = _words(heading); i = _find(hay, h, at); at = i + len(h)
        marks.append((name, i, at, int(h[-2])))
    return {name: (hay[end:(marks[k + 1][1] if k + 1 < len(marks) else len(hay))], q) for k, (name, _, end, q) in enumerate(marks)}


def _check_paper(paper, text, headings, left, counts):
    fenced = _fenced(text, headings)
    assert [s["name"] for s in paper["sections"]] == [n for n, _ in headings]
    for s, n in zip(paper["sections"], counts):
        official, questions = fenced[s["name"]]
        assert s["questions"] == s["marks"] == questions, s["name"]               # paragraph 7: each question carries one mark
        assert len(s["topics"]) == n, (s["name"], len(s["topics"]))
        at, used = 0, [False] * len(official)
        for t in s["topics"]:
            w = _words(PREFIX.sub("", t)); i = _find(official, w, at); at = i + len(w)
            used[i:at] = [True] * len(w)
        rest = " ".join(w for w, u in zip(official, used) if not u)
        assert rest == left.get(s["name"], ""), (s["name"], rest)
        for t in s["topics"]:                                                      # a "Sub-heading: item" prefix must be an official sub-heading
            m = PREFIX.match(t)
            assert not m or all(w in official for w in _words(m.group(1))), t


def test_official_text_is_the_september_2026_bulletin():
    flat = " ".join(OFFICIAL.split())
    assert "INFORMATION BULLETIN CTET-SEPTEMBER, 2026" in HEAD and "c0a090661789d33489953dbee37efb5b06db326babae4b2efdb64013a89b87d4" in HEAD
    assert "THE SCHEDULE OF CTET-SEPTEMBER, 2026 IS GIVEN BELOW" in flat and "STRUCTURE AND CONTENT OF SYLLABUS" in flat
    assert "Paper I (for classes 1 to V) Primary Stage" in flat and "Paper II (for classes VI to VIII) Elementary Stage" in flat
    assert flat.count("Total 150 MCQs 150 Marks") == 2
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://ctet.nic.in" and SHEET["sources"][2] in HEAD and SHEET["checked"] == "2026-12-05"


def test_paper_one_topics_are_the_official_items_one_for_one():
    _check_paper(P1, _papers()[0], HEADINGS_P1, LEFT_P1, COUNTS_P1)


def test_paper_two_topics_are_the_official_items_one_for_one():
    _check_paper(P2, _papers()[1], HEADINGS_P2, LEFT_P2, COUNTS_P2)


def test_no_topic_is_repeated_or_empty_inside_a_section():
    for p in (P1, P2):
        for s in p["sections"]:
            assert all(t.strip() for t in s["topics"]) and len(set(s["topics"])) == len(s["topics"]), s["name"]
    assert sum(len(s["topics"]) for s in P1["sections"]) == sum(COUNTS_P1) == 86
    assert sum(len(s["topics"]) for s in P2["sections"]) == sum(COUNTS_P2) == 136


def test_papers_and_marks_match_the_scheme():
    scheme = " ".join(SCHEME.split())
    assert [p["name"] for p in SHEET["papers"]] == ["Paper I (for Classes I to V) Primary Stage", "Paper II (for Classes VI to VIII) Elementary Stage"]
    for name in ("Paper I (for Classes I to V) Primary Stage; Duration of examination-Two-and-a-half hours",
                 "Paper II (for Classes VI to VIII) Elementary Stage: Duration of examination-Two-and-a-half hours"):
        assert name in scheme
    assert sum(s["marks"] for s in P1["sections"]) == sum(s["questions"] for s in P1["sections"]) == 150 and "marks" not in P1

    def part(paper, start):
        return sum(s["marks"] for s in paper["sections"] if s["name"].startswith(start))
    for paper in (P1, P2):                                                         # 30 MCQs, 30 marks each (paragraph 7)
        assert [part(paper, x) for x in ("Child Development and Pedagogy", "Language I:", "Language II:")] == [30, 30, 30]
    assert [part(P1, x) for x in ("Mathematics", "Environmental Studies")] == [30, 30]
    # Paper II: Mathematics and Science (60, Mathematics 30 + Science 30) OR Social Studies/Social Science (60); a candidate takes one
    assert "Mathematics and Science 60 MCQs 60 Marks" in scheme and "Social Studies/Social Science 60 MCQs 60 Marks" in scheme and " OR " in scheme
    assert "The test items of Mathematics and Science will be of 30 marks each" in scheme
    assert [part(P2, x) for x in (B + "Mathematics", B + "Science", C)] == [30, 30, 60]
    assert sum(s["marks"] for s in P2["sections"]) == 150 + 60 and P2.get("marks") == 150    # both options are listed, so the paper states its real total


def test_pattern_says_only_what_the_bulletin_says():
    pattern, scheme, omr = SHEET["pattern"], " ".join(SCHEME.split()), " ".join(OMR.split())
    assert "Each carrying one mark and there will be no negative marking" in scheme and "no negative marking" in pattern
    assert "Multiple Choice Questions (MCQs)" in scheme and "150 multiple-choice questions of one mark each" in pattern
    assert "two and a half hours" in pattern and " ".join(SCHEDULE.split()).count("2:30 HOURS") == 2
    assert "A person who scores 60% or more in the TET exam will be considered as TET pass" in scheme and "60% or more counts as TET pass" in pattern
    assert "OMR Sheet" in omr and "Ball Point Pen" in omr and "OMR sheet with a ball point pen" in pattern
    assert "either Mathematics and Science or Social Studies/Social Science (60 questions), not both" in pattern
    assert "Paper I will be for a person who intends to be a teacher for classes I to V" in scheme and "classes I to V" in pattern
    assert "Paper II will be for a person who intends to be a teacher for classes VI to VIII" in scheme and "classes VI to VIII" in pattern
    # nothing the bulletin does not state: no penalty figure, no computer-based test, no category cut-offs, no sectional cut-off
    assert not re.search(r"0\.25|1/4|1/3|per wrong|deduct|computer|CBT|online|55%|82|90 marks|sectional", pattern, re.I)
    assert not re.search(r"computer based|CBT", OFFICIAL.split("=====", 1)[1], re.I)
