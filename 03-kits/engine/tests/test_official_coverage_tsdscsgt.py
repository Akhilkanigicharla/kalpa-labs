"""TS DSC Secondary Grade Teacher: the kit's topics are the official syllabus text, in the official order.

Source: research/official/ts-dsc-sgt-official-2024.txt = Information Bulletin to Notification 24/RC-1/TRT/DSC/2024
(DSC-2024, the latest Telangana DSC as of 5 Dec 2026) + the "TRT - 2023" SGT syllabus PDF listed for it on
tgdsc.aptonline.in (both PDFs' sha256 are in that file's header).
Language-I and its methodology are covered for Telugu only; those items were read from the PDF pages because the
text extraction of Telugu is garbled, so they are checked by item count and by the Latin-script words in them.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ts-dsc-sgt-official-2024.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/ts-dsc-sgt.json").read_text(encoding="utf-8"))
BODY = OFFICIAL[OFFICIAL.index("==== SOURCE A"):]
SYLLABUS = OFFICIAL[OFFICIAL.index("==== SOURCE B"):]
SECTIONS = {s["name"]: s for s in SHEET["papers"][0]["sections"]}

# Every wording change the kit makes to the official text: words printed run together, and five plain misprints.
FIXES = [("inthe", "in the"), ("growthof", "growth of"), ("Developmentin", "Development in"),
         ("States of Mater", "States of Matter"), ("Col gas", "Coal gas"), ("Buddism", "Buddhism"), ("Draughts", "Droughts"),
         ("Indian princess", "Indian princes")]
SKIP = {"ii", "iii", "iv", "vi", "vii", "viii", "ix"}                      # sub-item numbering
HEADINGS = {"GEOGRAPHY:", "HISTORY:", "CIVICS:", "ECONOMICS:"}             # block headings; the kit shows them as a prefix

# section, prefix of the kit topics (None = all), where the official text starts, where it ends
PARTS = [("Part II: Perspectives in Education", None, "Perspectives in Education (Marks: 10)", "Part-III: Language-I"),
         ("Part IV: Language-II (English)", None, "Part-IV: English-Content (Marks-9)", "Part-V: Mathematics"),
         ("Part V: Mathematics (content)", None, "Part-V: Mathematics - Content (Marks-9)", "Part VI – Science Content"),
         ("Part VI: Science (content)", None, "Part VI – Science Content (Marks-9)", "Part-VII: Social Studies"),
         ("Part VII: Social Studies (content)", None, "Part-VII: Social Studies - Content (Marks-9)", "Part-VIII: Methodology"),
         ("Part VIII: Teaching Methodology (Strategy Papers)", "English: ", "Methodology - English", "Methodology – Mathematics"),
         ("Part VIII: Teaching Methodology (Strategy Papers)", "Mathematics: ", "Methodology – Mathematics", "Methodology – Science"),
         ("Part VIII: Teaching Methodology (Strategy Papers)", "Science: ", "Methodology – Science", "Methodology – Social Studies"),
         ("Part VIII: Teaching Methodology (Strategy Papers)", "Social Studies: ", "Methodology – Social Studies", None)]


def _tokens(text):
    for a, b in FIXES:
        text = text.replace(a, b)
    return [w for w in re.findall(r"[a-z]+|\d{4}", text.lower()) if len(w) > 1 and w not in SKIP]


def _official(start, end):
    i = SYLLABUS.index("\n", SYLLABUS.index(start)) + 1
    j = SYLLABUS.index(end, i) if end else len(SYLLABUS)
    return "\n".join(l for l in SYLLABUS[i:j].split("\n") if l.strip() not in HEADINGS)


def _kit(section, prefix):
    topics = SECTIONS[section]["topics"]
    return [t for t in topics if prefix is None or t.startswith(prefix)]


def _first_missing(official, kit):
    """None when the official words all appear in the kit in the same order (the kit may add words in between)."""
    it = iter(kit)
    for n, w in enumerate(official):
        if not any(w == k for k in it):
            return " ".join(official[max(0, n - 6):n + 3])
    return None


def test_official_text_is_the_dsc_2024_bulletin_and_sgt_syllabus():
    flat = " ".join(OFFICIAL.split())
    assert "NOTIFICATION 24/RC-1/TRT/DSC/2024, DT:29.02.2024" in flat and "through DSC-2024" in flat
    assert "TEACHER RECRUITMENT TEST (TRT) - 2023 SCHEME OF EXAMINATION AND SYLLABUS TO THE POST OF SECONDARY GRADE TEACHER" in flat
    assert "dbefbd3491df1e1e19848f4c4dd93e3dfeaf41fb7e1ca906e8104f57ede5d185" in OFFICIAL            # bulletin PDF
    assert "9dbe24317cb0aac6e22eae1e92fd3d51ac8ae0d8dc9c848d60449b738f8f9e44" in OFFICIAL            # syllabus PDF
    assert "Downloaded 2026-12-05" in OFFICIAL and "Total 160 80" in flat
    assert all(a in SYLLABUS for a, _ in FIXES)                                                      # every fix is a real misprint


def test_every_official_item_is_in_the_kit_in_order():
    for section, prefix, start, end in PARTS:
        official = _tokens(_official(start, end))
        kit = _tokens(" \n ".join(_kit(section, prefix)))
        assert len(official) > 20, (section, prefix)
        assert _first_missing(official, kit) is None, (section, prefix, _first_missing(official, kit))


def test_nothing_is_added_to_the_official_text():
    for section, prefix, start, end in PARTS:
        official = set(_tokens(_official(start, end) + " " + (prefix or "") + " geography history civics economics"))
        extra = [w for w in _tokens(" ".join(_kit(section, prefix))) if w not in official]
        assert not extra, (section, prefix, extra[:20])
    covered = sum(len(_kit(s, p)) for s, p, _, _ in PARTS)
    telugu = len(SECTIONS["Part III: Language-I (Indian Languages): Telugu"]["topics"]) + len(
        _kit("Part VIII: Teaching Methodology (Strategy Papers)", "Telugu: "))
    assert covered + telugu + 1 == sum(len(s["topics"]) for s in SECTIONS.values())   # +1 = Part I, which has no syllabus


def test_item_counts_match_the_official_numbering():
    assert len(_kit("Part II: Perspectives in Education", None)) == 31        # units I-VI: 2 + 4 + 5 + 5 + 6 + 9 items
    assert len(_kit("Part IV: Language-II (English)", None)) == 19
    block = _official("Part-IV: English-Content (Marks-9)", "Part-V: Mathematics")
    assert [int(n) for n in re.findall(r"^\x0c?(\d{1,2})\.\s", block, re.M)] == list(range(1, 20))
    assert len(_kit("Part VIII: Teaching Methodology (Strategy Papers)", "English: ")) == 14
    assert len(_kit("Part VIII: Teaching Methodology (Strategy Papers)", "Science: ")) == 6
    assert len(_kit("Part VIII: Teaching Methodology (Strategy Papers)", "Social Studies: ")) == 6


def test_part_one_has_no_official_syllabus_and_the_kit_says_so():
    assert re.search(r"Part – I\s+General Knowledge and Current Affairs \(Marks: 10\)\s+Part – II", SYLLABUS)
    assert SECTIONS["Part I: General Knowledge & Current Affairs"]["topics"] == [
        "General Knowledge and Current Affairs (the official syllabus lists no topics for this part)"]


def test_telugu_items_match_the_official_count_and_latin_words():
    content = SYLLABUS[SYLLABUS.index("Telugu - Content"):SYLLABUS.index("Language I - Hindi")]
    assert re.findall(r"^(\d)\.\s", content, re.M) == ["1", "2", "3", "4"] and "A)" in content and "B)" in content
    assert len(SECTIONS["Part III: Language-I (Indian Languages): Telugu"]["topics"]) == 5        # item 4 = A) vocabulary + B) grammar
    method = SYLLABUS[SYLLABUS.index("Methodology - TELUGU"):SYLLABUS.index("Methodology - Hindi")]
    kit = _kit("Part VIII: Teaching Methodology (Strategy Papers)", "Telugu: ")
    assert re.findall(r"^(\d)\.\s", method, re.M) == ["1", "2", "3", "4", "5", "6"] and len(kit) == 6
    for words, n in (("(M.L.Ls)", 1), ("Academic Standards", 1), ("Language skills", 2)):
        assert words.replace(" ", "") in method.replace(" ", "") and words in kit[n]
    # the other Language-I options are in the official PDF but not in this kit
    for other in ("Language I - Hindi", "Language I - Kannada", "Language I - Marati", "Language I - Tamil", "Language I – Bengali"):
        assert other in SYLLABUS
    assert not any(re.search(r"\b(Hindi|Kannada|Marathi|Marati|Tamil|Bengali|Urdu)\b", t) for s in SECTIONS.values() for t in s["topics"])


def test_paper_and_marks_match_the_official_scheme():
    flat = " ".join(SYLLABUS.split())
    assert [p["name"] for p in SHEET["papers"]] == ["Written Test (CBT) for the post of Secondary Grade Teacher"]
    got = [(s["questions"], s["marks"]) for s in SECTIONS.values()]
    assert got == [(20, 10), (20, 10), (18, 9), (18, 9), (18, 9), (18, 9), (18, 9), (30, 15)]
    assert sum(q for q, _ in got) == 160 and sum(m for _, m in got) == 80 and "Total 160 80" in flat
    for row in (r"1\. - 20 10 & Current Affairs", r"2\. Syllabus as notified 20 10 Education", r"3\. 18 9 Languages\)",
                r"4\. abilities-standard upto Secondary 18 9 \(English\)", r"5\. Mathematics classes I to VIII with difficulty 18 9",
                r"6\. Science \* standard as well as linkages upto 18 9", r"7\. Social Studies \*\* 18 9",
                r"8\. Methodology D\.Ed- T\.S Syllabus 30 15"):
        assert re.search(row, flat), row
    assert list(SECTIONS) == ["Part I: General Knowledge & Current Affairs", "Part II: Perspectives in Education",
                              "Part III: Language-I (Indian Languages): Telugu", "Part IV: Language-II (English)",
                              "Part V: Mathematics (content)", "Part VI: Science (content)", "Part VII: Social Studies (content)",
                              "Part VIII: Teaching Methodology (Strategy Papers)"]


def test_pattern_says_only_what_the_bulletin_states():
    flat, pattern = " ".join(BODY.split()), SHEET["pattern"]
    assert not re.search(r"negative mark|wrong answer|deducted|deduction|penalt|0\.25|1/4|objective type questions|multiple choice|\bOMR\b", flat, re.I)
    assert not re.search(r"0\.25|1/4|negative|per wrong|half a mark|objective|multiple|OMR", pattern, re.I)
    assert "no rule on marks for wrong answers" in pattern
    for said, source in (("Computer Based Test (CBT)", "Written Test (CBT):-The Computer Based Test shall be conducted online"),
                         ("2 hours 30 minutes", "Duration: 2 Hours & 30 Minutes"), ("160 questions for 80 marks", "Total 160 80"),
                         ("TET score counts for the other 20 marks (total 100)", "The total marks shall be 100, out of which 80 marks shall be for the Written Test (DSC-2024) and remaining 20 marks (20%) Weightage for Marks obtained in TSTET / APTET / CTET"),
                         ("bilingual", "The question paper will be in the bilingual language with concerned medium and English"),
                         ("DSC-2024", "through DSC-2024")):
        assert said in pattern and source in flat, said


def test_sources_are_the_official_site_and_documents():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://schooledu.telangana.gov.in" and SHEET["checked"] == "2026-12-05"
    assert "https://schooledu.telangana.gov.in" in " ".join(BODY.split())          # the bulletin itself names this website
    assert len(SHEET["sources"]) >= 3 and all(u.startswith("https://tgdsc.aptonline.in/tgdsc/") for u in SHEET["sources"][1:])
    for u in SHEET["sources"][2:]:
        assert u in OFFICIAL
