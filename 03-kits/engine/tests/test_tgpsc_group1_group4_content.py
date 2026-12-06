"""TGPSC Group 1 and Group 4 content (6 Dec 2026): a memory note for every official line, an exam guide and links.

Notes are either copied unchanged from notes that were already fact-checked and second-reviewed (Group 2, SSC CGL),
or new layout notes that may not bring in a year or count of their own.
Guide numbers: Group 4 from Careers360, Sakshi Education, Siasat and The Telegraph (read 6 Dec 2026);
Group 1 dates from Careers360, The South First and NewsMeter; patterns from the two official notifications in research/official.
"""
import json
import pathlib
import re

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
J = lambda p: json.loads((ROOT / p).read_text(encoding="utf-8"))
SRC = {"tgpsc-group-2": J("exam-kits/memory/tgpsc-group-2.json")["notes"], "ssc-cgl": J("exam-kits/memory/ssc-cgl.json")["notes"]}
CHECKED = " ".join(n["en"] for n in SRC["tgpsc-group-2"])
ALLOWED = {"200"}                                           # EEZ = 200 nautical miles (UN Convention on the Law of the Sea, Article 57)
KITS = {"tgpsc-group-1": (133, 50), "tgpsc-group-4": (16, 2)}


def _lines(kit):
    return [t for p in J(f"exam-kits/exams/{kit}.json")["papers"] for s in p["sections"] for t in s["topics"]]


@pytest.mark.parametrize("kit", KITS)
def test_a_note_for_every_line_copied_unchanged_or_new_without_new_numbers(kit):
    doc, (total, fresh) = J(f"exam-kits/memory/{kit}.json"), KITS[kit]
    notes = doc["notes"]
    order = {t: i for i, t in enumerate(_lines(kit))}                                         # every line has notes, in syllabus order
    assert set(n["topic"] for n in notes) == set(order) and len(notes) == total
    assert [order[n["topic"]] for n in notes] == sorted(order[n["topic"]] for n in notes)
    assert doc["review"]["open"] or doc["review"].get("second_review")
    new = [n for n in notes if n["from"] == "new"]
    assert len(new) == fresh
    for n in notes:
        assert 40 <= len(n["en"]) <= 400 and 40 <= len(n["te"]) <= 400 and re.search(r"[ఀ-౿]", n["te"]), n["topic"][:40]
        assert not re.search(r"guarantee|sure shot|[぀-ヿ一-鿿]", n["en"] + n["te"], re.I), n["topic"][:40]
        if n["from"] != "new":                                                                  # a copy is word for word
            src, i = n["from"].split("#"); o = SRC[src][int(i) - 1]
            assert (n["en"], n["te"]) == (o["en"], o["te"]), n["topic"][:40]
    for n in new:                                                                               # a new note brings no year or count of its own
        nums = [x for x in re.findall(r"\d(?:[\d,]*\d)?", n["en"]) if len(x) >= 3]
        assert all(x in n["topic"] or x in CHECKED or x in ALLOWED for x in nums), (n["topic"][:40], nums)
        assert all(x in n["te"] for x in nums), n["topic"][:40]                                 # Telugu carries the same figures


def test_group4_guide_says_what_the_notification_and_two_sources_say():
    kit = J("exam-kits/exams/tgpsc-group-4.json")
    official = " ".join((ROOT / "research/official/tgpsc-group4-scheme-syllabus-2022.txt").read_text(encoding="utf-8").split())
    lines = [it for sec in kit["guide"]["sections"] for it in sec["items"]]; text = " ".join(it["en"] for it in lines)
    assert all(it["en"] and it["te"] for it in lines) and len(lines) >= 15 and kit["guide"]["checked"] == "2026-12-06"
    assert "I GENERAL STUDIES 150 150 150" in official and "II SECRETARIAL ABILITIES 150 150 150" in official and "Total Marks 300" in official
    assert "conducted in English, Telugu and Urdu" in official and "English, Telugu and Urdu" in text and "Total: 300 marks" in text
    for said in ("8,180 posts", "about 9.51 lakh", "1 July 2023", "7,62,872", "7,61,198", "7,26,837", "9 February 2024", "November 2024", "No. 19/2022"):
        assert said in text, said
    assert round(762872 / 8180) == 93 and "about 93 people" in text                            # the one worked-out figure
    assert "no target" in text.lower() and not kit.get("target_pct")                           # no cut-off found, so no target
    assert set(kit["topics_te"]) == set(_lines("tgpsc-group-4")) and all(re.search(r"[ఀ-౿]", v) for v in kit["topics_te"].values())
    assert not re.search(r"guarantee|sure shot|crack", json.dumps(kit["guide"]), re.I)


def test_group1_guide_says_what_the_notification_and_two_sources_say():
    kit = J("exam-kits/exams/tgpsc-group-1.json")
    official = " ".join((ROOT / "research/official/tgpsc-group1-scheme-syllabus-2024.txt").read_text(encoding="utf-8").split())
    lines = [it for sec in kit["guide"]["sections"] for it in sec["items"]]; text = " ".join(it["en"] for it in lines)
    assert all(it["en"] and it["te"] for it in lines) and len(lines) >= 18 and kit["guide"]["checked"] == "2026-12-06"
    assert "TOTAL MARKS: 900" in official and "General English (Qualifying Test)" in official and "interview" not in official.lower()
    for said in ("900 marks", "150 objective questions, 150 marks, 2½ hours", "qualifying paper", "English, Telugu or Urdu", "No. 02/2024",
                 "563 posts", "October 2024", "30 March 2025", "5 February 2026"):
        assert said in text, said
    assert len(_lines("tgpsc-group-1")[27:]) == 75                                              # Papers II to VI: 5 official items in each of their 15 parts
    assert not kit.get("target_pct") and len(kit["resources"]["mocks"]) == 3                    # 2024 Preliminary Test paper and key, and the past-papers page
    assert not re.search(r"guarantee|sure shot|crack", json.dumps(kit["guide"]), re.I)
