"""SSC MTS and Havaldar: every kit row is an item of the Commission's own Notice, and every syllabus item of the Notice is a kit row.

Source: research/official/ssc-mts-official-2025.txt = SSC Notice "Multi-Tasking (Non-Technical) Staff and Havaldar (CBIC & CBN)
Examination, 2025", F.No.- E/15/2025-C-2 SECTION, put on ssc.gov.in on 26-06-2025 (Para 14 scheme, indicative syllabus and PET/PST,
Para 18 mode of selection), downloaded 5 Dec 2026; the PDF's sha256 is in that file's header. On 5 Dec 2026 the Commission's
notice board had no Notice for the 2026 examination, so this is the latest one.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ssc-mts-official-2025.txt").read_text(encoding="utf-8")
HEAD, BODY = OFFICIAL.split("\n\n", 1)
FLAT = " ".join(re.sub(r"Page \d+ of 87", " ", BODY).split())                     # the PDF's page footers cut some items in two
SHEET = json.loads((ROOT / "exam-kits/exams/ssc-mts.json").read_text(encoding="utf-8"))
SECTIONS = {s["name"]: s for p in SHEET["papers"] for s in p["sections"]}
PET_PST = "Physical Efficiency Test (PET)/ Physical Standard Test (PST) for the post of Havaldar in CBIC and CBN"
NUMBER = r"\d+(?:\.\d+)?"
# Words of Para 14.6.4 that are its sentence frame, not a syllabus item.
FRAME = "candidates understanding of the and etc to test may be given question based on asked a"


def _key(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def _words(s):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.sub(r"[^a-z0-9]+", " ", s.lower()).split()}


def _para(start, end):
    i = FLAT.index(start + " "); return FLAT[i + len(start):FLAT.index(end + " ", i)].strip()


def _list(para, after):
    items = [x.strip(" .") for x in para[para.index(after) + len(after):].split(", ")]
    return [re.sub(r" etc$", "", x) for x in items if x != "etc"]          # both lists end in "etc.": the Notice names nothing more


def test_official_text_is_the_latest_mts_and_havaldar_notice():
    assert "F.No.- E/15/2025-C-2 SECTION" in HEAD and "uploaded on https://ssc.gov.in on 26-06-2025" in HEAD
    assert "no notice for the 2026 examination has been issued" in HEAD and "The whole notice board (739 entries, newest 04-12-2026) was read on 2026-12-05" in HEAD
    assert re.search(r"\nPDF sha256: [0-9a-f]{64}\n", HEAD) and "\nDownloaded: 2026-12-05\n" in HEAD
    assert "\nURL: " + SHEET["sources"][-1] + "\n" in HEAD and SHEET["sources"][0] == SHEET["official_url"] == "https://ssc.gov.in"
    assert SHEET["sources"][1] == "https://ssc.gov.in/home/notice-board" and len(SHEET["sources"]) == 3 and SHEET["checked"] == "2026-12-05"
    assert "Multi-Tasking (Non-Technical) Staff and Havaldar (CBIC & CBN) Examination, 2025" in FLAT and "F.No.- E/15/2025-C-2 SECTION -The Staff Selection Commission" in FLAT
    assert "Page 19 of 87" in BODY and "14.6 Indicative Syllabus for Computer Based Examination:" in FLAT
    rules = [line for line in HEAD.splitlines() if line.startswith(("Negative marking, as the Notice states it:", "Exam mode, as the Notice states it:"))]
    quotes = [q for line in rules for q in re.findall(r'"([^"]+)"', line)]
    assert len(rules) == 2 and len(quotes) == 4 and all(_key(q) in _key(FLAT) for q in quotes), quotes          # the header quotes the Notice word for word


def test_session1_topics_are_the_official_items_one_for_one():
    want = {"Numerical and Mathematical Ability": (_list(_para("14.6.1", "14.6.2"), "problems relating to "), 18),
            "Reasoning Ability and Problem Solving": (_list(_para("14.6.2", "14.6.3"), "broadly based on "), 10)}
    for section, (official, count) in want.items():
        kit = SECTIONS[section]["topics"]
        assert len(official) == count and [_key(o) for o in official] == [_key(k) for k in kit], (section, official, kit)


def test_session2_topics_are_the_official_paragraphs():
    para = _para("14.6.3", "14.6.4"); kit = SECTIONS["General Awareness"]["topics"]
    official = para[para.index("will be on ") + len("will be on "):]
    assert official == "Social Studies (History, Geography, Art and Culture, Civics, Economics), General Science and Environmental studies up to 10th Standard."
    assert kit == ["Social Studies: " + x for x in ("History", "Geography", "Art and Culture", "Civics", "Economics")] + ["General Science", "Environmental studies up to 10th Standard"]
    para = _para("14.6.4", "14.6.5"); kit = SECTIONS["English Language and Comprehension"]["topics"]
    official = para[para.index(": ") + 2:]
    assert [k.split(": ")[1] for k in kit[:6]] == ["vocabulary", "grammar", "sentence structure", "synonyms", "antonyms", "its correct usage"]
    assert "basics of English Language, its vocabulary, grammar, sentence structure, synonyms, antonyms and its correct usage, etc." in official
    assert all(k.startswith("Basics of English Language: ") for k in kit[:6]) and kit[6].startswith("Comprehension: ") and len(kit) == 7
    assert _words(official) - _words(FRAME) <= _words(" ".join(kit)), _words(official) - _words(FRAME) - _words(" ".join(kit))
    assert _words(" ".join(kit)) - {"with"} <= _words(official), _words(" ".join(kit)) - _words(official)


def test_pet_pst_rows_say_only_what_para_14_7_says():
    para = _para("14.7", "14.7.4"); paper = SHEET["papers"][2]; kit = paper["sections"][0]["topics"]
    assert paper["name"] == PET_PST and _key(PET_PST) in _key(FLAT) and len(kit) == 3
    assert "Walking 1600 meters in 15 1 Km in 20 minutes minutes." in para and "Male 1600 meters in 15 minutes; Female 1 Km in 20 minutes" in kit[0]
    for t in kit:
        assert set(re.findall(NUMBER, t)) <= set(re.findall(NUMBER, para)), t
        assert _words(t) - {"scheduled"} <= _words(para), _words(t) - _words(para)        # the Notice prints "Schedule Tribes"
    assert sorted(re.findall(NUMBER, kit[1])) == sorted(["157.5", "5", "81", "5"]) and sorted(re.findall(NUMBER, kit[2])) == sorted(["152", "2.5", "48", "2"])
    assert "157.5 cms. (relaxable by 5 cms." in para and "Chest-81 cms. (fully expanded" in para and "minimum expansion of 5 cms.)" in para
    assert "152 cms. (relaxable by 2.5 Cms" in para and "48 kg (relaxable by 2 Kg" in para


def test_every_row_uses_only_the_notice_s_words_and_no_row_repeats():
    rows = [t for s in SECTIONS.values() for t in s["topics"]]
    assert len(rows) == len(set(rows)) == 45
    extra = {t: _words(t) - _words(FLAT) - {"scheduled", "with"} for t in rows if _words(t) - _words(FLAT) - {"scheduled", "with"}}
    assert not extra, extra
    for word in ("blood", "venn", "polity", "current affairs", "mensuration", "syllogism"):               # coaching-site items the Notice never names
        assert not re.search(word, FLAT, re.I) and not any(word in t.lower() for t in rows), word


def test_papers_questions_and_marks_match_the_scheme():
    assert [p["name"] for p in SHEET["papers"]] == ["Session-I", "Session-II", PET_PST]
    table = " ".join(BODY[BODY.index("14.5 Computer Based Examination:"):BODY.index("14.5.1 ")].split())
    for marker in ("Session-I 45 Minutes", "I Numerical and 20/60", "II Reasoning Ability and 20/60", "Session-II 45 Minutes", "I General Awareness 25/75", "II English Language and 25/75"):
        assert marker in table, marker
    assert "Number of Time Duration" in table and "Questions/ Maximum" in table                           # the column "Number of Questions/ Maximum Marks"
    got = [[(s["name"], s["questions"], s["marks"]) for s in p["sections"]] for p in SHEET["papers"]]
    assert got[0] == [("Numerical and Mathematical Ability", 20, 60), ("Reasoning Ability and Problem Solving", 20, 60)]
    assert got[1] == [("General Awareness", 25, 75), ("English Language and Comprehension", 25, 75)]
    assert got[2] == [("PET/ PST standards (Havaldar only)", None, None)]
    for name in ("14.6.1 Numerical and Mathematical Ability:", "14.6.2 Reasoning Ability and Problem Solving:", "14.6.3 General Awareness:", "14.6.4 English Language and Comprehension:"):
        assert name in FLAT, name


def test_pattern_claims_only_what_the_notice_states():
    p = SHEET["pattern"]
    assert "There will be no negative marking in Session-I. In Session-II, there will be negative marking of one mark for each wrong answer." in FLAT
    session1, session2 = p[p.index("Session-I:"):p.index("Session-II:")], p[p.index("Session-II:"):]
    assert "no negative marking" in session1 and "per wrong" not in session1 and "−1 per wrong answer" in session2 and "no negative" not in session2
    assert re.search(r"no negative", p, re.I) and re.search(r"[−-]\s?(?:0\.\d+|1/3|1)\s+per wrong", p)       # mixed rule: the app must not show one rule for the whole exam
    assert not re.search(r"OMR|0\.25|0\.50|1/3", p) and p.startswith("Computer-based")
    assert "14.1 For the post of MTS, the examination will consist of a Computer Based Examination (CBE)" in FLAT
    assert "Session-I and Session-II, on the same day and both the Sessions will be mandatory." in FLAT and "two Sessions on the same day, both mandatory" in p
    assert "The candidates will get 45 minutes to complete Session-I." in FLAT and "Session-II will also be for 45 minutes" in FLAT and p.count("45 minutes") == 2
    assert "performance in Session-II would be evaluated only if a candidate qualifies in Session-I" in FLAT and "evaluated only if the candidate qualifies in Session-I" in p
    assert "The merit list would be prepared solely based on performance in Session-II." in FLAT and "based solely on Session-II" in p
    assert "for the post of Havaldar, the examination will consist of CBE and Physical Efficiency Test (PET)/Physical Standard Test (PST)" in FLAT and "Havaldar also has PET/ PST" in p
    numbers = sorted(re.findall(NUMBER, p))
    assert numbers == sorted(["2025", "2026", "5", "2026", "20", "60", "20", "60", "45", "25", "75", "25", "75", "45", "1"]), numbers
