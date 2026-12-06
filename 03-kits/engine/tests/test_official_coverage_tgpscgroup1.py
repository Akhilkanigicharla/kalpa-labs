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


def _sections():
    return [sec for pp in SHEET["papers"] for sec in pp["sections"]]


def test_every_official_unit_is_one_topic_word_for_word_and_in_order():
    # 6 Dec 2026: one topic per official numbered item, whole and in TGPSC's words (no splitting, no added labels).
    secs = _sections()
    want = [OFF["PRELIM"], OFF["GE"]] + [[u for u in OFF["I"] if u[0] == r] for r in ("I", "II", "III")] \
        + [[u for u in OFF[p] if u[0] == r] for p in MAIN_PAPERS for r in ("I", "II", "III")]
    assert len(secs) == len(want) == 20
    for sec, units in zip(secs, want):
        assert len(sec["topics"]) == len(units), sec["name"]
        for o, t in zip(units, sec["topics"]):
            assert _words(t) == [str(o[2])] + _words(o[3]), (sec["name"], t[:40])


def test_papers_and_marks_match_the_scheme():
    scheme = OFFICIAL[OFFICIAL.index("SCHEME OF EXAMINATION"):OFFICIAL.index("TOTAL MARKS:")]
    assert len(re.findall(r"\b3 {4,}150\s*$", scheme, re.M)) == 7 and len(re.findall(r"2½ {4,}150\s*$", scheme, re.M)) == 1
    prelims, main = SHEET["papers"]
    assert [prelims["name"], main["name"]] == ["Preliminary Test: General Studies & Mental Ability", "Written Examination (Main)"]
    assert [(s["name"], s["questions"], s["marks"]) for s in prelims["sections"]] == [("General Studies and Mental Ability", 150, 150)]
    assert main["marks"] == 900                                             # the six papers; the qualifying English paper is outside the 900
    names = [s["name"] for s in main["sections"]]
    assert names[0].startswith("General English (Qualifying Test)") and all(n.startswith("Paper-I: General Essay · Section-") for n in names[1:4])
    for p in MAIN_PAPERS:
        assert [n.split(" · ")[1].split(".")[0] for n in names if n.startswith(f"Paper-{p} · ")] == ["I", "II", "III"], p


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
