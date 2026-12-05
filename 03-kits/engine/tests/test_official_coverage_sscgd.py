"""SSC Constable (GD): every kit row is an item of the Commission's own Notice, and every syllabus item of the Notice is a kit row.

Source: research/official/ssc-gd-official-2026.txt = SSC NOTICE "Constable (GD) in Central Armed Police Forces (CAPFs) and SSF, and
Rifleman (GD) in Assam Rifles Examination, 2026", F. No. HQ-C-3007/10/2025-C-3, published on ssc.gov.in on 01.12.2025 (Para 12 scheme,
indicative syllabus, PET/PST and medical; Para 14 mode of selection), downloaded 5 Dec 2026; the PDF's sha256 is in that file's header.
On 5 Dec 2026 the Commission's notice board had no Notice for the 2027 examination, so this is the latest one.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/ssc-gd-official-2026.txt").read_text(encoding="utf-8")
HEAD, BODY = OFFICIAL.split("\n\n", 1)
FLAT = " ".join(re.sub(r"Page \d+ of 74", " ", BODY).split())                     # the PDF's page footers cut some items in two
SHEET = json.loads((ROOT / "exam-kits/exams/ssc-gd.json").read_text(encoding="utf-8"))
SECTIONS = {s["name"]: s for p in SHEET["papers"] for s in p["sections"]}
CBE = ["Part-A: General Intelligence and Reasoning", "Part-B: General Knowledge and General Awareness", "Part-C: Elementary Mathematics", "Part-D: English/ Hindi"]
PET_PST = "Physical Efficiency Test (PET)/ Physical Standard Test (PST)"
STANDARDS, RELAXED = "PET/ PST standards", "PST relaxations for few categories of candidates"
NUMBER = r"\d+(?:\.\d+)?"
NEIGHBOURS = "India and its neighbouring countries: "
# Words the kit adds to join the Notice's own words into a row; none of them names a topic.
JOIN = {"the", "candidate", "candidates", "named", "for", "of", "in", "it", "and"}


def _key(s):
    return re.sub(r"[^a-z0-9½]+", "", s.lower())


def _words(s):
    return {w[:-1] if len(w) > 3 and w.endswith("s") else w for w in re.sub(r"[^a-z0-9½]+", " ", s.lower()).split()}


def _para(start, end):
    i = FLAT.index(start + " "); return FLAT[i + len(start):FLAT.index(end + " ", i)].strip()


def _list(para, after, split=()):
    """The comma list of a syllabus paragraph. Both lists end in "etc.": the Notice names nothing more. An item named in `split` is two topics joined by "and"."""
    items = [x.strip(" .") for x in para[para.index(after) + len(after):].split(", ")]
    out = []
    for x in (re.sub(r" etc$", "", i) for i in items if i != "etc"):
        out += [split[x]] if isinstance(split, dict) and x in split else [[x]]
    return [y for x in out for y in x]


def _table(para, number):
    """Rows (a), (b)... of a relaxation table: (category text, first figure, second figure). pdftotext puts the figures after the row's first line."""
    rows = re.findall(r"\(([a-f])\) (.+?) (%s) (%s)((?: .*?)??)(?= \([a-f]\) |$)" % (number, number), para)
    return [(letter, (first + rest).strip().rstrip("."), a, b) for letter, first, a, b, rest in rows]


def test_official_text_is_the_latest_constable_gd_notice():
    assert "F. No. HQ-C-3007/10/2025-C-3" in HEAD and "published on https://ssc.gov.in on 01.12.2025" in HEAD
    assert "no notice for the 2027 examination has been issued" in HEAD and "The whole notice board (739 entries in 74 pages of 10, newest 04-12-2026) was read on 2026-12-05" in HEAD
    assert re.search(r"\nPDF sha256: [0-9a-f]{64}\n", HEAD) and "\nDownloaded: 2026-12-05\n" in HEAD
    assert "\nURL: " + SHEET["sources"][-1] + "\n" in HEAD and SHEET["sources"][0] == SHEET["official_url"] == "https://ssc.gov.in"
    assert SHEET["sources"][1] == "https://ssc.gov.in/home/notice-board" and len(SHEET["sources"]) == 3 and SHEET["checked"] == "2026-12-05"
    assert "[To be published on the website of the Commission (https://ssc.gov.in) on 01.12.2025]" in FLAT
    assert "NOTICE Constable (GD) in Central Armed Police Forces (CAPFs) and SSF, and Rifleman (GD) in Assam Rifles Examination, 2026" in FLAT
    assert "F. No. HQ-C-3007/10/2025-C-3: As per the Recruitment Scheme formulated by the Ministry of Home Affairs (MHA)" in FLAT
    assert "Page 15 of 74" in BODY and "12.1.11 The indicative syllabus for the Examination will be as follows:" in FLAT
    rules = [line for line in HEAD.splitlines() if line.startswith(("Negative marking, as the Notice states it:", "Exam mode, as the Notice states it:"))]
    quotes = [q for line in rules for q in re.findall(r'"([^"]+)"', line)]
    assert len(rules) == 2 and len(quotes) == 5 and all(_key(q) in _key(FLAT) for q in quotes), quotes          # the header quotes the Notice word for word
    assert len(re.findall(r"negative marking|wrong answer", FLAT)) == 2                                         # Para 12.1.2 is the Notice's only marking rule


def test_reasoning_and_mathematics_topics_are_the_official_items_one_for_one():
    want = {CBE[0]: (_list(_para("12.1.11.1", "12.1.11.2"), "include questions on ", {"arithmetical reasoning and figural classification": ["arithmetical reasoning", "figural classification"]}), 13),
            CBE[2]: (_list(_para("12.1.11.3", "12.1.11.4"), "problems relating to ", {"Decimals and Fractions and the relationship between Numbers": ["Decimals and Fractions", "relationship between Numbers"]}), 15)}
    for section, (official, count) in want.items():
        kit = SECTIONS[section]["topics"]
        assert len(official) == count and [_key(o) for o in official] == [_key(k) for k in kit], (section, official, kit)
    assert "principally of non-verbal type" in FLAT and SECTIONS[CBE[2]]["topics"][-2:] == ["Ratio and Time", "Time and Work"]   # "Ratio and Time" is the Notice's own item


def test_general_awareness_and_language_topics_are_the_official_paragraphs():
    para = _para("12.1.11.2", "12.1.11.3"); kit = SECTIONS[CBE[1]]["topics"]
    assert "testing the candidate’s general awareness of the environment around him." in para and kit[0] == "General awareness of the environment around the candidate"
    assert "to test knowledge of current events and such matters of everyday observations and experience in their scientific aspect as may be expected of any educated person." in para
    assert kit[1:3] == ["Knowledge of current events", "Matters of everyday observations and experience in their scientific aspect, as may be expected of any educated person"]
    official = _list(para[:para.index(" These Questions")], "especially pertaining to ")
    assert official == ["sports", "History", "Culture", "Geography", "Economic Scene", "General Polity", "Indian Constitution", "scientific Research"]
    assert "questions relating to India and its neighbouring countries especially pertaining to sports," in para
    assert [_key(k) for k in kit[3:]] == [_key(NEIGHBOURS + o) for o in official] and len(kit) == 11
    para = _para("12.1.11.4", "12.2"); kit = SECTIONS[CBE[3]]["topics"]
    assert para == "English/ Hindi: Candidates’ ability to understand basic English/ Hindi and their basic comprehension will be tested."
    assert kit == ["Ability to understand basic English/ Hindi", "Basic comprehension (English/ Hindi)"]


def test_pet_pst_rows_say_only_what_paras_12_4_and_12_5_say():
    paper = SHEET["papers"][1]; kit = paper["sections"][0]["topics"]
    assert paper["name"] == PET_PST and "12.2 " + PET_PST + ":" in FLAT and [s["name"] for s in paper["sections"]] == [STANDARDS, RELAXED] and len(kit) == 6
    race = _para("12.4", "12.4.1")
    assert "Event Male Female Remarks 5 Kms in 24 1.6 Kms in 8 For candidates other than those minutes. ½ minutes belonging to the Ladakh Region." in race
    assert "Race 1.6 Kms in 7 800 metres in 5 For candidates of Ladakh Region. minutes minutes" in race
    assert kit[0].endswith("for candidates other than those belonging to the Ladakh Region: Male 5 Kms in 24 minutes; Female 1.6 Kms in 8 ½ minutes")
    assert kit[1].endswith("for candidates of Ladakh Region: Male 1.6 Kms in 7 minutes; Female 800 metres in 5 minutes")
    assert all(k.startswith("Physical Efficiency Test (PET), Race, ") for k in kit[:2]) and all(k.startswith("Physical Standard Test (PST), ") for k in kit[2:])
    standards = _para("12.5", "12.5.4")
    assert "12.5.1 Height: 12.5.1.1 Male: 170 cms 12.5.1.2 Female: 157 cms" in standards and kit[2].endswith("Height: Male 170 cms; Female 157 cms")
    assert "Chest: Male candidates should have the following standards of chest measurement: 12.5.2.1 Un-expanded: 80 cms 12.5.2.2 Minimum expansion: 5 cms" in standards
    assert kit[3].endswith("Chest, Male candidates: Un-expanded 80 cms; Minimum expansion 5 cms")
    assert "12.5.2.4 Chest measurements for female candidates will not be taken. However, it will be ascertained that the chest is well-developed." in standards
    assert kit[4].endswith("Chest, female candidates: chest measurements will not be taken; it will be ascertained that the chest is well-developed")
    assert "12.5.3 Weight: Proportionate to height and age as per medical standards." in standards and kit[5].endswith("Weight: Proportionate to height and age as per medical standards")
    for t, para in zip(kit, (race, race, standards, standards, standards, standards)):
        assert set(re.findall(NUMBER + "|½", t)) <= set(re.findall(NUMBER + "|½", para)), t


def test_relaxation_rows_are_the_two_official_tables_one_for_one():
    kit = SECTIONS[RELAXED]["topics"]
    height = _table(_para("12.5.1.3", "12.5.2"), r"\d+\.\d"); chest = _table(_para("12.5.2.3", "12.5.2.4"), r"\d+")
    assert [r[0] for r in height] == list("abcdef") and [r[0] for r in chest] == list("abc") and len(kit) == 9
    assert [(a, b) for _, _, a, b in height] == [("162.5", "150.0"), ("157.0", "147.5"), ("160.0", "147.5"), ("165.0", "155.0"), ("162.5", "152.5"), ("157.0", "152.5")]
    assert [(a, b) for _, _, a, b in chest] == [("76", "5"), ("78", "5"), ("77", "5")]
    assert "Relaxation in Height to few categories of Male Female Candidate (Cms) (Cms)" in FLAT and "Relaxation in Chest to few categories of Un-expanded Minimum Candidate (cms) Expansion (cms)" in FLAT
    for (letter, who, male, female), row in zip(height, kit[:6]):
        if letter == "f":                                                    # the Notice goes on to name 18 "Mouzas"; the row points to them
            assert "Kurseong and includes the following “Mouzas” Sub-Division of these Districts: - (1)Lohagarh Tea Garden" in who and who.endswith("(18) Nipania")
            who = who[:who.index(" and includes the following")] + " and the “Mouzas” named in the Notice"
        assert row == "Relaxation in Height, %s: Male %s cms; Female %s cms" % (who, male, female), (row, who)
    for (letter, who, unexpanded, expansion), row in zip(chest, kit[6:]):
        assert row == "Relaxation in Chest, %s: Un-expanded %s cms; Minimum Expansion %s cms" % (who, unexpanded, expansion), (row, who)


def test_every_row_uses_only_the_notice_s_words_and_no_row_repeats():
    rows = [t for s in SECTIONS.values() for t in s["topics"]]
    assert len(rows) == len(set(rows)) == 56 and [len(SECTIONS[n]["topics"]) for n in CBE + [STANDARDS, RELAXED]] == [13, 11, 15, 2, 6, 9]
    extra = {t: _words(t) - _words(FLAT) - JOIN for t in rows if _words(t) - _words(FLAT) - JOIN}
    assert not extra, extra
    for word in ("blood", "venn", "syllogism", "direction", "algebra", "geometry", "trigonometry", "simplification", "grammar", "vocabulary", "current affairs", "puzzle"):
        assert not re.search(word, FLAT, re.I) and not any(word in t.lower() for t in rows), word          # coaching-site items the Notice never names


def test_papers_questions_and_marks_match_the_scheme():
    assert [p["name"] for p in SHEET["papers"]] == ["Computer Based Examination", PET_PST]
    table = _para("12.1", "12.1.1")
    assert table.startswith("Computer Based Examination: The Computer Based Examination will consist of one Objective Type Paper containing 80 questions carrying 2 marks each with the following composition:")
    assert "Part Subject Number of Maximum Duration/Time Questions Marks Allowed" in table
    for marker in ("Part-A General 20 40 Intelligence and Reasoning", "Part-B General Knowledge and 20 40 60 minutes General Awareness", "Part -C Elementary 20 40 Mathematics", "Part-D English/ Hindi 20 40"):
        assert marker in table, marker
    got = [[(s["name"], s["questions"], s["marks"]) for s in p["sections"]] for p in SHEET["papers"]]
    assert got[0] == [(name, 20, 40) for name in CBE] and got[1] == [(STANDARDS, None, None), (RELAXED, None, None)]
    assert sum(q for _, q, _ in got[0]) == 80 and all(m == 2 * q for _, q, m in got[0])                   # 80 questions carrying 2 marks each
    for name in ("12.1.11.1 General Intelligence and Reasoning:", "12.1.11.2 General Knowledge and General Awareness:", "12.1.11.3 Elementary Mathematics:", "12.1.11.4 English/ Hindi:"):
        assert name in FLAT, name
    assert "15.1 Marks in Part-A" not in FLAT and all(n.split(": ")[0] in ("Part-A", "Part-B", "Part-C", "Part-D") for n in CBE)


def test_pattern_claims_only_what_the_notice_states():
    p = SHEET["pattern"]
    assert "12.1.2 There will be a negative marking of 0.25 marks for each wrong answer." in FLAT and "−0.25 per wrong answer" in p
    assert re.search(r"[−-]\s?(?:0\.\d+|1/3|1)\s+per wrong", p) and not re.search(r"no negative|OMR|0\.50|1/3|\b160\b", p, re.I) and p.startswith("Computer-based")
    assert "one Objective Type Paper containing 80 questions carrying 2 marks each" in FLAT and "one Objective Type Paper" in p and "80 questions carrying 2 marks each" in p
    assert "12.1.1 All the questions will be of Objective Multiple-Choice Type." in FLAT and "all questions Objective Multiple-Choice" in p
    assert "Part-B General Knowledge and 20 40 60 minutes" in FLAT and "20 questions and 40 marks each, 60 minutes" in p and "4 parts (Part-A to Part-D)" in p
    assert "12.1.8 The questions in the Computer Based Examination will be of Matriculation level." in FLAT and "questions of Matriculation level" in p
    assert "will be conducted in English, Hindi and 13 Regional languages viz. (i) Assamese," in FLAT and "(xii) Telugu and (xiii) Urdu." in FLAT
    assert "conducted in English, Hindi and 13 Regional languages including Telugu" in p and SHEET["languages"] == ["en", "hi", "te"]
    assert "14.1 The recruitment process will consist of Computer Based Examination (CBE), Physical Efficiency Test (PET), Physical Standard Test (PST), Medical Examination (DME/ RME) and Document Verification." in FLAT
    assert "then go through PET/ PST, Medical Examination (DME/ RME) and Document Verification" in p
    assert "will be shortlisted state-wise, area-wise and category- wise based on their merit in the Computer Based Examination (including NCC bonus marks, if applicable) for appearing in the PET/PST." in FLAT and "shortlisted on merit in the Computer Based Examination" in p
    assert "14.2.1 UR : 30% 14.2.2 OBC/EWS : 25% 14.2.3 All other categories : 20%" in FLAT and "minimum qualifying marks" in FLAT
    assert "minimum qualifying marks in the Computer Based Examination: UR 30%, OBC/EWS 25%, all other categories 20%" in p
    numbers = sorted(re.findall(NUMBER, p))
    assert numbers == sorted(["2026", "2027", "5", "2026", "80", "2", "4", "20", "40", "60", "0.25", "13", "30", "25", "20"]), numbers
