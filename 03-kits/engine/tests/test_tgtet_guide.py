"""TG TET January 2027 exam guide and links (A418, 8 Dec 2026).

Every guide fact is in the official notification (research/official/tg-tet-notification-2027.txt, read 8 Dec 2026)
or the bulletin text already in research/official/tg-tet-official-2026.txt; second sources are named in the notification file.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
KIT = json.loads((ROOT / "exam-kits/exams/tg-tet.json").read_text(encoding="utf-8"))
NOTE = " ".join((ROOT / "research/official/tg-tet-notification-2027.txt").read_text(encoding="utf-8").split())
BULL = " ".join((ROOT / "research/official/tg-tet-official-2026.txt").read_text(encoding="utf-8").split())
ITEMS = [it for sec in KIT["guide"]["sections"] for it in sec["items"]]
TEXT = " ".join(it["en"] for it in ITEMS)


def test_every_item_is_in_english_and_telugu_and_short_enough_for_the_app():
    assert KIT["guide"]["checked"] == "2026-12-08" and len(ITEMS) >= 15
    for sec in KIT["guide"]["sections"]:
        assert sec["h"] and re.search(r"[ఀ-౿]", sec["h_te"]) and len(sec["h"]) <= 80 and len(sec["h_te"]) <= 80
    for it in ITEMS:
        assert 20 <= len(it["en"]) <= 400 and 10 <= len(it["te"]) <= 400 and re.search(r"[ఀ-౿]", it["te"]), it["en"][:40]
        nums = re.findall(r"\d+(?:[.,]\d+)*", it["en"])
        assert all(n in it["te"] for n in nums), (it["en"][:40], [n for n in nums if n not in it["te"]])   # Telugu carries the same figures


def test_the_guide_says_what_the_official_notification_says():
    pairs = {   # guide words → official words
        "Rc.No. 555/TGTET-January-2027/2026": "Rc.No. 555/TGTET-January-2027/2026, Dt.13.11.2026",
        "16 November to 10 December 2026": "from 16.11.2026 to 10.12.2026",
        "₹750 for one paper, ₹1,000 for both": "Rs. 750/-",
        "₹700 for one paper, ₹950 for both": "Rs.700/- for one paper and Rs.950/- for two papers",
        "between 3 and 15 January 2027": "Between 03.01.2027 and 15.01.2027",
        "9.00 to 11.30 AM and 2.00 to 4.30 PM": "09.00 AM to 11.30 AM",
        "from 28 December 2026": "28.12.2026 onwards",
        "between 8 and 12 February 2027": "Between 08.02.2027 and 12.02.2027",
        "valid for life": "would remain valid for life",
        "20% weightage": "20% weightage",
        "General/EWS 60%": "General / EWS | 60% and above",
        "BC 50%": "BC | 50% and above",
        "40%": "SC/ ST/ Differently abled | 40% and above",
        "does not by itself give": "mere qualifying in TGTET would not confer a right",
    }
    for said, official in pairs.items():
        assert said in TEXT, said
        assert official in NOTE, official
    assert "Rs.1000/-" in NOTE and "2.00 PM to 4.30 PM" in NOTE


def test_pattern_lines_match_the_bulletin():
    assert "There will be no negative marking." in BULL and "No. of Multiple-Choice Questions (MCQs) – 150" in BULL
    assert "Mathematics - 30 MCQs (Content 24; Pedagogy 06)" in BULL and "Content - Physical Science - 12 MCQs" in BULL
    assert "Out of 60 marks, 48 will be on content and the remaining 12 on Pedagogy." in BULL
    assert "English followed by the Language-I chosen" in BULL
    for said in ("150 multiple-choice questions", "no negative marking", "2 hours 30 minutes", "48 content", "12 pedagogy",
                 "24 content", "12 physical science", "12 biological science", "English followed by"):
        assert said in TEXT, said


def test_worked_out_pass_marks_are_right_and_no_target_is_invented():
    for pct, marks in ((60, 90), (50, 75), (40, 60)):
        assert pct * 150 // 100 == marks and f"{pct}% and above ({marks} of 150)" in TEXT, pct
    assert not KIT.get("target_pct") and "no cut-off target" in TEXT.lower()
    assert not re.search(r"guarantee|sure shot|crack", json.dumps(KIT["guide"]), re.I)


def test_links_are_https_free_and_dated():
    r = KIT["resources"]
    assert r["checked"] == "2026-12-08" and len(r["official"]) >= 2 and len(r["mocks"]) >= 1
    for x in r["official"] + r["mocks"]:
        assert x["url"].startswith("https://") and x["title"]
    for m in r["mocks"]:
        assert "free" in m["title"].lower() and re.search(r"[ఀ-౿]", m["title_te"])
    assert any("schooledu.telangana.gov.in" in x["url"] for x in r["official"])


def test_paper1_lines_have_telugu_topic_text():   # A418, 9 Dec 2026: Paper I first; Paper II lines follow in the next run
    te = KIT["topics_te"]
    lines = {t for p in KIT["papers"] for s in p["sections"] for t in s["topics"]}
    paper1 = {t for s in KIT["papers"][0]["sections"] for t in s["topics"]}
    assert set(te) <= lines and paper1 <= set(te)
    for en, t in te.items():
        assert re.search(r"[ఀ-౿]", t) and 5 <= len(t) <= 1.6 * len(en) + 40, en[:40]
        assert all(n in t for n in re.findall(r"\d+", en)), en[:40]   # same years, numbers (NCF 2005, RTE 2009, 108, 104)


def test_paper2_core_sections_have_telugu_topic_text():   # A418, 9 Dec 2026 (late): CDP, Telugu, English, Maths; Science + Social next
    te = KIT["topics_te"]
    core = {t for s in KIT["papers"][1]["sections"][:6] for t in s["topics"]}
    assert core <= set(te), sorted(core - set(te))[:3]


def test_paper2_science_lines_have_telugu_topic_text():   # A418, 10 Dec 2026: Science content + pedagogy; Social Studies next
    te = KIT["topics_te"]
    sci = {t for s in KIT["papers"][1]["sections"] if "Science" in s["name"] for t in s["topics"]}
    assert len(sci) == 35 and sci <= set(te), sorted(sci - set(te))[:3]
    assert "ఆర్కిమెడిస్" in te[next(t for t in sci if t.startswith("Natural Resources (Air, Water): Water"))]
    assert "NCF-2005, SCF-2011" in te[next(t for t in sci if t.startswith("Science Curriculum"))]


def test_paper2_social_studies_lines_have_telugu_topic_text():   # A418, 10 Dec 2026: Social Studies content + pedagogy; every Paper II line now has Telugu
    te = KIT["topics_te"]
    ss = {t for s in KIT["papers"][1]["sections"] if "Social Studies" in s["name"] for t in s["topics"]}
    assert len(ss) == 60 and ss <= set(te), sorted(ss - set(te))[:3]
    assert all(t in te for s in KIT["papers"][1]["sections"] for t in s["topics"])
    assert "వర్సయిల్స్" in te[next(t for t in ss if t.startswith("Political systems and governance: World Wars"))]
    assert "NCF-2005, RTE-2009, SCF-2011" in te[next(t for t in ss if t.startswith("School curriculum"))]


def test_memory_notes_for_every_child_development_and_pedagogy_line():
    """A418, 10 Dec 2026: one EN + TE memory note per Paper I CDP line (the same lines sit in Paper II), same order, app-size,
    Telugu carries the same figures, and what is still open stays written in the file."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    cdp = KIT["papers"][0]["sections"][0]
    assert cdp["name"] == "Child Development and Pedagogy" and len(cdp["topics"]) == 32
    assert [n["topic"] for n in doc["notes"][:32]] == cdp["topics"]
    assert doc["exam"] == "tg-tet" and doc["review"]["open"]
    for n in doc["notes"][:32]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"guarantee|sure shot", n["en"], re.I), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])


def test_memory_notes_for_every_paper1_mathematics_line():
    """A418, 10 Dec 2026: one EN + TE memory note per Paper I 'Mathematics: Content' (10) and 'Mathematics: Pedagogy' (11) line,
    right after the 32 CDP notes, same order; Telugu carries every number of the English; formulas spot-checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    secs = {s["name"]: s["topics"] for s in KIT["papers"][0]["sections"]}
    want = secs["Mathematics: Content"] + secs["Mathematics: Pedagogy"]
    assert len(want) == 21 and [n["topic"] for n in doc["notes"][32:53]] == want
    for n in doc["notes"][32:53]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][32:53])
    for fact in ("25 primes up to 100", "36 x 6 = 216", "28%, not 30%", "F + V - E = 2", "6 + 8 - 12 = 2",
                 "(n - 2) x 180", "mode = 3 median - 2 mean", "1 litre = 1000 cm^3", "5/18", "22 December"):
        assert fact in text, fact
    assert 36 * 6 == 12 * 18 and 6 + 8 - 12 == 2 and round(2 * 22 / 7 * 7) == 44 and 1 - 0.9 * 0.8 - 0.28 < 1e-9
    assert "subject sections" in doc["review"]["open"]


def test_memory_notes_for_every_paper1_evs_line():
    """A418, 10 Dec 2026: one EN + TE memory note per Paper I 'Environmental Studies: Content' (15) and 'Pedagogy' (6) line,
    right after the 21 Maths notes, same order; Telugu carries every number of the English; key facts spot-checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    secs = {s["name"]: s["topics"] for s in KIT["papers"][0]["sections"]}
    want = secs["Environmental Studies: Content"] + secs["Environmental Studies: Pedagogy"]
    assert len(want) == 21 and [n["topic"] for n in doc["notes"][53:74]] == want
    for n in doc["notes"][53:74]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][53:74])
    for fact in ("78% nitrogen, 21% oxygen", "206 bones", "1 litre = 1000 mL", "2 June 2014", "33 districts",
                 "28 states and 8 union territories", "Palapitta", "Article 51A", "Article 21A", "Classes III to V",
                 "6 themes", "Section 29", "108 ambulance", "1098"):
        assert fact in text, fact
    assert 78 + 21 + 0.93 + 0.04 < 100 and 20 + 12 == 32   # air shares fit in 100%; 20 milk teeth + 12 molars = 32
    assert "subject sections" in doc["review"]["open"] and "EVS," not in doc["review"]["open"]


def test_memory_notes_for_every_paper1_telugu_line():
    """A418, 10 Dec 2026: one EN + TE memory note per Paper I 'Language I (Telugu): Content' (4) and 'Pedagogy' (7) line,
    right after the 21 EVS notes, same order; Telugu carries every number of the English; key facts and metre arithmetic checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    secs = {s["name"]: s["topics"] for s in KIT["papers"][0]["sections"]}
    want = secs["Language I (Telugu): Content"] + secs["Language I (Telugu): Pedagogy"]
    assert len(want) == 11 and [n["topic"] for n in doc["notes"][74:85]] == want
    for n in doc["notes"][74:85]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][74:85])
    for fact in ("Basava Puranam in dwipada", "9 September, is Telangana Language Day", "Jnanpith 1988", "8 vibhaktulu",
                 "vidya + alayam = vidyalayam", "deva + indrudu = devendrudu", "Section 29", "Grade 5, preferably till Grade 8",
                 "LSRW", "inductive method", "Cone of Experience"):
        assert fact in text, fact
    # Utpalamala = bha ra na bha bha ra va (6 ganas of 3 letters + 2); Champakamala = na ja bha ja ja ja ra (7 x 3)
    assert 6 * 3 + 2 == 20 and 7 * 3 == 21
    assert "K334 EVS review read" in doc["review"]["open"] and "subject sections" in doc["review"]["open"]


def test_memory_notes_for_every_paper1_english_line():
    """A418, 10 Dec 2026: one EN + TE memory note per Paper I 'Language II (English): Content' (16) and 'Pedagogy' (10) line,
    right after the 11 Telugu notes, same order; Telugu carries every number of the English; key facts and counts checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    secs = {s["name"]: s["topics"] for s in KIT["papers"][0]["sections"]}
    want = secs["Language II (English): Content"] + secs["Language II (English): Pedagogy"]
    assert len(want) == 26 and [n["topic"] for n in doc["notes"][85:111]] == want
    for n in doc["notes"][85:111]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][85:111])
    for fact in ("8 parts of speech", "= 12 tense forms", "an hour", "a university", "aren't I?", "shall we?",
                 "was written by Ravi", "2 February 1835", "44 sounds", "C.J. Dodson", "Section 29", "Cone of Experience",
                 "skimming", "Neither Ravi nor his friends are"):
        assert fact in text, fact
    assert 3 * 4 == 12 and 12 + 8 == 20 and 20 + 24 == 44  # tense grid; RP vowels; RP phonemes
    assert "40%" not in text and "K336" in doc["review"]["source"] and "English teacher" in doc["review"]["open"]


def test_memory_notes_for_every_paper2_mathematics_line():
    """A418, 10 Dec 2026: every Paper II 'Part IV option (a) Mathematics' Content + Pedagogy line has an EN + TE note:
    11 new Content notes right after the 111 Paper I notes, 2 Pedagogy lines worded differently from Paper I copy those
    notes unchanged, the other 9 already match Paper I word for word; worked examples checked by arithmetic."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    secs = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}
    content, ped = secs["Part IV option (a) Mathematics: Content"], secs["Part IV option (a) Mathematics: Pedagogy"]
    assert len(content) == 11 and len(ped) == 11 and [n["topic"] for n in doc["notes"][111:122]] == content
    by = {n["topic"]: n for n in doc["notes"]}
    assert len(by) == len(doc["notes"]) and all(t in by for t in content + ped)
    for a, b in (("Definition and Nature of Mathematics", "Definitions and Nature of Mathematics"),
                 ("Designing, Administration, Analysis of scholastic Achievement Test (SAT)",
                  "Designing, Administration, Analysis of scholastic Achievement test (SAT)")):
        assert (by[a]["en"], by[a]["te"]) == (by[b]["en"], by[b]["te"])
    for n in doc["notes"][111:122]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][111:122])
    for fact in ("25 primes up to 100", "24 x 4 = 96", "455 = 42 x 10 + 35", "log_10 1000 = 3", "SI ₹200, CI ₹210",
                 "72 km/h = 20 m/s", "28%, not 30%", "2^n subsets", "so 30 like", "5050", "180°", "s = 6, area 6",
                 "C = 44, A = 154", "mode = 3 median - 2 mean", "P(even) = 3/6 = 1/2", "is 50 m tall"):
        assert fact in text, fact
    primes = [p for p in range(2, 101) if all(p % d for d in range(2, int(p ** 0.5) + 1))]
    assert len(primes) == 25 and 24 * 4 == 8 * 12 and 42 * 10 + 35 == 455 and 10 ** 3 == 1000
    assert 1000 * 10 * 2 // 100 == 200 and round(1000 * 1.1 ** 2) - 1000 == 210 and 72 * 5 / 18 == 20
    assert 2 ** 3 == 8 and 20 + 15 - 5 == 30 and sum(range(1, 101)) == 5050 and 3 * 3 + 4 * 4 == 5 * 5 and 5 * 5 + 12 * 12 == 13 * 13
    assert (6 * 3 * 2 * 1) ** 0.5 == 6 and round(2 * 22 / 7 * 7) == 44 and round(22 / 7 * 49) == 154 and (3 * 3 + 4 * 4) ** 0.5 == 5
    assert abs(1 / 10 + 1 / 15 - 1 / 6) < 1e-12 and abs(1 - 0.8 * 0.9 - 0.28) < 1e-12
    assert "K338" in doc["review"]["source"] and "Mathematics done" in doc["review"]["open"]


def test_memory_notes_for_every_paper2_science_content_line():
    """A418, 10 Dec 2026: every Paper II 'Part IV option (a) Science: Content' line has an EN + TE note (25, right after
    the 124 earlier notes; the app cuts at 400 characters); every number in English also appears in Telugu; worked
    examples checked by arithmetic. Science Pedagogy (9 lines not in Paper I) is the next step."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    content = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (a) Science: Content"]
    assert len(content) == 25 and [n["topic"] for n in doc["notes"][124:149]] == content
    assert len({n["topic"] for n in doc["notes"]}) == len(doc["notes"])
    for n in doc["notes"][124:149]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][124:149])
    for fact in ("76 cm of mercury", "ice 0.92 floats", "88 constellations", "23 August 2023", "water 1.33, glass 1.5",
                 "Near point 25 cm", "20 Hz to 20,000 Hz", "17 m away (340 x 0.1 / 2)", "37 °C = 98.6 °F",
                 "gives 10 m/s and 25 m", "2 x 9.8 x 10 = 196 J", "1 HP = 746 W", "(2 Ω + 3 Ω = 5 Ω)",
                 "(6 Ω and 3 Ω give 2 Ω)", "4 g + 32 g = 36 g", "1 : 8 by mass", "6.022 x 10^23", "= 18 g",
                 "Na is 2, 8, 1", "so Na 23", "18 groups, 7 periods", "CH4 tetrahedral 109°28'", "2Al → 2Fe",
                 "206 bones", "10,000 J to 1,000 J to 100 J", "Nitrogen (78% of air)", "in 2002"):
        assert fact in text, fact
    assert 340 * 0.1 / 2 == 17 and 37 * 9 / 5 + 32 == 98.6 and 37 + 273 == 310 and 0 + 2 * 5 == 10 and 2 * 5 ** 2 / 2 == 25
    assert round(2 * 9.8 * 10) == 196 and 2 + 3 == 5 and 6 * 3 / (6 + 3) == 2 and 2 * 2 + 32 == 36 == 2 * 18
    assert 2 * 1 * 2 / 16 == 1 / 4 and 2 / 16 == 1 / 8 and (7 + 39) / 2 == 23 and 2 + 8 + 1 == 11 and 2 * 3 ** 2 == 18
    assert 2 * 56 + 3 * 16 + 2 * 27 == 2 * 56 + 2 * 27 + 3 * 16 and 10000 // 10 // 10 == 100
    assert "K337" in doc["review"]["source"] and "Science Content done" in doc["review"]["open"]


def test_memory_notes_for_every_paper2_science_pedagogy_line():
    """A418, 10 Dec 2026: the 9 Paper II 'Science: Pedagogy' lines not in Paper I get EN + TE notes (right after the 149
    earlier notes; 'Instructional Planning' already matches a Paper I note); numbers match in Telugu; SAT example checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    ped = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (a) Science: Pedagogy"]
    new = [t for t in ped if t != "Instructional Planning"]
    assert len(ped) == 10 and len(new) == 9 and len(doc["notes"]) >= 158
    assert [n["topic"] for n in doc["notes"][149:158]] == new
    topics = [n["topic"] for n in doc["notes"]]
    assert "Instructional Planning" in topics[:149] and all(t in topics for t in ped)
    for n in doc["notes"][149:158]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][149:158])
    for fact in ("Schwab", "Aryabhatiya 499 CE", "28 February 1928", "Nobel 1930", "Article 51A(h)", "Bloom (1956)",
                 "H.E. Armstrong", "W.H. Kilpatrick", "Edgar Dale", "add acid to water", "Prof. Yash Pal", "6 validities",
                 "SCF-2011", "RTE 2009 Section 29", "top and bottom 27%", "difficulty 0.6, discrimination 0.4"):
        assert fact in text, fact
    assert (20 + 10) / (25 + 25) == 0.6 and (20 - 10) / 25 == 0.4
    assert "Science: Pedagogy" in doc["review"]["source"] and "Science Pedagogy (9 lines)" not in doc["review"]["open"]


def test_memory_notes_for_first_16_paper2_social_studies_content_lines():
    """A418, 10 Dec 2026: the first 16 Paper II 'Social Studies: Content' lines (Diversity on the Earth; Production,
    exchange and livelihoods) get EN + TE notes right after the 158 earlier notes; numbers match in Telugu; examples checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    ss = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (b) Social Studies: Content"]
    assert len(ss) == 50 and len(doc["notes"]) >= 174
    assert [n["topic"] for n in doc["notes"][158:174]] == ss[:16]
    for n in doc["notes"][158:174]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][158:174])
    for fact in ("1:50,000", "Survey of India (1767)", "IST (82°30' E) is 5 h 30 min ahead", "40 °C = 104 °F",
                 "rain shadow", "Nile", "literacy 74.04%", "1,12,077 sq km", "Kharif", "Pochampally", "TS-iPASS 2014",
                 "RBI (1 April 1935)", "from 200 to 212, inflation is 6%", "1 July 2017", "HDI (UNDP, since 1990)",
                 "MGNREGA 2005", "PM-JAY (2018)", "WTO: 1 January 1995", "NFSA 2013", "Brundtland Report, 1987"):
        assert fact in text, fact
    assert 50_000 / 100 == 500 and 360 / 24 == 15 and (82.5 * 4) == 5 * 60 + 30
    assert 40 * 9 / 5 + 32 == 104 and (212 - 200) / 200 * 100 == 6
    assert "Social Studies: Content' lines" in doc["review"]["source"] and ("Content lines 17-50" in doc["review"]["open"] or "Content lines 35-50" in doc["review"]["open"]
                                                                       or "35-50 done" in doc["review"]["open"])


def test_memory_notes_for_paper2_social_studies_content_lines_17_to_34():
    """A418, 10 Dec 2026: Paper II 'Social Studies: Content' lines 17-34 (Political systems and governance) get EN + TE
    notes right after the 174 earlier notes; numbers match in Telugu; date arithmetic checked."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    ss = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (b) Social Studies: Content"]
    assert len(doc["notes"]) >= 192
    assert [n["topic"] for n in doc["notes"][174:192]] == ss[16:34]
    for n in doc["notes"][174:192]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][174:192])
    for fact in ("73rd Amendment (1992", "PESA Act 1996", "78 CE Saka era", "Tughlaqs 1323", "founded 1336",
                 "Charminar (1591)", "from 1724", "1946-1951", "Muslim League 1906", "Operation Polo (13-17 September 1948)",
                 "Assembly 119, Council 40", "WALTA Act 2002", "in force 26 Jan 1950", "42nd Amendment", "95 Theses (1517)",
                 "14 July 1789", "Communist Manifesto (1848)", "Berlin Conference (1884-85)", "Treaty of Versailles (1919)",
                 "1 October 1949", "UNO formed 24 October 1945", "26 December 1991", "27% OBC", "Gentlemen's Agreement (20 February 1956)",
                 "27 April 2001", "29th state on 2 June 2014", "Disaster Management Act 2005", "Motor Vehicles Act 1988"):
        assert fact in text, fact
    assert 1950 - 1949 == 1 and 2014 - 1956 == 58 and 1945 - 1939 == 6 and 193 > 51
    assert "lines 17-34" in doc["review"]["source"] and ("Content lines 35-50" in doc["review"]["open"]
                                                          or "35-50 done" in doc["review"]["open"])


def test_memory_notes_for_paper2_social_studies_content_lines_35_to_50():
    """A418, 11 Dec 2026: the last 16 Paper II 'Social Studies: Content' lines (Social organization and inequities; Religion
    and society; Culture and communication) get EN + TE notes right after the 192 earlier notes; numbers match in Telugu."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    ss = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (b) Social Studies: Content"]
    assert len(doc["notes"]) >= 208
    assert [n["topic"] for n in doc["notes"][192:208]] == ss[34:50]
    topics = [n["topic"] for n in doc["notes"]]
    assert all(t in topics for t in ss) and len(set(topics)) == len(topics)
    for n in doc["notes"][192:208]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]), n["topic"][:50]   # no Hindi script in the Telugu note
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][192:208])
    for fact in ("943 females per 1,000 males", "Telangana 988", "Equal Remuneration 1976", "maternity leave 26 weeks",
                 "Satyashodhak Samaj 1873", "Mahad Satyagraha 1927", "Article 17", "Pochampally, 18 April 1951",
                 "first 100 acres", "21.9% poor in 2011-12", "NFSA 2013", "PUCL case, 2001", "10 December 1948",
                 "reply in 30 days", "86th Amendment 2002", "Legal Services Authorities Act 1987", "1 December 1955",
                 "2-3 December 1984", "Nobel Peace 1975", "2600-1900 BCE", "Nayanars (63)", "state festival from 2014",
                 "Medaram every 2 years", "Asiatic Society (1784)", "Brahmo Samaj 1828", "Andhra Mahasabha 1930",
                 "42nd Amendment (1976)", "Bommai case (1994)", "ASI founded 1861", "25 July 2021", "James Prinsep, 1837",
                 "547 Pali stories", "1:2:4 ratio", "Thousand Pillar temple (1163)", "Mission Kakatiya, 2015",
                 "Hampi (UNESCO 1986)", "Raja Harishchandra (Phalke, 1913)", "Alam Ara (1931)", "Golconda Patrika 1926",
                 "8 Olympic golds (1928-1980)", "29 August", "IPL (from 2008)", "Asian Games in 1951"):
        assert fact in text, fact
    assert 2021 - 1213 == 808 and 1980 - 1928 == 52 and 1 + 2 + 4 == 7 and 1000 - 943 == 57
    assert "lines 35-50" in doc["review"]["source"] and "Content lines 35-50" not in doc["review"]["open"]
    assert "10 Social Studies Pedagogy lines" in doc["review"]["open"]   # left open on 11 Dec, done the same day


def test_memory_notes_for_paper2_social_studies_pedagogy_lines():
    """A418, 11 Dec 2026: the 10 Paper II 'Social Studies: Pedagogy' lines get EN + TE notes right after the 208 earlier
    notes; numbers match in Telugu; no Hindi script in the Telugu text."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    ped = {s["name"]: s["topics"] for s in KIT["papers"][1]["sections"]}["Part IV option (b) Social Studies: Pedagogy"]
    assert len(ped) == 10 and len(doc["notes"]) >= 218
    assert [n["topic"] for n in doc["notes"][208:218]] == ped
    topics = [n["topic"] for n in doc["notes"]]
    assert len(set(topics)) == len(topics)
    for n in doc["notes"][208:218]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]), n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][208:218])
    for fact in ("Wealth of Nations 1776", "Nobel 1998", "Bloom 1956", "revised 2001", "6 Academic Standards", "Yash Pal",
                 "in force 1 April 2010", "SCF-2011", "Edgar Dale, 1946", "Brundtland Report 1987", "Rio Earth Summit 1992",
                 "Five-Year Plans from 1951", "1 January 2015", "UNDP, from 1990", "jigsaw, 1971", "Bybee, 1987",
                 "How We Think, 1910", "Novak, 1972", "What is History? (1961)", "Gettysburg, 1863", "26 November 1949",
                 "26 January 1950", "61st Amendment (1988)", "Salar Jung Museum, opened 1951", "Section 29", "RPwD Act 2016"):
        assert fact in text, fact
    assert 2015 - 1951 == 64 and 1950 - 1949 == 1 and 21 - 18 == 3
    assert "Social Studies: Pedagogy' lines 1-10" in doc["review"]["source"]
    assert "10 Social Studies Pedagogy lines done 11 Dec 2026" in doc["review"]["open"]


def test_memory_notes_for_paper2_cdp_lines_not_in_paper1():
    """A418, 11 Dec 2026: the 6 Paper II 'Child Development and Pedagogy' lines that differ from Paper I get EN + TE notes
    right after the Social Studies Pedagogy notes; numbers match in Telugu; no Hindi script in the Telugu text."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    p1 = set(KIT["papers"][0]["sections"][0]["topics"])
    cdp2 = KIT["papers"][1]["sections"][0]
    assert cdp2["name"] == "Child Development and Pedagogy"
    new = [t for t in cdp2["topics"] if t not in p1]
    assert len(new) == 6 and len(doc["notes"]) >= 224
    assert [n["topic"] for n in doc["notes"][218:224]] == new
    have = {n["topic"] for n in doc["notes"]}
    assert all(t in have for t in cdp2["topics"])
    for n in doc["notes"][218:224]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][218:224])
    for fact in ("Cephalocaudal", "Proximodistal", "Leipzig lab, 1879", "Likert, 1932", "puzzle-box studies from 1898",
                 "Kilpatrick, 1918", "6 steps", "Lewin, Lippitt, White, 1939", "Section 17", "POCSO 2012", "1098",
                 "UNCRC 1989", "Yash Pal", "5 principles", "in force 1 April 2010", "25% of entry-class seats", "30:1", "35:1"):
        assert fact in text, fact
    assert "Paper II 'Child Development and Pedagogy' lines not in Paper I" in doc["review"]["source"]
    assert "6 Paper II CDP lines not in Paper I done 11 Dec 2026" in doc["review"]["open"]


def test_memory_notes_for_paper2_telugu_lines_not_in_paper1():
    """A418, 11 Dec 2026: the 7 Paper II 'Language I (Telugu)' pedagogy lines that differ from Paper I get EN + TE notes
    right after the 6 CDP notes, pitched at Classes VI-VIII; numbers match in Telugu; no Hindi script, no UNVERIFIED."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    p1 = {t for s in KIT["papers"][0]["sections"] for t in s["topics"]}
    tel2 = KIT["papers"][1]["sections"][1]
    assert tel2["name"] == "Language I (Telugu)"
    new = [t for t in tel2["topics"] if t not in p1]
    assert len(new) == 7 and len(doc["notes"]) >= 231
    assert [n["topic"] for n in doc["notes"][224:231]] == new
    have = {n["topic"] for n in doc["notes"]}
    assert all(t in have for t in tel2["topics"])
    for n in doc["notes"][224:231]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][224:231])
    for fact in ("Act 10 of 2018", "classical language in 2008", "Article 350A", "agglutinative", "Bullock Report 1975",
                 "Halliday", "Bloom", "Herbart", "Dwight Allen", "36 minutes", "Dale", "DIKSHA", "FA1-FA4", "SA1, SA2",
                 "Section 29(2)(h)", "RTE (Amendment) Act 2019"):
        assert fact in text, fact
    assert 6 + 6 + 12 + 6 + 6 == 36   # Indian micro-teaching cycle: teach, feedback, re-plan, re-teach, re-feedback
    assert "Paper II 'Language I (Telugu)' lines not in Paper I" in doc["review"]["source"]
    assert "7 Paper II Telugu lines not in Paper I done 11 Dec 2026" in doc["review"]["open"]


def test_memory_notes_for_paper2_english_content_lines_not_in_paper1():
    """A418, 11 Dec 2026: the 13 Paper II 'Language II (English): Content' lines not in Paper I get EN + TE notes
    right after the 7 Telugu notes; every English example survives in the Telugu note; no Hindi script, no UNVERIFIED."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    p1 = {t for s in KIT["papers"][0]["sections"] for t in s["topics"]}
    eng2 = KIT["papers"][1]["sections"][2]
    assert eng2["name"] == "Language II (English): Content"
    new = [t for t in eng2["topics"] if t not in p1]
    assert len(new) == 13 and len(doc["notes"]) >= 244
    assert [n["topic"] for n in doc["notes"][231:244]] == new
    have = {n["topic"] for n in doc["notes"]}
    assert all(t in have for t in eng2["topics"])
    for n in doc["notes"][231:244]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
        quotes = re.findall(r"'([A-Z][^']{5,})'", n["en"])
        assert all(q in n["te"] for q in quotes), (n["topic"][:50], [q for q in quotes if q not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][231:244])
    for fact in ("past participle", "an hour", "a university", "No other boy is as tall as Ravi", "FANBOYS",
                 "Yours faithfully", "one third", "i before e except after c", "Seeing the tiger, he ran",
                 "ought to", "is -> was", "put up with"):
        assert fact in text, fact
    assert len("for and nor but or yet so".split()) == 7    # FANBOYS
    assert "Paper II 'Language II (English): Content' lines not in Paper I" in doc["review"]["source"]
    assert "13 Paper II English Content lines not in Paper I done 11 Dec 2026" in doc["review"]["open"]


def test_memory_notes_for_paper2_english_pedagogy_lines_not_in_paper1():
    """A418, 11 Dec 2026: the 8 Paper II 'Language II (English): Pedagogy' lines not in Paper I get EN + TE notes
    right after the 13 English Content notes; numbers match in Telugu; no Hindi script, no UNVERIFIED;
    after them every Paper II line has a note."""
    doc = json.loads((ROOT / "exam-kits/memory/tg-tet.json").read_text(encoding="utf-8"))
    p1 = {t for s in KIT["papers"][0]["sections"] for t in s["topics"]}
    ped = KIT["papers"][1]["sections"][3]
    assert ped["name"] == "Language II (English): Pedagogy"
    new = [t for t in ped["topics"] if t not in p1]
    assert len(new) == 8 and len(doc["notes"]) >= 252
    assert [n["topic"] for n in doc["notes"][244:252]] == new
    have = {n["topic"] for n in doc["notes"]}
    assert all(t in have for s in KIT["papers"][1]["sections"] for t in s["topics"])
    for n in doc["notes"][244:252]:
        assert 120 <= len(n["en"]) <= 400 and 60 <= len(n["te"]) <= 420 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:50]
        assert not re.search(r"[ऀ-ॿ]", n["te"]) and "UNVERIFIED" not in n["en"] + n["te"], n["topic"][:50]
        nums = re.findall(r"\d+", n["en"])
        assert all(x in n["te"] for x in nums), (n["topic"][:50], [x for x in nums if x not in n["te"]])
    text = " ".join(n["en"] for n in doc["notes"][244:252])
    for fact in ("Macaulay's Minute 1835", "Official Languages Act 1963", "44 sounds", "/kæt/", "LSRW",
                 "Edward Anthony (1963)", "Hymes 1972", "substitution table", "General Service List (1953)",
                 "Cone of Experience (1946)", "NCF-SE 2023", "Section 29(2)(h)", "FA1-FA4"):
        assert fact in text, fact
    assert 24 + 20 == 44 and 12 + 8 == 20    # RP: consonants + vowels; pure vowels + diphthongs
    assert "Paper II 'Language II (English): Pedagogy' lines not in Paper I" in doc["review"]["source"]
    assert "8 Paper II English Pedagogy lines not in Paper I done 11 Dec 2026" in doc["review"]["open"]
