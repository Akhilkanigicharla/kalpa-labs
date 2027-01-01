"""A405: frozen topic ids. A student's ticks, revisions and mistakes are saved on their phone under the topic id, so an
id that disappears orphans that student's work. topic-ids.json is the list every kit must keep.

  python3 -m pytest 03-kits/tracker-app/tests/test_topic_ids.py -q      # check (no browser, under 2 s)
  python3 03-kits/tracker-app/tests/test_topic_ids.py --write           # add new ids; refuses while any id is missing

New topics and new kits are fine (run --write to freeze them). A missing id means the syllabus cutter or a syllabus edit
changed an id: put the old text back, or ship a migration in core.js that moves saved ticks to the new id first.
"""
import json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
FROZEN = HERE / "topic-ids.json"
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402


def current():
    """Ids each kit still serves. An id listed in kit["moved"] counts too: core.js moves its saved work to the new ids."""
    out = {}
    for k in build.exams():
        kj = build.kit_json(k)
        out[k["id"]] = [t["id"] for t in kj["topics"]] + list(kj.get("moved", {}))
    return out


def missing(frozen, now):
    """{kit: [ids]} for every frozen id (or whole kit) the build no longer makes."""
    out = {}
    for kit, ids in frozen.items():
        have = set(now.get(kit, []))
        gone = [i for i in ids if i not in have]
        if gone:
            out[kit] = gone
    return out


def load():
    return json.loads(FROZEN.read_text(encoding="utf-8"))


def test_frozen_file_is_well_formed():
    f = load()
    assert f and all(isinstance(v, list) and v for v in f.values())
    for kit, ids in f.items():
        assert len(ids) == len(set(ids)), f"{kit}: duplicate id in topic-ids.json"
        assert all(isinstance(i, str) and len(i) == 11 and i[0] == "t" for i in ids), kit


def test_no_frozen_topic_id_disappears():
    gone = missing(load(), current())
    assert not gone, "topic ids gone (saved ticks would be orphaned): " + "; ".join(f"{k}: {len(v)} e.g. {v[0]}" for k, v in gone.items())


def test_every_kit_is_frozen():
    new = sorted(set(current()) - set(load()))
    assert not new, f"kits not frozen yet, run tests/test_topic_ids.py --write: {new}"


def test_check_catches_one_part_id_changed_by_hand(monkeypatch):
    """The check must fail when one part of a cut line gets a new id (here: its text edited by hand)."""
    monkeypatch.setattr(build, "memory", lambda kid: {})          # notes are keyed by the line's text; this test is about ids only
    k = next(k for k in build.exams() if not (HERE.parent / "moved" / f"{k['id']}.json").exists() and any(not t["te"] and len(build.split_parts(t["en"])) > 1 for t in k["topics"]))
    before = {k["id"]: [x["id"] for x in build.kit_json(k)["topics"]]}
    assert missing(before, before) == {}
    t = next(t for t in k["topics"] if not t["te"] and len(build.split_parts(t["en"])) > 1)
    victim = build.tid(k["subjects"][t["sub"]]["en"], f"{t['en']}#1")
    t["en"] = t["en"].replace(" ", "  ", 1)                       # one extra space: same words, new id
    gone = missing(before, {k["id"]: [x["id"] for x in build.kit_json(k)["topics"]]})
    assert victim in before[k["id"]] and victim in gone.get(k["id"], [])


def write():
    frozen = load() if FROZEN.exists() else {}
    now = current()
    gone = missing(frozen, now)
    if gone:
        print("refused: frozen ids are missing, fix the syllabus or add a migration first:", {k: len(v) for k, v in gone.items()}, file=sys.stderr)
        return 1
    merged = {kit: frozen.get(kit, []) + [i for i in ids if i not in set(frozen.get(kit, []))] for kit, ids in sorted(now.items())}
    FROZEN.write_text(json.dumps(merged, indent=0, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"frozen {sum(map(len, merged.values()))} ids in {len(merged)} kits")
    return 0


if __name__ == "__main__":
    sys.exit(write() if "--write" in sys.argv else 0)
