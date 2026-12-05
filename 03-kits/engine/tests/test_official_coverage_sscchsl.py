"""SSC CHSL: every kit row is an item of the Commission's own Notice, and every syllabus item of the Notice is a kit row.

Source: research/official/ssc-chsl-official-2026.txt = SSC Notice "Combined Higher Secondary (10+2) Level Examination, 2026",
F. No. HQ-C1102/5/2026-C-1, put on ssc.gov.in on 07-09-2026 (Para 13 scheme + indicative syllabus, Para 17 mode of selection),
downloaded 5 Dec 2026; the PDF's sha256 is in that file's header.
Tier-I rows come from Para 13.10, Tier-II rows from Para 13.11 (+ 13.9.13 for the Skill Test/ Typing Test).
A Tier-II row that repeats a Tier-I item word for word carries " (Tier-II)" so that no two rows of the kit read the same.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ssc-chsl-official-2026.txt").read_text(encoding="utf-8")
HEAD, BODY = OFFICIAL.split("\n\n", 1)
FLAT = " ".join(re.sub(r"Page \d+ of 88", " ", BODY).split())                     # the PDF's page footers cut some items in two
SHEET = json.loads((ROOT / "exam-kits/exams/ssc-chsl.json").read_text(encoding="utf-8"))
SECTIONS = {s["name"]: s for p in SHEET["papers"] for s in p["sections"]}
ROMAN = r"(?:^|\s)(?:i|ii|iii|iv|v|vi|vii)\.\s+(?=[A-Z])"
# Words of a General Awareness / comprehension paragraph that are its sentence frame, not a syllabus item.
FRAME = "questions are designed to test the also will include relating him them his their s of a an be should to given asked those on or and one other"


def _key(s):
    return re.sub(r"[^a-z0-9]+", "", s.replace("²", "2").lower())


def _words(s):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.sub(r"[^a-z0-9]+", " ", s.replace("²", "2").lower()).split()}


def _para(start, end):
    i = FLAT.index(start + " "); return FLAT[i + len(start):FLAT.index(end + " ", i)].strip()


def _rows(section):
    return [re.sub(r" \(Tier-II\)$", "", t) for t in SECTIONS[section]["topics"]]


def _list(para, after):
    items = [x.strip(" .") for x in para[para.index(after) + len(after):].split(", ")]
    if items[-2:] == ["Other sub-topics", "if any"] or [_key(x) for x in items[-2:]] == ["othersubtopics", "ifany"]:
        items = items[:-2]                                      # "Other sub-topics, if any": the Notice names none, so there is nothing to list
    return items


def _units(para):
    return [u.strip(" .") for u in re.split(ROMAN, para[para.index(":") + 1:]) if u.strip()]


def test_official_text_is_the_chsl_2026_notice():
    assert "F. No. HQ-C1102/5/2026-C-1" in HEAD and "uploaded on https://ssc.gov.in on 07-09-2026" in HEAD
    assert re.search(r"\nPDF sha256: [0-9a-f]{64}\n", HEAD) and "\nDownloaded: 2026-12-05\n" in HEAD
    assert "\nURL: " + SHEET["sources"][-1] + "\n" in HEAD and SHEET["sources"][0] == SHEET["official_url"] == "https://ssc.gov.in"
    assert SHEET["sources"][1] == "https://ssc.gov.in/home/notice-board" and len(SHEET["sources"]) == 3 and SHEET["checked"] == "2026-12-05"
    assert "Combined Higher Secondary (10+2) Level Examination, 2026" in FLAT and "F. No. HQ-C1102/5/2026-C-1: Staff Selection Commission" in FLAT
    assert "Page 16 of 88" in BODY and "13.10 Indicative Syllabus (Tier-I):" in FLAT and "13.11 Indicative Syllabus (Tier-II):" in FLAT
    rules = [line for line in HEAD.splitlines() if line.startswith(("Negative marking, as the Notice states it:", "Exam mode, as the Notice states it:"))]
    quotes = [q for line in rules for q in re.findall(r'"([^"]+)"', line)]
    assert len(rules) == 2 and len(quotes) == 5 and all(_key(q) in _key(FLAT) for q in quotes), quotes          # the header quotes the Notice word for word


def test_list_sections_are_the_official_items_one_for_one():
    want = {"English Language (Basic Knowledge)": (_list(_para("13.10.1", "13.10.2"), "English Language: "), 14),
            "General Intelligence": (_list(_para("13.10.2", "13.10.3"), "include questions on "), 24),
            "Section-I B: Reasoning and General Intelligence": (_list(_para("13.11.2", "13.11.3"), "include questions on "), 24)}
    for section, (official, count) in want.items():
        kit = _rows(section)
        assert len(official) == count and [_key(o) for o in official] == [_key(k) for k in kit], (section, official, kit)


def test_unit_sections_are_the_official_units_one_for_one():
    want = {"Quantitative Aptitude (Basic Arithmetic Skill)": (_units(_para("13.10.3", "13.10.4")), 7),
            "Section-I A: Mathematical Abilities": (_units(_para("13.11.1", "13.11.2")), 7),
            "Section-III: Computer Knowledge Test": (_units(_para("13.11.5", "13.11.6")), 4)}
    for section, (official, count) in want.items():
        kit = _rows(section)
        assert len(official) == count and [_key(o) for o in official] == [_key(k) for k in kit], (section, official, kit)
    assert "standard deviation" in SECTIONS["Section-I A: Mathematical Abilities"]["topics"][-1]          # Tier-II only
    assert not any("probabilit" in t or "deviation" in t for t in SECTIONS["Quantitative Aptitude (Basic Arithmetic Skill)"]["topics"])


def test_tier2_english_is_the_official_paragraph():
    para = _para("13.11.3", "13.11.4"); kit = _rows("Section-II A: English Language and Comprehension")
    first, rest = para[para.index(": ") + 2:].split("; ", 1)
    items, comprehension = rest.split(" To test comprehension, ", 1)
    assert _words(first) - {"and"} == _words(" ".join(kit[:4])) - {"and"}                                 # vocabulary ... correct usage
    official = [x.strip(" .") for x in items.split(", ")]
    assert len(official) == 14 and [_key(o) for o in official[:-1]] == [_key(k) for k in kit[4:17]] and len(kit) == 18
    assert kit[17].startswith(official[-1] + ": ")                                                         # Comprehension Passage
    assert _words(comprehension) - _words(FRAME) <= _words(kit[17]) and _words(kit[17]) <= _words(para), (_words(comprehension) - _words(FRAME) - _words(kit[17]))


def test_general_awareness_is_the_official_paragraph():
    for section, (a, b) in {"General Awareness": ("13.10.4", "13.10.5"), "Section-II B: General Awareness": ("13.11.4", "13.11.5")}.items():
        para = _para(a, b); para = para[para.index(": ") + 2:]; kit = _rows(section)
        assert len(kit) == 3 == para.count(". ") + 1
        assert _words(para) - _words(FRAME) <= _words(" ".join(kit)), (section, _words(para) - _words(FRAME) - _words(" ".join(kit)))
        assert _words(" ".join(kit)) <= _words(para), (section, _words(" ".join(kit)) - _words(para))            # and adds nothing


def test_skill_test_rows_say_only_what_para_13_9_13_says():
    para = FLAT[FLAT.index("13.9.13 Section-IV"):FLAT.index("13.10 Indicative Syllabus")]; kit = SECTIONS["Section-IV: Skill Test/ Typing Test"]["topics"]
    assert [t[:6] for t in kit] == ["Part A", "Part B", "Part C"]
    for t, facts in zip(kit, (["15000", "15 minutes", "3700-4000"], ["8,000", "15 minutes", "2000-2200"], ["35 words per minute", "30 words per minute", "Mangal Font", "10 minutes"])):
        for fact in facts:
            assert fact in t and _key(fact) in _key(para), (t, fact)
        assert set(re.findall(r"\d[\d,.-]*\d|\d", t)) <= set(re.findall(r"\d[\d,.-]*\d|\d", para)), t
    assert "Skill Test/ Typing Test will be of qualifying nature" in para


def test_every_row_uses_only_the_notice_s_words_and_no_row_repeats():
    rows = [t for s in SECTIONS.values() for t in s["topics"]]
    assert len(rows) == len(set(rows)) == 107
    extra = {t: _words(t) - _words(FLAT) for t in rows if _words(t) - _words(FLAT)}
    assert not extra, extra
    for word in ("blood", "syllogism", "seating", "puzzle", "polity", "mirror"):                           # coaching-site items the Notice never names
        assert not re.search(word, FLAT, re.I) and not any(word in t.lower() for t in rows), word


def test_papers_questions_and_marks_match_the_scheme():
    assert [p["name"] for p in SHEET["papers"]] == ["Tier-I", "Tier-II"]
    tier1 = SHEET["papers"][0]["sections"]
    assert [s["name"] for s in tier1] == ["English Language (Basic Knowledge)", "General Intelligence", "Quantitative Aptitude (Basic Arithmetic Skill)", "General Awareness"]
    for s in tier1:                                                                                        # "Number of Questions/ Maximum Marks": 25/ 50 for each part
        assert (s["questions"], s["marks"]) == (25, 50) and re.search(re.escape(s["name"].split(" (")[0]) + r" 25/ 50", FLAT), s["name"]
    assert "(Basic Knowledge)" in FLAT and "(Basic Arithmetic Skill)" in FLAT
    tier2 = SHEET["papers"][1]["sections"]
    assert [s["name"] for s in tier2] == ["Section-I A: Mathematical Abilities", "Section-I B: Reasoning and General Intelligence",
                                          "Section-II A: English Language and Comprehension", "Section-II B: General Awareness",
                                          "Section-III: Computer Knowledge Test", "Section-IV: Skill Test/ Typing Test"]
    for name in ("A: Mathematical Abilities", "B: Reasoning and General Intelligence", "A: English Language and Comprehension", "B: General Awareness",
                 "Section-III: Computer Knowledge Test", "Section-IV: Skill Test/Typing Test"):
        assert name in FLAT, name                                                                          # Para 13.9.1
    assert [s["questions"] for s in tier2] == [30, 30, 40, 20, 15, None] and [s["marks"] for s in tier2] == [90, 90, 120, 60, 45, None]
    assert all(s["marks"] == 3 * s["questions"] for s in tier2[:5])                                        # the scheme table: 60*3 = 180, 60*3 = 180, 15*3 = 45
    table = BODY[BODY.index("13.9        Scheme of Tier-II Examination:"):BODY.index("13.9.1 Tier-II will include")]
    assert len(re.findall(r"60\*3", table)) == 2 and len(re.findall(r"= 180", table)) == 2 and len(re.findall(r"Total = 60", table)) == 2
    assert len(re.findall(r"15\*3", table)) == 1 and len(re.findall(r"= 45", table)) == 1
    assert re.search(r"\s30\n", table) and re.search(r"\s40 ", table) and re.search(r"\s20\n", table) and re.search(r"Knowledge Test\s+= 45", table)


def test_pattern_claims_only_what_the_notice_states():
    p = SHEET["pattern"]
    assert "−0.50 per wrong answer" in p and "There will be negative marking of 0.50 marks for each wrong answer." in FLAT
    assert "−1 per wrong answer in these three sections" in p
    assert "There will be negative marking of 1 mark for each wrong answer in Section-I, Section- II and Section-III." in FLAT
    assert not re.search(r"no negative|OMR|0\.25|1/3", p, re.I) and "the Notice gives no wrong-answer rule for it" in p
    assert not re.search(r"negative|wrong answer", FLAT[FLAT.index("13.9.13 Section-IV"):FLAT.index("13.10 Indicative Syllabus")])
    assert p.startswith("Computer-based") and "13.1 The Computer Based Examination will be conducted in two tiers" in FLAT
    assert "60 Minutes (with sectional timer of 15 minutes for each subject)" in FLAT and "60 minutes with a 15-minute timer for each subject" in p
    assert "Tier-II will be conducted in two sessions: Session-I & Session-II, on same day." in FLAT and "two sessions on the same day" in p
    assert "Section-III i.e. Computer Knowledge Test is mandatory but qualifying in nature." in FLAT
    assert "on the basis of aggregate marks scored in Section-I & Section-II of Tier-II examination only" in FLAT and "decide merit" in p
    assert "of a given text passage in 10 minutes" in FLAT and "The duration of the Test will be 15 (Fifteen) minutes" in FLAT
    numbers = set(re.findall(r"\d+(?:\.\d+)?", p)) - {"2026"}
    assert numbers == {"4", "25", "50", "60", "15", "0.50", "180", "1", "45", "10"}, numbers
