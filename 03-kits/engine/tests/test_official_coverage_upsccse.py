"""UPSC Civil Services: every kit row is a line of the Commission's own Notice, and every common syllabus line is a kit row.

Source: research/official/upsc-cse-official-2026.txt = UPSC Examination Notice No. 05/2026-CSE dated 04.02.2026
(Civil Services Examination, 2026), Appendix I: Section I Plan of Examination, Section II Scheme and Subjects,
Section III Syllabi Part A (Preliminary) and Part B (Main, qualifying papers and Paper-I to Paper-V),
downloaded 5 Dec 2026 from upsc.gov.in; the PDF's sha256 is in that file's header.
The syllabi of the optional subjects (Paper-VI and Paper-VII) are not in the kit and the kit says so.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/upsc-cse-official-2026.txt").read_text(encoding="utf-8")
HEAD, BODY = OFFICIAL.split("===== EXTRACT 1", 1)
FLAT = " ".join(re.sub(r"(?m)^\s*\d{1,3}\s*$", " ", BODY).split())             # page numbers on their own lines dropped
SHEET = json.loads((ROOT / "exam-kits/exams/upsc-cse.json").read_text(encoding="utf-8"))
SEC = {s["name"]: s for p in SHEET["papers"] for s in p["sections"]}
BULLET = ""                                                              # the bullet of the PDF, kept by pdftotext
NOTICE_URL = "https://www.upsc.gov.in/uploads/2026/05/Civil-Services-Preliminary-Examination-2026-Notice-E.pdf"

P1, P2 = "Paper I (General Studies Paper-I)", "Paper II (General Studies Paper-II, qualifying)"
LANG_A, LANG_B, ESSAY = "Paper-A: Indian Language (qualifying)", "Paper-B: English (qualifying)", "Paper-I: Essay"
GS1 = "Paper-II: General Studies-I (Indian Heritage and Culture, History and Geography of the World and Society)"
GS2 = "Paper-III: General Studies-II (Governance, Constitution, Polity, Social Justice and International relations)"
GS3 = "Paper-IV: General Studies-III (Technology, Economic Development, Bio-diversity, Environment, Security and Disaster Management)"
GS4 = "Paper-V: General Studies-IV (Ethics, Integrity and Aptitude)"
OPTIONAL, INTERVIEW = "Paper-VI and Paper-VII: Optional Subject (syllabus not in this kit)", "Interview/Personality Test"

# kit section -> (start marker, end marker) of its bulleted syllabus in the Notice, and the official unit count
BULLETED = {
    P1: ("Paper I - (200 marks)", "Paper II-(200 marks)", 7),
    P2: ("Paper II-(200 marks)", "Note 1:", 6),
    GS1: ("General Studies-I: Indian Heritage", "General Studies- II: Governance", 12),
    GS2: ("General Studies- II: Governance", "General Studies-III: Technology", 20),
    GS3: ("General Studies-III: Technology", "General Studies- IV: Ethics", 20),
    GS4: ("General Studies- IV: Ethics", "PAPER-VI & PAPER VII", 8),
}
# Words of the Notice that are the sentence frame of a unit, not a syllabus item ("Indian culture will cover ...",
# "History of the world will include ..."). Every other official word must be in the kit rows of that unit.
FRAME = {GS1: {"will", "cover", "include"}}


def _words(s):
    return set(re.findall(r"[a-z0-9]+", s.lower().replace("’", "").replace("'", "").replace("&", " and ")))


def _slice(a, b):
    i = BODY.index(a, BODY.index("SECTION III: SYLLABI FOR THE EXAMINATION"))
    return BODY[i:BODY.index(b, i + len(a))]


def _units(name):
    a, b, _ = BULLETED[name]
    text = re.sub(r"(?m)^\s*(\d{1,3}|PAPER-[IV]+)\s*$", " ", _slice(a, b))     # page numbers and the centred PAPER-x headings
    units = [" ".join(u.split()) for u in text.split(BULLET)[1:]]
    # General Studies-IV opens with a bulleted paragraph about the paper ("... The following broad areas will be covered:")
    return [u for u in units if not u.startswith("This paper will include questions")]


def test_official_text_is_the_cse_2026_notice():
    assert "PDF sha256: f68a7de905ff05c6ab76c6bc03ddd5ee2b835e5150f46c8760fd6eb4df82dce2" in HEAD
    assert NOTICE_URL in HEAD and "Downloaded: 2026-12-05" in HEAD
    assert "EXAMINATION NOTICE NO 05/2026-CSE DATE: 04.02.2026" in FLAT and "CIVIL SERVICES EXAMINATION, 2026" in FLAT
    for line in ("APPENDIX I SECTION I: PLAN OF EXAMINATION", "SECTION II: Scheme and Subjects for the Preliminary and Main Examination",
                 "SECTION III: SYLLABI FOR THE EXAMINATION", "Part A—Preliminary Examination", "Part B—Main Examination",
                 "C. Interview/Personality Test", "PAPER-VI & PAPER VII Optional Subject Papers I & II"):
        assert line in FLAT, line
    assert "AGRICULTURE" not in BODY                                            # the optional syllabi are not in the file ...
    assert "Paper-VI and Paper-VII" in HEAD and "Not in this file" in HEAD      # ... and its header says so


def test_kit_papers_and_sections_are_the_official_ones_in_order():
    assert [p["name"] for p in SHEET["papers"]] == ["Civil Services (Preliminary) Examination", "Civil Services (Main) Examination",
                                                    "Interview/Personality Test"]
    assert list(SEC) == [P1, P2, LANG_A, LANG_B, ESSAY, GS1, GS2, GS3, GS4, OPTIONAL, INTERVIEW]
    for line in ("Civil Services (Preliminary) Examination (Objective Type)", "Civil Services (Main) Examination (Written and Interview/Personality Test)",
                 "General Studies Paper-I of Civil Services (Preliminary) Examination", "General Studies Paper-II of the Civil Services (Preliminary) Examination",
                 "General Studies-I: Indian Heritage and Culture, History and Geography of the World and Society.",
                 "General Studies- II: Governance, Constitution, Polity, Social Justice and International relations.",
                 "General Studies-III: Technology, Economic Development, Bio diversity, Environment, Security and Disaster Management",
                 "General Studies- IV: Ethics, Integrity and Aptitude"):
        assert line in FLAT, line


def test_every_official_unit_is_one_to_three_kit_rows_and_no_row_is_extra():
    for name, (_, _, count) in BULLETED.items():
        units, rows, at = _units(name), SEC[name]["topics"], 0
        assert len(units) == count, (name, len(units))
        for u in units:
            want = _words(u) - FRAME.get(name, set())
            for k in (1, 2, 3):
                if _words(" ".join(rows[at:at + k])) == want:
                    at += k
                    break
            else:
                raise AssertionError(f"{name}: no kit rows from #{at + 1} equal the official unit: {u[:90]}")
        assert at == len(rows), f"{name}: kit rows not in the Notice: {rows[at:]}"


def test_qualifying_language_papers_are_the_official_lists_one_for_one():
    text = _slice("QUALIFYING PAPERS ON INDIAN LANGUAGES AND ENGLISH", "Note 1:")
    english, indian = text.split("Indian Languages:—")
    items = lambda t: [_words(m.group(1)) for m in re.finditer(r"(?m)^\((?:i|ii|iii|iv|v)\)\s+(.+?)\.?\s*$", t)]
    assert items(english) == [_words(t) for t in SEC[LANG_B]["topics"]] and len(SEC[LANG_B]["topics"]) == 4
    assert items(indian) == [_words(t) for t in SEC[LANG_A]["topics"]] and len(SEC[LANG_A]["topics"]) == 5
    assert "The papers on Indian Languages and English will be of Matriculation or equivalent standard and will be of qualifying nature only." in FLAT


def test_essay_and_interview_rows_use_only_the_notice_words():
    essay = _slice("Essay: Candidates may be required", "PAPER-II")
    row = SEC[ESSAY]["topics"]
    assert len(row) == 1 and not _words(row[0]) - _words(essay)
    assert _words(essay) - _words(row[0]) <= {"candidates", "may", "required", "they", "expected", "their"}     # sentence frame only
    i = BODY.index("C. Interview/Personality Test")
    talk = BODY[i:BODY.index("SECTION III: SYLLABI FOR THE EXAMINATION", i)]
    for t in SEC[INTERVIEW]["topics"]:
        assert not _words(t) - _words(talk), (t, sorted(_words(t) - _words(talk)))
    rows = " ".join(SEC[INTERVIEW]["topics"]).lower()
    for q in ("mental alertness", "critical powers of assimilation", "clear and logical exposition", "balance of judgement",
              "variety and depth of interest", "ability for social cohesion and leadership", "intellectual and moral integrity",
              "matters of general interest", "interest in current affairs", "modern currents of thought", "new discoveries"):
        assert q in rows and q in " ".join(talk.split()).lower(), q


def test_optional_papers_are_named_but_not_covered():
    assert [t.split(" (")[0] for t in SEC[OPTIONAL]["topics"]] == ["Optional Subject - Paper 1", "Optional Subject - Paper 2"]
    assert all("not in this kit" in t for t in SEC[OPTIONAL]["topics"]) and "not in this kit" in SHEET["pattern"]
    everything = " ".join(t for s in SEC.values() for t in s["topics"]).lower()
    assert not [w for w in ("anthropology", "sociology", "zoology", "veterinary", "literature of") if w in everything]


def test_marks_match_the_official_scheme():
    assert "The Examination shall comprise of two compulsory Papers of 200 marks each." in FLAT
    assert "Paper I - (200 marks) Duration: Two hours" in FLAT and "Paper II-(200 marks) Duration: Two hours" in FLAT
    assert (SEC[P1]["marks"], SEC[P2]["marks"]) == (200, 200)
    for name, line in ((LANG_A, "Eighth Schedule to the Constitution). 300 Marks"), (LANG_B, "Paper-B English 300 Marks"),
                       (ESSAY, "Paper-I Essay 250 Marks"), (GS1, "General Studies-I 250 Marks"), (GS2, "General Studies -II 250 Marks"),
                       (GS3, "General Studies -III 250 Marks"), (GS4, "General Studies -IV 250 Marks")):
        assert line in FLAT and SEC[name]["marks"] == int(re.search(r"(\d+) Marks$", line).group(1)), name
    assert "Optional Subject - Paper 1 250 Marks" in FLAT and "Optional Subject - Paper 2 250 Marks" in FLAT and SEC[OPTIONAL]["marks"] == 500
    merit = sum(SEC[n]["marks"] for n in (ESSAY, GS1, GS2, GS3, GS4, OPTIONAL))
    assert "Sub Total (Written test) 1750 Marks" in FLAT and merit == 1750
    assert "Personality Test 275 Marks" in FLAT and SEC[INTERVIEW]["marks"] == 275
    assert "Grand Total 2025 Marks" in FLAT and merit + SEC[INTERVIEW]["marks"] == 2025
    assert [sum(s["marks"] for s in p["sections"]) for p in SHEET["papers"]] == [400, 600 + 1750, 275]


def test_number_of_questions_is_not_stated_so_the_kit_gives_none():
    assert not re.search(r"\b\d+\s+questions\b|number of questions", FLAT, re.I)
    assert all(s["questions"] is None for s in SEC.values())
    assert "does not state the number of questions" in SHEET["pattern"] and "state the number of questions" in HEAD


def test_pattern_claims_only_what_the_notice_states():
    pat = SHEET["pattern"]
    for claim, line in (
            ("2 objective-type (multiple choice) papers", "two papers of Objective type (multiple choice questions) and carry a maximum of 400 marks"),
            ("200 marks and two hours each", "each will be of two hours duration"),
            ("one-third (0.33) of a question's marks is deducted for each wrong answer", "one-third (0.33) of the marks assigned to that question will be deducted as penalty"),
            ("General Studies Paper-II is qualifying (minimum 33%)", "will be a qualifying paper with minimum qualifying marks fixed at 33%"),
            ("9 conventional essay-type papers", "9 papers of conventional essay type"),
            ("three hours each", "Each paper will be of three hours duration."),
            ("qualifying at 25%", "attain 25% marks in ‘Indian Language’ and 25% in English as minimum qualifying standards"),
            ("Papers I to VII, 250 marks each (1750)", "Sub Total (Written test) 1750 Marks"),
            ("Interview/Personality Test 275", "The Interview/Personality Test will carry 275 marks (with no minimum qualifying marks)."),
            ("Grand Total 2025", "Grand Total 2025 Marks")):
        assert claim in pat and line in FLAT, claim
    assert set(re.findall(r"\d+(?:\.\d+)?", pat)) == {"2026", "2", "200", "0.33", "33", "9", "300", "25", "250", "1750", "275", "2025"}
    assert not re.search(r"OMR|offline|computer|CSAT|−|1/3|\b100\b|\b80\b", pat)      # none of these is in the Notice text
    assert not re.search(r"\bOMR\b|offline|computer[- ]based|CSAT", BODY, re.I)


def test_sources_are_official_and_dated():
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://upsc.gov.in" and NOTICE_URL in SHEET["sources"]
    assert len(SHEET["sources"]) >= 3 and all(re.match(r"https://(www\.)?upsc\.gov\.in(/|$)", u) for u in SHEET["sources"])
    assert SHEET["checked"] == "2026-12-05"
    rows = [(p["name"], s["name"], t) for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]
    assert len(rows) == len(set(rows)) == 101
