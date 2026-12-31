"""TGPSC syllabus = TGPSC's own words (Akhil, 6 Dec 2026: an aspirant found our reworded lines did not match the notification).

Every topic the student sees must be one of the official numbered items, word for word, in the official order,
with nothing added and nothing missing. Telugu sits beside it and keeps every number and year.
"""
import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "engine"))
import official_syllabus as O  # noqa: E402


def _official(spec):
    return [it for _, _, its in O.kit_items(spec) for it in its]


def test_group2_topics_are_the_official_items_word_for_word():
    off = _official(O.G2)
    y = yaml.safe_load((ROOT / "engine/exams/tgpsc-group2.yaml").read_text(encoding="utf-8"))
    seen = [t["en"] for s in y["subjects"] for t in s["topics"]]
    assert seen == off and len(off) == 61                                  # same items, same order, nothing added or missing
    e = json.loads((ROOT / "exam-kits/exams/tgpsc-group-2.json").read_text(encoding="utf-8"))
    assert [t for p in e["papers"] for s in p["sections"] for t in s["topics"]] == off
    assert "Current Affairs – Regional, National & International." in off[0] and off[10] == "11. Basic English. ( 10th Class Standard)"
    for s in y["subjects"]:
        for t in s["topics"]:
            te = t["te"]
            assert re.search(r"[ఀ-౿]", te) and te.split(" ")[0] == t["en"].split(" ")[0], t["en"][:30]   # same item number
            for n in re.findall(r"\b(?:1[89]\d\d|20\d\d|371|610)\b", t["en"]):
                assert n in te, (t["en"][:30], n)


def test_group3_topics_are_the_official_items_word_for_word():
    off = _official(O.G3)
    y = yaml.safe_load((ROOT / "engine/exams/tgpsc-group3.yaml").read_text(encoding="utf-8"))
    assert [t["en"] for s in y["subjects"] for t in s["topics"]] == off and len(off) == 46
    e = json.loads((ROOT / "exam-kits/exams/tgpsc-group-3.json").read_text(encoding="utf-8"))
    assert [t for p in e["papers"] for s in p["sections"] for t in s["topics"]] == off
    assert off[10] == "11. Basic English. (8th Class Standard)" and off[11].startswith("1. Satavahanas, Ikshvakus, Vishnukundins, Mudigonda")
    for s in y["subjects"]:
        for t in s["topics"]:
            assert re.search(r"[ఀ-౿]", t["te"]) and t["te"].split(" ")[0] == t["en"].split(" ")[0], t["en"][:30]
            for n in re.findall(r"\b(?:1[89]\d\d|20\d\d)\b", t["en"]):
                assert n in t["te"], (t["en"][:30], n)


def test_group1_topics_are_the_official_items_word_for_word():
    off = O.g1_items()
    e = json.loads((ROOT / "exam-kits/exams/tgpsc-group-1.json").read_text(encoding="utf-8"))
    secs = [s for p in e["papers"] for s in p["sections"]]
    assert [(s["name"], s["topics"]) for s in secs] == [(s, its) for _, s, its in off]           # every section and item, in order
    assert [len(its) for _, _, its in off] == [13, 8, 2, 2, 2] + [5] * 15 and e["papers"][1]["marks"] == 900
    te = e["topics_te"]
    for s in secs:
        assert re.search(r"[ఀ-౿]", s["name_te"]), s["name"]
        for t in s["topics"]:
            assert re.search(r"[ఀ-౿]", te[t]) and te[t].split(" ")[0] == t.split(" ")[0], t[:30]
            for n in re.findall(r"\b(?:1[89]\d\d|20\d\d|371|610)\b", t):
                assert n in te[t], (t[:30], n)


def test_group4_topics_are_the_official_items_word_for_word():
    off = O.g4_items()
    e = json.loads((ROOT / "exam-kits/exams/tgpsc-group-4.json").read_text(encoding="utf-8"))
    secs = [s for p in e["papers"] for s in p["sections"]]
    assert [(s["name"], s["topics"]) for s in secs] == [(s, its) for _, s, its in off] and [len(i) for _, _, i in off] == [11, 5]
    assert "topics_detail" in e                                                   # expanded into study sub-topics while keeping official items as head
    for t in (x for s in secs for x in s["topics"]):
        te = e["topics_te"][t]
        assert re.search(r"[ఀ-౿]", te) and te.split(" ")[0] == t.split(" ")[0], t
    paper = json.loads((ROOT / "exam-kits/mocks/tgpsc-group-4-paper2-1.json").read_text(encoding="utf-8"))
    assert [x["en"] for x in paper["sections"]] == off[1][2]                      # the practice paper's sections are Paper-II's items
