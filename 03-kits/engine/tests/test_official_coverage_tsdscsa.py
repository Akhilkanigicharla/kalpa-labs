"""TS DSC School Assistant: the kit's topics are the official syllabus text, in the official order.

Source: research/official/ts-dsc-sa-official-2024.txt = Information Bulletin to Notification 24/RC-1/TRT/DSC/2024
(DSC-2024, the latest Telangana DSC as of 5 Dec 2026) + the "TRT - 2023" School Assistants syllabus PDF listed for it
on tgdsc.aptonline.in (both PDFs' sha256 are in that file's header).
Covered: Parts I-II (the same for every subject) and Parts III-IV for Mathematics, Physical Science, Biological
Science, Social Studies, English and Telugu. Telugu items were read from the PDF pages because the text extraction of
Telugu is garbled, so they are checked by item count and by the Latin-script words in them.
Not covered (they are in the official PDF): Urdu, Hindi, Kannada, Marathi, Sanskrit, and SA Physical Education,
which is a different test (3 hours, 200 questions, 100 marks).
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ts-dsc-sa-official-2024.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ts-dsc-sa.json").read_text(encoding="utf-8"))
BODY = OFFICIAL[OFFICIAL.index("==== SOURCE A"):]
BULLETIN = BODY[:BODY.index("==== SOURCE B")]
SYLLABUS = BODY[BODY.index("==== SOURCE B"):]
COMMON = "School Assistant, every subject except Physical Education: Parts I and II"
SUBJECTS = ["Mathematics", "Physical Science", "Biological Science", "Social Studies", "Telugu", "English"]
NEXT = "Syllabus of Written Test for Recruitment of School Assistant"

# Every wording change the kit makes to the official text: words printed run together, and four plain misprints.
FIXES = [("ofTemperature", "of Temperature"), ("MuslimInvasions", "Muslim Invasions"), ("Frenchand", "French and"),
         ("againstAbsolute", "against Absolute"), ("Roleof", "Role of"), ("andState", "and State"), ("rolein", "role in"),
         ("supplyof", "supply of"), ("State are organization commission", "State Reorganization Commission"),
         ("States of Mater", "States of Matter"), ("Col gas", "Coal gas"), ("Draughts", "Droughts"),
         ("Indian Princess", "Indian Princes"), ("Stage Budgets", "State Budgets")]
WRAPPED_NAME = (r"Harindranath\s+The Earthen Goblet\s+Chattopadhyay", "Harindranath Chattopadhyay The Earthen Goblet")   # table cell wrap
SKIP = {"ii", "iii", "iv", "vi", "vii", "viii", "ix"}                      # sub-item numbering
HEADINGS = {"GEOGRAPHY", "HISTORY", "CIVICS:", "ECONOMICS:", "Grammar and Vocabulary:"}     # block headings

# (paper, section) -> where the official text starts and ends
PARTS = {(COMMON, "Part II: Perspectives in Education"): ("Perspectives In Education (Marks: 10)", "Part - III"),
         ("Mathematics", "III"): ("Mathematics Content (Marks: 44)", "Part V – Methodology (Marks:16)"),
         ("Mathematics", "IV"): ("Part V – Methodology (Marks:16)", NEXT),
         ("Physical Science", "III"): ("Physical Science Content (Marks: 44)", "Part V- Pedagogy (Marks: 16)"),
         ("Physical Science", "IV"): ("Part V- Pedagogy (Marks: 16)", NEXT),
         ("Biological Science", "III"): ("Biological Science Content (Marks: 44)", "Part – IV"),
         ("Biological Science", "IV"): ("Teaching Methodology (Marks:16)", NEXT),
         ("Social Studies", "III"): ("Social Studies Content (Marks: 44)", "Part IV (Marks – 16)"),
         ("Social Studies", "IV"): ("Part IV (Marks – 16)", "SCHEME OF EXAMINATION AND SYLLABUS TO THE POST OF"),
         ("English", "III"): ("Part III – English Content (Marks: 44)", "The Candidates are expected"),
         ("English", "IV"): ("Part IV - English – Methodology", NEXT)}


def _tokens(text):
    for a, b in FIXES:
        text = text.replace(a, b)
    text = re.sub(*WRAPPED_NAME, text)
    return [w for w in re.findall(r"[a-z]+|\d{4}", text.lower()) if len(w) > 1 and w not in SKIP]


def _official(start, end):
    i = SYLLABUS.index("\n", SYLLABUS.index(start)) + 1
    j = SYLLABUS.index(end, i)
    return "\n".join(l for l in SYLLABUS[i:j].split("\n") if l.strip() not in HEADINGS and not l.strip().startswith("Name of the"))


def _topics(paper, part):
    if paper == COMMON:
        p = next(p for p in SHEET["papers"] if p["name"] == COMMON)
        return next(s["topics"] for s in p["sections"] if s["name"] == part)
    p = next(p for p in SHEET["papers"] if p["name"] == f"School Assistant ({paper}): Parts III and IV")
    name = f"Part III: Content ({paper})" if part == "III" else f"Part IV: Teaching Methodology ({paper})"
    return next(s["topics"] for s in p["sections"] if s["name"] == name)


def _first_missing(official, kit):
    """None when the official words all appear in the kit in the same order (the kit may add words in between)."""
    it = iter(kit)
    for n, w in enumerate(official):
        if not any(w == k for k in it):
            return " ".join(official[max(0, n - 6):n + 3])
    return None


def test_official_text_is_the_dsc_2024_bulletin_and_sa_syllabus():
    flat = " ".join(OFFICIAL.split())
    assert "NOTIFICATION 24/RC-1/TRT/DSC/2024, DT:29.02.2024" in flat and "through DSC-2024" in flat
    assert "TEACHER RECRUITMENT TEST (TRT) - 2023 SCHEME OF EXAMINATION AND SYLLABUS FOR THE POSTS OF SCHOOLASSISTANT" in flat
    assert "dbefbd3491df1e1e19848f4c4dd93e3dfeaf41fb7e1ca906e8104f57ede5d185" in OFFICIAL            # bulletin PDF
    assert "43d11234ab28882b1fbefa79d8968bec2f444880b2cc369455018a0f6c79fbd6" in OFFICIAL            # syllabus PDF
    assert "Downloaded 2026-12-05" in OFFICIAL and "Total 160 80" in flat
    assert all(a in SYLLABUS for a, _ in FIXES) and re.search(WRAPPED_NAME[0], SYLLABUS)             # every fix is a real misprint


def test_every_official_item_is_in_the_kit_in_order():
    for (paper, part), (start, end) in PARTS.items():
        official = _tokens(_official(start, end))
        kit = _tokens(" \n ".join(_topics(paper, part)))
        assert len(official) > 60, (paper, part)
        assert _first_missing(official, kit) is None, (paper, part, _first_missing(official, kit))


def test_nothing_is_added_to_the_official_text():
    for (paper, part), (start, end) in PARTS.items():
        official = set(_tokens(_official(start, end) + " geography history civics economics"))
        extra = [w for w in _tokens(" ".join(_topics(paper, part))) if w not in official]
        assert not extra, (paper, part, extra[:20])


def test_perspectives_in_education_is_the_same_text_for_every_subject():
    first = None
    for m in re.finditer(r"Perspectives In Education \(Marks: 10\)", SYLLABUS):
        i = SYLLABUS.index("\n", m.start())
        words = _tokens(SYLLABUS[i:min(SYLLABUS.index("Part", i + 20), SYLLABUS.index(NEXT, i))])    # up to the next heading
        first = first or words
        assert words == first and len(words) > 500
    assert len(re.findall(r"Perspectives In Education \(Marks: 10\)", SYLLABUS)) == 11       # 4 subjects + 7 languages
    assert len(_topics(COMMON, "Part II: Perspectives in Education")) == 32          # units I-VI: 2 + 5 + 5 + 5 + 6 + 9 items


def test_part_one_has_no_official_syllabus_and_the_kit_says_so():
    assert re.search(r"Part – I\s+General Knowledge and Current Affairs \(Marks: 10\)\s+Part - II", SYLLABUS)
    assert _topics(COMMON, "Part I: General Knowledge & Current Affairs") == [
        "General Knowledge and Current Affairs (the official syllabus lists no topics for this part)"]


def test_item_counts_match_the_official_numbering():
    def numbered(key):
        return [int(n) for n in re.findall(r"^\s*(\d{1,2})\.\s", _official(*PARTS[key]), re.M)]
    assert numbered(("Mathematics", "III")) == list(range(1, 9)) and numbered(("Mathematics", "IV")) == list(range(1, 12))
    assert numbered(("Biological Science", "III")) == list(range(1, 10))
    assert numbered(("Social Studies", "IV")) == list(range(1, 11)) and len(_topics("Social Studies", "IV")) == 10
    social = _topics("Social Studies", "III")
    assert [sum(t.startswith(p) for t in social) for p in ("Geography", "History: ", "Civics: ", "Economics")] == [16, 35, 15, 23]
    # Geography 16 and History 35 numbered items; Civics 14 (item 4 is cut in two at its bullet);
    # Economics 14, with 3 a)-c) and 12 a)-h) listed singly = 12 + 3 + 8
    english = _topics("English", "III")
    assert len(english) == 29 + 3 + 1 + 4 + 10 + 8 + 4       # grammar items, pronunciation, comprehension, forms, poets, prose, plays
    assert [sum(t.startswith(p) for t in english) for p in ("Poetry: ", "Prose: ", "Drama/Play: ")] == [10, 8, 4]
    assert len(_topics("English", "IV")) == 25 and SYLLABUS.count("", SYLLABUS.index("Part IV - English"), SYLLABUS.index(NEXT, SYLLABUS.index("Part IV - English"))) == 22


def test_telugu_items_match_the_official_count_and_latin_words():
    i = SYLLABUS.index("Telugu Content (Marks: 44)"); j = SYLLABUS.index("Part V – Methodology (Marks: 16)", i); k = SYLLABUS.index(NEXT, j)
    content, method = SYLLABUS[i:j], SYLLABUS[j:k]
    assert [int(n) for n in re.findall(r"^\s*(\d{1,2})\.\s", content, re.M)] == list(range(1, 10)) and "A)" in content and "B)" in content
    assert [int(n) for n in re.findall(r"^\s*(\d{1,2})\.\s", method, re.M)] == list(range(1, 11))
    kit_c, kit_m = _topics("Telugu", "III"), _topics("Telugu", "IV")
    assert len(kit_c) == 10 and len(kit_m) == 10                    # content item 8 = A) vocabulary + B) grammar
    assert "(Reading comprehension)" in content and kit_c[-1].startswith("Reading comprehension")
    assert "R.T.E, 2009" in method and "R.T.E. Act, 2009" in kit_m[8]


def test_papers_marks_and_uncovered_subjects():
    names = [p["name"] for p in SHEET["papers"]]
    assert names == [COMMON] + [f"School Assistant ({s}): Parts III and IV" for s in SUBJECTS]
    marks = [[(s["questions"], s["marks"]) for s in p["sections"]] for p in SHEET["papers"]]
    assert marks[0] == [(20, 10), (20, 10)] and all(m == [(88, 44), (32, 16)] for m in marks[1:])
    assert sum(q for q, _ in marks[0] + marks[1]) == 160 and sum(m for _, m in marks[0] + marks[1]) == 80
    flat = " ".join(BULLETIN.split())
    for row in (r"I\. - 20 10 & Current Affairs", r"II\. Education Syllabus as notified 20 10", r"School subject 88 44",
                r"IV\. Methodology School subject 32 16", r"Total 160 80", r"Duration: 2 Hours & 30 Minutes"):
        assert re.search(row, flat), row
    syl = " ".join(SYLLABUS.split())
    assert len(re.findall(r"88 44", syl)) == 2 and len(re.findall(r"Total 160 80", syl)) == 2       # non-languages + languages tables
    for other in ("Urdu", "Hindi", "Kannada", "Marati", "Sanskrit", "Physical Education"):
        assert re.search(NEXT + r"\s+" + other, SYLLABUS), other                # in the official PDF ...
        assert not any(other in n for n in names[1:])                           # ... but not in this kit
    assert "SCHOOLASSISTANT (PHYSICAL EDUCATION) Duration: 3 Hours" in syl and "Physical Education) has a different test" in SHEET["pattern"]


def test_pattern_says_only_what_the_bulletin_states():
    flat, pattern = " ".join(BODY.split()), SHEET["pattern"]
    assert not re.search(r"negative mark|wrong answer|deducted|deduction|penalt|0\.25|1/4|objective type questions|multiple choice|\bOMR\b", flat, re.I)
    assert not re.search(r"0\.25|1/4|negative|per wrong|half a mark|objective|multiple|OMR", pattern, re.I)
    assert "no rule on marks for wrong answers" in pattern
    for said, source in (("Computer Based Test (CBT)", "Written Test (CBT):-The Computer Based Test shall be conducted online"),
                         ("2 hours 30 minutes", "Duration: 2 Hours & 30 Minutes"), ("160 questions for 80 marks", "Total 160 80"),
                         ("TET score counts for the other 20 marks (total 100)", "The total marks shall be 100, out of which 80 marks shall be for the Written Test (DSC-2024) and remaining 20 marks (20%) Weightage for Marks obtained in TSTET / APTET / CTET"),
                         ("GK & Current Affairs 10, Perspectives in Education 10, subject content 44, teaching methodology 16", "IV. Methodology School subject 32 16"),
                         ("DSC-2024", "through DSC-2024")):
        assert said in pattern and source in flat, said


def test_sources_are_the_official_site_and_documents():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://schooledu.telangana.gov.in" and SHEET["checked"] == "2026-12-05"
    assert "https://schooledu.telangana.gov.in" in " ".join(BODY.split())          # the bulletin itself names this website
    assert len(SHEET["sources"]) >= 3 and all(u.startswith("https://tgdsc.aptonline.in/tgdsc/") for u in SHEET["sources"][1:])
    for u in SHEET["sources"][2:]:
        assert u in OFFICIAL
