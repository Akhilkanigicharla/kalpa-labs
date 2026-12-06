"""Every named item in the official TGPSC Group-III syllabus must appear in a kit topic.

Source: research/official/tgpsc-group3-scheme-syllabus-2022.txt (Annexure-III of TGPSC Notification 29/2022,
downloaded 5 Dec 2026 from websitenew.tgpsc.gov.in; the PDF's sha256 is in that file's header).
Group 3 is NOT "Group 2 minus Paper IV": Paper II part i is Telangana history only, and Basic English is 8th class.
"""
import json
import pathlib
import re

import yaml

from test_official_coverage import NOT_IN_SYLLABUS, TERMS as G2

ROOT = pathlib.Path(__file__).resolve().parents[2]
OFFICIAL = (ROOT / "research/official/tgpsc-group3-scheme-syllabus-2022.txt").read_text(encoding="utf-8")
YAML = yaml.safe_load((ROOT / "engine/exams/tgpsc-group3.yaml").read_text(encoding="utf-8"))
SHEET = json.loads((ROOT / "exam-kits/exams/tgpsc-group-3.json").read_text(encoding="utf-8"))
G2_OFFICIAL = (ROOT / "research/official/tgpsc-group2-scheme-syllabus-2022.txt").read_text(encoding="utf-8")

# Paper II part i, item by item from the official text (Qutb, Devarakonda spelt the standard way).
PART_I = ["satavahanas", "ikshvakus", "vishnukundins", "mudigonda", "vemulawada", "contribution to culture",
          "buddhism and jainism", "language and literature", "art and architecture", "kakatiya", "sammakka",
          "fine arts", "rachakonda", "devarakonda", "qutb shahis", "festivals", "dance", "music", "composite culture",
          "asaf jahi", "nizam-british", "salar jung", "educational reforms", "osmania university", "employment",
          "middle classes", "arya samaj", "andhra mahasabha", "andhra saraswatha parishat", "library", "adi-hindu",
          "andhra mahila sabha", "women's movement", "tribal revolts", "ramji gond", "kumaram bheem", "armed struggle",
          "causes and consequences", "integration of hyderabad", "formation of andhra pradesh", "gentlemen's agreement",
          "mulki movement", "1952–56", "violation of safeguards", "regional imbalances", "telangana identity",
          "1969–70", "1971–2014"]
INDIA_ONLY = ["indus valley", "vedic", "mauryas", "guptas", "pallavas", "cholas", "harsha", "rajput", "delhi sultanate",
              "mughals", "marathas", "bahmanis", "vijayanagara", "europeans", "cornwallis", "1885"]      # in Group 2, not in Group 3


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", s.lower())


def _part(text, start, end):
    t = _norm(text); i = t.rindex(_norm(start)); j = t.index(_norm(end), i) if end else len(t)
    return re.sub(r"\b\d{1,2}\b", " ", t[i:j]).split()


def _topics(paper):
    return [t["en"].lower() for s in YAML["subjects"] if s["paper"] == paper for t in s["topics"]]


def test_official_text_is_the_group3_annexure():
    flat = " ".join(OFFICIAL.split())
    assert "29/2022" in flat and "TOTAL MARKS 450" in flat and "Basic English. (8th Class Standard)" in flat
    assert "Socio-Cultural History of Telangana and Formation of Telangana State" in flat


def test_parts_shared_with_group2_have_the_same_official_text():
    # the reason Group 2's checked topics may be reused: word-for-word the same syllabus text
    for start, end in (("II. Overview of the Indian Constitution", "PAPER-III"), ("PAPER-III: ECONOMY AND DEVELOPMENT", None)):
        g3 = _part(OFFICIAL, start, end)
        g2 = _part(G2_OFFICIAL, start, "PAPER-IV" if end is None else end)
        assert g3[:len(g2)] == g2 or g2[:len(g3)] == g3, (start, [(a, b) for a, b in zip(g2, g3) if a != b][:5])


# The topics are now TGPSC's own words (6 Dec 2026), so these terms appear in the notification's spelling.
OFFICIAL_SPELLING = {"devarakonda": "deverakonda", "qutb shahis": "qutubshahis", "salar jung": "salarjung", "adi-hindu": "adi- hindu",
    "women's movement": "women’s movement", "gentlemen's agreement": "gentlemen agreement", "1952–56": "1952-56", "1969–70": "1969-70",
    "1971–2014": "1971-2014", "anti-defection": "anti defection", "transgender": "trans-gender", "fluorosis": "flourosis",
    "green revolution": "green revelation", "urbanisation": "urbanization"}


def test_every_official_item_is_a_topic():
    polity_society = G2["Paper II"][G2["Paper II"].index("preamble"):]
    paper1 = [t for t in G2["Paper I"]] + ["8th class"]
    want = {"Paper I": paper1, "Paper II": PART_I + polity_society, "Paper III": G2["Paper III"]}
    missing = [f"{p}: {term}" for p, terms in want.items() for term in terms if not any(term in t or OFFICIAL_SPELLING.get(term, term) in t for t in _topics(p))]
    assert not missing, f"{len(missing)} official items missing: {missing}"


def test_nothing_outside_the_official_syllabus():
    all_topics = [t for p in ("Paper I", "Paper II", "Paper III") for t in _topics(p)]
    assert len(all_topics) == sum(len(s["topics"]) for s in YAML["subjects"])                    # no Paper IV
    extra = [t for t in all_topics if any(w in t for w in NOT_IN_SYLLABUS)]
    india = [t for t in _topics("Paper II") if any(w in t for w in INDIA_ONLY)]
    assert not extra and not india and not any("10th class" in t for t in all_topics), (extra, india)


def test_papers_match_official_sections():
    assert [s["name"] for s in YAML["subjects"] if s["paper"] != "Paper I"] == [
        "Paper II · I. Socio-Cultural History of Telangana and Formation of Telangana State", "Paper II · II. Overview of the Indian Constitution and Politics",
        "Paper II · III. Social Structure, Issues and Public Policies", "Paper III · I. Indian Economy: Issues and Challenges",
        "Paper III · II. Economy and Development of Telangana", "Paper III · III. Issues of Development and Change"]
    assert [p.get("marks") or sum(s["marks"] for s in p["sections"]) for p in SHEET["papers"]] == [150, 150, 150]


def test_sheet_and_app_have_the_same_topics():
    assert [t["en"] for s in YAML["subjects"] for t in s["topics"]] == [t for p in SHEET["papers"] for s in p["sections"] for t in s["topics"]]


def test_memory_notes_only_on_real_topics_and_copied_unchanged():
    g2 = {(n["en"], n["te"]) for n in json.loads((ROOT / "exam-kits/memory/tgpsc-group-2.json").read_text(encoding="utf-8"))["notes"]}
    mem = json.loads((ROOT / "exam-kits/memory/tgpsc-group-3.json").read_text(encoding="utf-8"))["notes"]
    names = {t["en"] for s in YAML["subjects"] for t in s["topics"]}
    assert all(n["topic"] in names for n in mem) and {n["topic"] for n in mem} == names         # one note for every topic, none for a topic that is not there
    new = [n for n in mem if (n["en"], n["te"]) not in g2]
    assert len(mem) - len(new) == 70 and len(new) == 9                                          # 70 copied unchanged, 9 written for Group 3 (5 Dec 2026)
    checked = " ".join(e for e, _ in g2)                                                        # the fact-checked Group 2 notes
    for n in new:                                                                               # a new note may not bring in a number or year of its own
        nums = re.findall(r"\d(?:[\d,]*\d)?", n["en"])
        assert all(x in checked for x in nums if len(x) >= 3), (n["topic"], [x for x in nums if len(x) >= 3 and x not in checked])
        assert n["te"] and all(x in n["te"] for x in nums if len(x) >= 3), n["topic"]            # Telugu carries the same years
