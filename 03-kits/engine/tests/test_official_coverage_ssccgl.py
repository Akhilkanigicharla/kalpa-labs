"""SSC CGL: every kit row is a line of the Commission's own Notice, and every syllabus line of the Notice is a kit row.

Source: research/official/ssc-cgl-official-2026.txt = SSC Notice "Combined Graduate Level Examination, 2026",
F. No. HQ-C11018/1/2026-C-1, put on ssc.gov.in on 21-05-2026 (Para 13 scheme + indicative syllabus, Para 16 mode of selection),
downloaded 5 Dec 2026; the PDF's sha256 is in that file's header.
Tier-I rows come from Para 13.10, Tier-II Paper-I rows from Para 13.11.1 to 13.11.5 (+ 13.9.10.2 for the Data Entry Speed Test),
Paper-II rows from Para 13.11.6. Paper-III (13.11.7, only for Assistant Audit/Accounts Officer) is not in the kit and the kit says so.
"""
import json
import pathlib
import re

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ssc-cgl-official-2026.txt").read_text(encoding="utf-8")
FLAT = " ".join(OFFICIAL.split())
YAML = yaml.safe_load((ROOT / "engine/exams/ssc-cgl.yaml").read_text(encoding="utf-8"))
SHEET = json.loads((ROOT / "exam-kits/exams/ssc-cgl.json").read_text(encoding="utf-8"))
STATS = "Statistics (only for Junior Statistical Officer and Statistical Investigator Grade-II)"

# kit subject -> the Notice paragraph it is built from (start marker, end marker)
PARAS = {
    "General Intelligence and Reasoning": ("13.10.1", "13.10.2"),
    "General Awareness": ("13.10.2", "13.10.3"),
    "Quantitative Aptitude": ("13.10.3", "13.10.4"),
    "English Comprehension": ("13.10.4", "13.10.5"),
    "Section-I A: Mathematical Abilities": ("13.11.1", "13.11.2"),
    "Section-I B: Reasoning and General Intelligence": ("13.11.2", "13.11.3"),
    "Section-II A: English Language and Comprehension": ("13.11.3", "13.11.4"),
    "Section-II B: General Awareness": ("13.11.4", "13.11.5"),
    "Section-III: Computer Knowledge Test": ("13.11.5", "13.11.6"),
    "Section-IV: Data Entry Speed Test": ("13.9.10.2", "13.9.10.3"),
    STATS: ("13.11.6", "13.11.7"),
}
# Words of each official paragraph that are its heading or sentence frame, not a syllabus item. Anything else must be in a kit row.
FRAME = {
    "General Intelligence and Reasoning": "general it would include questions both type this component may on etc the topics are",
    "General Awareness": "questions this component will aimed at testing candidates around him also designed test such include relating especially pertaining",
    # "ability of appropriate use of numbers and number sense of the candidate" is the stated aim of the test, not an item
    "Quantitative Aptitude": "quantitative aptitude the questions will be designed test ability appropriate use number sense candidate scope percentage",
    "English Comprehension": "candidates his and etc would be tested",
    "Section-I A: Mathematical Abilities": "part section i paper mathematical abilities",
    "Section-I B: Reasoning and General Intelligence": "part b section i paper general questions of both verbal non type these will include on",
    "Section-II A: English Language and Comprehension": "part section ii i paper english language to test paragraph will be given questions those asked should",
    "Section-II B: General Awareness": "part b section i paper questions are designed test them also will include relating pertaining",
    "Section-III: Computer Knowledge Test": "section iii i paper knowledge proficiency",
    "Section-IV: Data Entry Speed Test": "the skill will be conducted two thousand fifteen",
    STATS: "paper ii statistics",
}
# Kit words that are labels, not syllabus: "Tier-II" marks the rows that repeat a Tier-I subject; "Percentages" is the Tier-II
# spelling (13.11.1.2) of Tier-I's "Percentage", and tests/test_data.py needs a row with exactly that name.
LABEL = {"Section-I B: Reasoning and General Intelligence": {"tier", "ii"}, "Section-II B: General Awareness": {"tier"},
         "Quantitative Aptitude": {"percentages"}}
OLD_KIT_ONLY = ["blood relation", "direction", "ranking", "mirror", "water image", "dice", "cube", "seating", "puzzle", "bodmas",
                "simplification", "pipes", "data interpretation", "polity", "constitution", "physics", "chemistry", "biology", "sports",
                "awards", "schemes", "static gk", "art and culture", "freedom struggle", "para jumble", "reading comprehension"]


def _words(s):
    s = re.sub(r"Page \d+ of 132", " ", s)
    s = re.sub(r"\b13(?:\.\d+)+", " ", s)                                   # paragraph numbers
    s = s.lower().replace("&", " and ").replace("²", "2")
    s = re.sub(r"\bde-\s*coding", "decoding", s)
    s = re.sub(r"\bun-\s*folding", "unfolding", s)
    return set(re.findall(r"[a-z0-9]+", s))


def _para(a, b):
    i = re.search(rf"^\s*{re.escape(a)}\s", OFFICIAL, re.M).start()
    j = re.search(rf"^\s*{re.escape(b)}\s", OFFICIAL[i + 5:], re.M).start() + i + 5
    text = OFFICIAL[i:j]
    return text[:text.index("minutes.") + 8] if a == "13.9.10.2" else text    # DEST: only the sentence that describes the test


def _topics(name):
    return [t["en"] for s in YAML["subjects"] if s["name"] == name for t in s["topics"]]


def _sections():
    return [(p["name"], s) for p in SHEET["papers"] for s in p["sections"]]


def test_official_text_is_the_cgl_2026_notice():
    head = OFFICIAL.split("===== EXTRACT 1")[0]
    assert "PDF sha256: 54a01dda220cb8836f19983908e1f3fd14ddba8286781765a02765728a89e070" in head
    assert "https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/Notice_of_adv_cgl_2026.pdf" in head
    assert "Combined Graduate Level Examination, 2026" in FLAT and "F. No. HQ-C11018/1/2026-C-1" in FLAT
    assert "https://ssc.gov.in on 21-05-2026" in FLAT and "Page 24 of 132" in FLAT
    assert "13.10 Indicative Syllabus (Tier-I):" in FLAT and "13.11 Indicative Syllabus (Tier-II):" in FLAT
    assert "Tentative Schedule of Tier-II (Computer Based" in FLAT


def test_kit_subjects_are_the_official_subjects_in_order():
    assert [s["name"] for s in YAML["subjects"]] == list(PARAS)
    for name in ("13.10.1 General Intelligence & Reasoning:", "13.10.2 General Awareness:", "13.10.3 Quantitative Aptitude:",
                 "13.10.4 English Comprehension:", "13.9.4.1.1 A: Mathematical Abilities", "13.9.4.1.2 B: Reasoning and General Intelligence.",
                 "13.9.4.2.1 A: English Language and Comprehension", "13.9.4.2.2 B: General Awareness",
                 "13.9.4.3 Section-III: Computer Knowledge Test", "13.9.4.4 Section-IV: Data Entry Speed Test", "13.11.6 Paper-II (Statistics):"):
        assert name in re.sub(r" Page \d+ of 132", "", FLAT), name
    assert "13.11.7 Paper-III (General Studies-Finance and Economics)" in FLAT                     # in the Notice ...
    assert not any("Paper-III" in s["name"] or "Finance" in s["name"] for s in YAML["subjects"])   # ... and not in this kit
    assert "Paper-III is not in this kit" in SHEET["pattern"] and any("not in this kit" in s["name"] for s in YAML["stages"])


def test_every_official_syllabus_word_is_in_a_kit_row():
    for name, (a, b) in PARAS.items():
        missing = _words(_para(a, b)) - _words(" ".join(_topics(name))) - set(FRAME[name].split())
        assert not missing, f"{name}: official words in no kit row: {sorted(missing)}"


def test_every_kit_word_comes_from_its_official_paragraph():
    for name, (a, b) in PARAS.items():
        for t in _topics(name):
            extra = _words(t) - _words(_para(a, b)) - LABEL.get(name, set())
            assert not extra, f"{name}: '{t}' has words the Notice does not use there: {sorted(extra)}"
    everything = " ".join(t["en"].lower() for s in YAML["subjects"] for t in s["topics"])
    assert not [w for w in OLD_KIT_ONLY if w in everything]


def test_statistics_rows_are_the_twelve_official_items_one_for_one():
    block = _para(*PARAS[STATS])
    marks = [m.start() for m in re.finditer(r"^\s*13\.11\.6\.\d+\s", block, re.M)] + [len(block)]
    items = [block[i:j] for i, j in zip(marks, marks[1:])]
    kit = _topics(STATS)
    assert len(items) == 12 and len(kit) == 12
    for o, k in zip(items, kit):
        assert _words(o) == _words(k), (k, sorted(_words(o) ^ _words(k)))


def test_tier_differences_are_kept():
    t1q, t2m = " ".join(_topics("Quantitative Aptitude")).lower(), " ".join(_topics("Section-I A: Mathematical Abilities")).lower()
    t1r, t2r = " ".join(_topics("General Intelligence and Reasoning")).lower(), " ".join(_topics("Section-I B: Reasoning and General Intelligence")).lower()
    assert "degree and radian measures" in t1q and "radian" not in t2m                 # Tier-I only (13.10.3)
    for w in ("standard deviation", "simple probabilities", "simple and compound", "median"):
        assert w in t2m and w not in t1q, w                                            # Tier-II only (13.11.1)
    for w in ("indexing", "address matching", "date and city matching", "centre codes/roll numbers", "syllogistic"):
        assert w in t1r and w not in t2r, w                                            # Tier-I only (13.10.1)
    assert "other sub-topics, if any" in t2r
    assert len(_topics("English Comprehension")) == 3 and "cloze passage" in " ".join(_topics("Section-II A: English Language and Comprehension")).lower()


def test_questions_and_marks_match_the_scheme():
    for row in ("and Reasoning 25 50", "B. General Awareness 25 50", "C. Quantitative Aptitude 25 50", "Comprehension 25 50"):
        assert row in FLAT, row
    # pdftotext jumbles the Tier-II table (PDF pages 25 to 27, also read from the page images on 5 Dec 2026); these fragments are what survives
    for token in ("Mathematical 30", "B: Reasoning 30 = 180", "60*3", "English Language & 45", "Comprehension 25 = 210", "70*3",
                  "Computer 20*3", "Knowledge Test = 60", "Section-IV: One Data", "Paper-II Statistics = 200 100", "100*2"):
        assert token in FLAT, token
    assert [p["name"] for p in SHEET["papers"]] == ["Tier-I", "Tier-II Paper-I", "Tier-II Paper-II: Statistics"]
    sec = {s["name"]: (s["questions"], s["marks"]) for _, s in _sections()}
    assert [sec[n] for n in list(PARAS)[:4]] == [(25, 50)] * 4
    assert sec["Section-I A: Mathematical Abilities"] == (30, 90) and sec["Section-I B: Reasoning and General Intelligence"] == (30, 90)   # 60*3 = 180
    assert sec["Section-II A: English Language and Comprehension"] == (45, 135) and sec["Section-II B: General Awareness"] == (25, 75)    # 70*3 = 210
    assert sec["Section-III: Computer Knowledge Test"] == (20, 60) and sec["Section-IV: Data Entry Speed Test"] == (None, None)
    assert sec[STATS] == (100, 200)
    assert all(m == q * 3 for p, s in _sections() if p == "Tier-II Paper-I" for q, m in [(s["questions"], s["marks"])] if q)
    assert [sum(s["marks"] or 0 for s in p["sections"]) for p in SHEET["papers"]] == [200, 180 + 210 + 60, 200]


def test_pattern_says_only_what_the_notice_says():
    p = SHEET["pattern"]
    assert "13.8.2 There will be negative marking of 0.50 marks for each wrong answer." in FLAT
    assert ("negative marking of 1 mark for each wrong answer in Section-I, Section-II and Section-III of Paper-I and of 0.50 "
            "marks for each wrong answer in Paper-II and Paper-III") in FLAT
    assert "Tier-I: 4 subjects × 25 questions × 50 marks, 1 hour, −0.50 per wrong answer" in p
    assert "Tier-II Paper-I, all posts, −1 per wrong answer" in p and p.count("−0.50 per wrong answer") == 2 and p.count("−1 per wrong answer") == 1
    assert "13.9.2 Paper-I is compulsory for all the posts." in FLAT
    assert "aggregate marks scored in Section-I & Section-II of Paper-I of Tier-II examination only subject to qualifying Section-III & Section-IV" in FLAT
    assert "Computer Knowledge Test and DEST respectively are qualifying in nature" in FLAT
    assert "Tier-I will consist of Objective Type, Multiple choice questions" in FLAT and "The Computer Based Examination will be conducted in two tiers" in FLAT
    assert p.startswith("Computer-based, objective multiple-choice") and len(p) <= 500     # the phone app shows 500 characters
    assert set(re.findall(r"\d+(?:\.\d+)?", p)) == {"2026", "4", "25", "50", "1", "0.50", "60", "180", "70", "210", "20", "200"}
    assert not re.search(r"0\.25|1/3|1/4|no negative|OMR|interview|descriptive|Tier-III|sectional cut", p, re.I)
    stages = " ".join(s["name"] for s in YAML["stages"])
    assert "0.50 marks cut for each wrong answer" in stages and "1 mark cut for each wrong answer" in stages
    for fact in ("timer of 15 minutes for", "timer of 30 minutes for", "(2 hours", "and 15", "about 2000 (two thousand) key depressions", "through Online Option Form"):
        assert fact in FLAT, fact


def test_dates_say_only_what_dated_ssc_notices_say():
    """On 10 Dec 2026 (re-checked; first checked 5 Dec 2026) no coming CGL event has an official day, so every row is NOT_ANNOUNCED with no date. Days already past are told
    in the notes, each from a dated SSC notice (EXTRACTS 1, 4, 5, 6). They are not CONFIRMED rows: in this engine a CONFIRMED row
    is a coming day that sets reminders (tests/test_outputs.py::test_telegram) and, if named "exam", the study plan's end."""
    base = "https://ssc.gov.in/api/attachment/uploads/masterData/NoticeBoards/"
    rows = YAML["key_dates"]
    assert [(k["event"], k["source"]) for k in rows] == [
        ("Result: CGL 2026 Tier-I", base + "writeup_04112026.pdf"), ("Tier-II exam: CGL 2026", base + "Notice_of_adv_cgl_2026.pdf"),
        ("Final result: CGL 2026", "https://ssc.gov.in/home/notice-board"), ("Notification: next cycle (CGL 2027)", "https://ssc.gov.in/home/notice-board")]
    assert all(k["status"] == "NOT_ANNOUNCED" and k["date"] is None for k in rows)
    for line in ("https://ssc.gov.in on 21-05-2026", "Level Examination, 2026 was published on 21.05.2026",
                 "Last date and time for receipt of online applications 22.06.2026 (23:00 hours)",
                 "from 23.06.2026 (23:00 hours) to 25.06.2026 (23:00 hours)", "as per the new closing date i.e. 25.06.2026",
                 "conducted by the Commission from 30.09.2026 to 28.10.2026", "30th September, 2026 to", "(CBE) 30th October, 2026",
                 "submitted online from 04.11.2026 (09:00 PM) to 07.11.2026 (09:00 PM)", "Dated: 04.11.2026", "Dated: 23.06.2026",
                 "Tentative Schedule of Tier-II (Computer Based December, 2026 Examination)"):
        assert line in FLAT, line
    for name, sha in (("CGLE_Reopen_23062026.pdf", "6a9f0cd5b4ecd3f0"), ("Important%20Notice%202026_cgle_2026_12092026.pdf", "38fa50902e9d4520"), ("writeup_04112026.pdf", "ace3291a6c175b9a")):
        assert f"{base}{name} | sha256 {sha}" in FLAT
    notes = " ".join(k["note"] for k in rows)
    for said in ("from 30 Sep to 28 Oct 2026", "answer keys came on 4 Nov 2026", "challenges closed on 7 Nov 2026", "'December, 2026' (tentative)",
                 "came on 21 May 2026", "closed on 25 June 2026", "first 22 June"):
        assert said in notes, said
    days = set(re.findall(r"\b\d{1,2} (?:Jan|Feb|Mar|Apr|May|June|July|Aug|Sep|Oct|Nov|Dec)[a-z]* 2026|\b\d\d\.\d\d\.2026", notes))
    assert days == {"28 Oct 2026", "4 Nov 2026", "7 Nov 2026", "10 Dec 2026", "21 May 2026", "25 June 2026", "04.11.2026", "23.06.2026"}, days


def test_sheet_and_app_carry_the_same_kit():
    assert [t["en"] for s in YAML["subjects"] for t in s["topics"]] == [t for _, s in _sections() for t in s["topics"]]
    assert [s["name"] for s in YAML["subjects"]] == [s["name"] for _, s in _sections()]           # the app finds marks by this name
    papers = [p["name"] for p in SHEET["papers"]]
    for s, (pname, _) in zip(YAML["subjects"], _sections()):
        assert pname == s["paper"] or pname.startswith(s["paper"] + ":"), (s["name"], s["paper"], pname)
        assert [p for p in papers if p == s["paper"] or p.startswith(s["paper"] + ":")] == [pname]
    n = sum(len(s["topics"]) for s in YAML["subjects"])
    assert n == 117 and "Percentages" in _topics("Quantitative Aptitude")
    assert str(YAML["checked_on"]) == "2026-12-10" and SHEET["checked"] == "2026-12-05"
    assert SHEET["sources"][0] == SHEET["official_url"] == "https://ssc.gov.in" and len(SHEET["sources"]) == 3
    assert all(u.startswith("https://ssc.gov.in") for u in SHEET["sources"]) and SHEET["sources"][2].endswith("Notice_of_adv_cgl_2026.pdf")
    assert set(SHEET["topic_videos"]) <= {t for _, s in _sections() for t in s["topics"]}


def test_memory_notes_one_for_every_topic_in_both_languages():
    """A 'how to remember it' note for each of the 117 official lines (5 Dec 2026): real topics only, English + Telugu, short, no promises."""
    doc = json.loads((ROOT / "exam-kits/memory/ssc-cgl.json").read_text(encoding="utf-8"))
    mem, names = doc["notes"], [t for _, s in _sections() for t in s["topics"]]
    assert [n["topic"] for n in mem] == names and len(mem) == 117                               # same lines, same order, none extra
    assert doc["review"]["open"]                                                                # what is still not done stays written in the file
    for n in mem:
        en, te = n["en"], n["te"]
        assert 40 <= len(en) <= 400 and 40 <= len(te) <= 400, (n["topic"], len(en), len(te))    # the app cuts a note at 400 characters
        assert re.search(r"[\u0c00-\u0c7f]", te) and not re.search(r"[\u0c00-\u0c7f]", en), n["topic"]
        assert not re.search(r"!|guarantee|sure shot|[\u3040-\u30ff\u4e00-\u9fff]", en + te, re.I), n["topic"]
        nums = [x for x in re.findall(r"\d(?:[\d,.]*\d)?", en) if len(x) >= 3]
        assert all(x in te for x in nums), (n["topic"], [x for x in nums if x not in te])        # Telugu carries the same figures
    checked = " ".join(n["en"] for n in json.loads((ROOT / "exam-kits/memory/tgpsc-group-2.json").read_text(encoding="utf-8"))["notes"])
    ga = [n for n in mem if "general awareness" in n["topic"].lower() or n["topic"].startswith(("India and its", "Knowledge of current", "Matters of every"))]
    assert len(ga) == 12
    for n in ga:                                                                                # a year in a General Awareness note is a checked one
        years = set(re.findall(r"\b(?:1[5-9]|20)\d\d\b", n["en"]))
        assert all(y in checked or y == "2017" for y in years), (n["topic"], years)              # 2017 = GST, checked against PIB on 5 Dec 2026

