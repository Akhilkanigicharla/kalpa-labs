"""TGPSC Group-I: every unit of the official syllabus is in the kit word for word, in order, and nothing else is.

Source: research/official/tgpsc-group1-scheme-syllabus-2024.txt (Annexure-II of TGPSC Notification 02/2024, dated 19/02/2024,
downloaded 5 Dec 2026 from websitenew.tgpsc.gov.in; the PDF's sha256 and URL are in that file's header).
Kit topics keep the official wording: only spacing, dashes and capital-free punctuation are tidied, and the plain
spelling slips listed in SPELLING are corrected. If TGPSC issues a new Group-I notification, replace that file and re-run.
"""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tgpsc-group1-scheme-syllabus-2024.txt").read_text(encoding="utf-8")
SHEET = json.loads((ROOT / "exam-kits/exams/tgpsc-group-1.json").read_text(encoding="utf-8"))
FLAT = " ".join(OFFICIAL.split())
HEADER = OFFICIAL[:OFFICIAL.index("ANNEXURE-II")]
# official spelling -> kit spelling (the only words that differ)
SPELLING = {"Medeival": "Medieval", "Flourosis": "Fluorosis", "Telanagana": "Telangana", "Decleration": "Declaration",
            "Awaking": "Awakening", "Beasant": "Besant", "Savithribhai": "Savitribai", "Girgliani": "Girglani", "RealEstate": "Real Estate"}
MAIN_PAPERS = ("II", "III", "IV", "V", "VI")
PAPER = re.compile(r"PAPER\s*[-–]\s*(VI|IV|V|III|II|I)\s*[:–-]\s*(\S.*)")
KIT_UNIT = re.compile(r"(I|II|III)\.(\d)(?: \(part (\d) of (\d)\))?: (.+) \[(I|II|III)\. (.+)\]")


def _spans(s):
    for a, b in SPELLING.items():
        s = s.replace(a, b)
    s = s.lower()
    return s, list(re.finditer(r"[a-z0-9]+", s))


def _words(s):
    return [m.group(0) for m in _spans(s)[1]]


def _official():
    """{paper key: [(section, section heading, unit number, unit text)]} read from the SYLLABUS half of the annexure."""
    out, key, sect, unit, heading_open = {}, "PRELIM", ["", ""], None, False
    for line in OFFICIAL[OFFICIAL.index("GENERAL STUDIES AND MENTAL ABILITY"):].replace("\f", "\n").split("\n"):
        s = line.strip()
        if not s or re.fullmatch(r"\d{2}", s):                         # blank lines and page numbers
            continue
        paper = PAPER.fullmatch(s)
        if s == "Written Examination (Main)":
            unit = None
        elif s == "General English (Qualifying Test)":
            key, sect, unit = "GE", ["", ""], None
        elif paper:
            key, sect, unit = paper.group(1), ["", ""], None
        elif key == "I" and re.fullmatch(r"Section-(I|II|III)", s):
            sect, unit = [s.split("-")[1], ""], None
        elif key in MAIN_PAPERS and re.fullmatch(r"(I|II|III)\.\s+\S.*", s):
            sect, unit, heading_open = s.split(".", 1), None, True
            sect = [sect[0], sect[1].strip()]
        elif re.fullmatch(r"\d{1,2}\.\s+\S.*", s):
            n, text = s.split(".", 1)
            unit = [sect[0], sect[1], int(n), text.strip()]
            out.setdefault(key, []).append(unit); heading_open = False
        elif heading_open:                                             # a section heading that runs onto a second line
            sect[1] += " " + s
        elif unit:
            unit[3] += " " + s
    return out


def _kit(section_name):
    (found,) = [s for p in SHEET["papers"] for s in p["sections"] if s["name"] == section_name]
    return found


OFF = _official()
MAIN_NAMES = {"II": "Paper-II: History, Culture and Geography", "III": "Paper-III: Indian Society, Constitution and Governance",
              "IV": "Paper-IV: Economy and Development", "V": "Paper-V: Science & Technology and Data Interpretation",
              "VI": "Paper-VI: Telangana Movement and State Formation"}


def _kit_units(paper):
    """[(section, unit, [part texts], section heading)] in kit order, parts numbered 1..m of m."""
    units = []
    for t in _kit(MAIN_NAMES[paper])["topics"]:
        sec, n, part, total, text, sec2, heading = KIT_UNIT.fullmatch(t).groups()
        assert sec == sec2, t
        if part in (None, "1"):
            units.append([sec, int(n), [text], heading, total])
        else:
            assert units[-1][:2] == [sec, int(n)] and units[-1][4] == total and int(part) == len(units[-1][2]) + 1, t
            units[-1][2].append(text)
    assert all(u[4] is None or int(u[4]) == len(u[2]) for u in units)
    return units


def test_official_text_is_the_group1_annexure_of_notification_02_2024():
    assert "Notification No. 02/2024" in HEADER and "14677658797210c4e6dadbcfdb5236a7f378b375b965dce30a6bc92082cc49e8" in HEADER
    assert "websitenew.tgpsc.gov.in/preview/" in HEADER and "no negative-marking rule is stated anywhere in it" in HEADER
    assert "GROUP – I SERVICES" in FLAT and "(HONS. DEGREE STANDARD)" in FLAT and "TOTAL MARKS: 900" in FLAT
    assert "General Studies & Mental ability 2½ 150 (Objective Type) 150 Questions" in FLAT
    assert "PAPER-VI - TELANGANA MOVEMENT AND STATE FORMATION" in FLAT and "General English (Qualifying Test) (X CLASS STANDARD)" in FLAT


def test_official_syllabus_has_the_expected_shape():
    assert [(k, len(v)) for k, v in OFF.items()] == [("PRELIM", 13), ("GE", 8), ("I", 6), ("II", 15), ("III", 15), ("IV", 15), ("V", 15), ("VI", 15)]
    assert [u[2] for u in OFF["PRELIM"]] == list(range(1, 14)) and [u[2] for u in OFF["GE"]] == list(range(1, 9))
    assert [(u[0], u[2]) for u in OFF["I"]] == [(s, n) for s in ("I", "II", "III") for n in (1, 2)]
    for p in MAIN_PAPERS:
        assert [(u[0], u[2]) for u in OFF[p]] == [(s, n) for s in ("I", "II", "III") for n in range(1, 6)], p


def test_prelims_and_general_english_topics_are_the_official_items_one_for_one():
    for key, name in (("PRELIM", "General Studies and Mental Ability"), ("GE", "General English (Qualifying Test)")):
        kit = _kit(name)["topics"]
        assert len(kit) == len(OFF[key])
        for o, k in zip(OFF[key], kit):
            assert _words(o[3]) == _words(k), (o[3], k)


def test_general_essay_topics_are_the_six_official_ones_in_their_three_sections():
    kit = [re.fullmatch(r"Section-(I|II|III), topic (\d): (.+)", t).groups() for t in _kit("Paper-I: General Essay")["topics"]]
    assert len(kit) == 6
    for o, (sec, n, text) in zip(OFF["I"], kit):
        assert (o[0], o[2]) == (sec, int(n)) and _words(o[3]) == _words(text), (o, text)


def test_every_unit_of_papers_2_to_6_is_in_the_kit_word_for_word_and_in_order():
    for p in MAIN_PAPERS:
        kit = _kit_units(p)
        assert len(kit) == 15, p
        for o, (sec, n, parts, heading, _) in zip(OFF[p], kit):
            assert (o[0], o[2]) == (sec, n), (p, o[:3], sec, n)
            assert _words(o[1]) == _words(heading), (p, o[1], heading)
            assert _words(o[3]) == [w for part in parts for w in _words(part)], (p, sec, n)


def test_long_units_are_split_only_at_the_official_semicolons_and_full_stops():
    split = 0
    for p in MAIN_PAPERS:
        for o, (sec, n, parts, _, _) in zip(OFF[p], _kit_units(p)):
            assert len(parts) <= 3, (p, sec, n)
            text, spans = _spans(o[3]); done = 0
            for part in parts[:-1]:
                done += len(_words(part)); split += 1
                gap = text[spans[done - 1].end():spans[done].start()]
                assert ";" in gap or "." in gap, (p, sec, n, part[-40:], gap)
    assert split == 31
    assert sum(len(s["topics"]) for pp in SHEET["papers"] for s in pp["sections"]) == 13 + 8 + 6 + 75 + 31


def test_papers_and_marks_match_the_scheme():
    scheme = OFFICIAL[OFFICIAL.index("SCHEME OF EXAMINATION"):OFFICIAL.index("TOTAL MARKS:")]
    assert len(re.findall(r"\b3 {4,}150\s*$", scheme, re.M)) == 7 and len(re.findall(r"2½ {4,}150\s*$", scheme, re.M)) == 1
    prelims, main = SHEET["papers"]
    assert [prelims["name"], main["name"]] == ["Preliminary Test: General Studies & Mental Ability", "Written Examination (Main)"]
    assert [(s["name"], s["questions"], s["marks"]) for s in prelims["sections"]] == [("General Studies and Mental Ability", 150, 150)]
    assert [s["name"] for s in main["sections"]] == ["General English (Qualifying Test)", "Paper-I: General Essay"] + list(MAIN_NAMES.values())
    assert all(s["marks"] == 150 and s["questions"] is None for s in main["sections"])
    assert sum(s["marks"] for s in main["sections"][1:]) == 900            # the qualifying paper is outside the 900
    for s in main["sections"][1:]:                                          # each kit name is the official heading of that paper
        number, title = s["name"].split(": ")
        official_title = next(m.group(2) for m in map(PAPER.fullmatch, map(str.strip, OFFICIAL.split("\n"))) if m and "Paper-" + m.group(1) == number)
        assert _words(title) == _words(official_title), s["name"]


def test_pattern_and_sources_claim_only_what_the_notification_states():
    pattern = SHEET["pattern"]
    assert not re.search(r"0\.25|1/4|1/3|negative|per wrong|deduct|interview", pattern, re.I)
    assert "no rule on marks for wrong answers" in pattern
    assert set(re.findall(r"[\d½/]+", pattern)) == {"150", "2½", "900", "3", "02/2024"}
    assert "OMR" in pattern and "OMR based offline mode" in HEADER and "CBRT" in HEADER and "descriptive" in HEADER
    assert "English, Telugu or Urdu" in pattern and "English, Telugu and Urdu" in HEADER and "not counted for ranking" in pattern + HEADER
    assert SHEET["sources"][0] == SHEET["official_url"] and len(SHEET["sources"]) >= 3 and SHEET["checked"] == "2026-12-05"
    assert all(re.match(r"https://(www|websitenew)\.tgpsc\.gov\.in(/|$)", u) for u in SHEET["sources"])
    assert SHEET["sources"][2] in HEADER
