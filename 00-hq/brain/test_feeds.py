#!/usr/bin/env python3
"""The brain as the hub (feeds.py): the shared record, the marketing queue and the wiki reach the brain's record by code,
once each, with who and where; a source that can't be read says so instead of "nothing happened". No network."""
import json, os, sqlite3, sys, tempfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import record  # noqa: E402
import feeds  # noqa: E402

NOW = datetime(2027, 1, 1, 18, 0, tzinfo=timezone.utc)
SINCE = NOW - timedelta(hours=48)
INDEX = {"entries": [
    {"id": "20270101T155551Z-claude-c65a", "at": "2027-01-01T15:55:51Z", "who": {"kind": "claude", "name": "C65a"},
     "changed": "Record answers: sale list only for what-can-people-buy", "cause": "unseen run 12 of 20", "result": "partial",
     "where": ["PR423"], "next": ["Tune again"]},
    {"id": "20270101T120000Z-antigravity-review", "at": "2027-01-01T12:00:00Z", "who": {"kind": "antigravity", "name": "Antigravity"},
     "changed": "Gold tests: five weak points found", "result": "works", "where": "gold tests"},
    {"id": "20261220T100000Z-claude-old", "at": "2026-12-20T10:00:00Z", "who": {"kind": "claude", "name": "old"}, "changed": "too old"}],
    "facts": [{"key": "gold.demo.result_real", "kind": "real", "history": [
        {"value": "-250.36", "unit": "USD", "as_of": "2026-12-31", "period": "44 trades"},
        {"value": "-222.74", "unit": "USD", "as_of": "2027-01-01", "period": "47 closed trades", "checked_by": "gold thread"}]},
        {"key": "old.fact", "kind": "simulated", "history": [{"value": "1", "as_of": "2026-12-01"}]}]}
QUEUE = {"items": [{"id": "20270101-tg-evening", "world": "b3", "channels": ["telegram"], "status": "waiting",
                    "due": "2027-01-01T13:00:00+00:00", "text": "the post's words never reach the record"}]}


def brain(files, db=""):
    return SimpleNamespace(gh=SimpleNamespace(file=lambda p: files.get(p)), notion_db=lambda: db, st=SimpleNamespace(d={}))


# 1. the shared record: new entries with who (Claude or Antigravity) and why; each fact's newest value; nothing old
rows = feeds.shared_record(brain({"00-hq/record/index.json": json.dumps(INDEX)}), SINCE)
whats = [r["what"] for r in rows]
assert any(w.startswith("C65a: Record answers") and "Why: unseen run" in w for w in whats), whats
assert any(w.startswith("Antigravity: Gold tests") for w in whats) and not any("too old" in w for w in whats)
assert any("gold.demo.result_real: -222.74 USD (real" in w for w in whats) and not any("old.fact" in w for w in whats)
assert [r["who"] for r in rows][:2] == ["claude:C65a", "antigravity:Antigravity"] and rows[0]["next"] == "Tune again"
try:
    feeds.shared_record(brain({}), SINCE)
    raise AssertionError("a missing index must say it was not read")
except record.NotRead:
    pass

# 2. posts: each post's state, never its words; no file for two days is "not read"
with mock.patch.object(record, "now_utc", lambda: NOW):
    rows = feeds.posts(brain({"00-hq/marketing/autopilot/queue/2027-01-01.json": json.dumps(QUEUE)}), SINCE)
    assert rows == [] and "words" not in json.dumps(rows)  # a post already past due but still waiting shows in standing()
    try:
        feeds.posts(brain({}), SINCE)
        raise AssertionError("no queue file must say it was not read")
    except record.NotRead:
        pass

# 2b. brain.gh.file raises on a missing file (GitHub 404): today's queue not written yet must not hide yesterday's news
def gh404(files):
    def f(p):
        if p not in files:
            raise RuntimeError(f"GitHub 404 on /repos/x/contents/{p}")
        return files[p]
    return f
yb = brain({})
yb.gh.file = gh404({"00-hq/marketing/autopilot/queue/2026-12-31.json": json.dumps({"items": [dict(QUEUE["items"][0], status="posted")]})})
with mock.patch.object(record, "now_utc", lambda: NOW):
    got = feeds.posts(yb, SINCE)
assert [r["result"] for r in got] == ["posted"], got
yb.gh.file = gh404({})
try:
    with mock.patch.object(record, "now_utc", lambda: NOW):
        feeds.posts(yb, SINCE)
    raise AssertionError("no queue file at all must say it was not read")
except record.NotRead:
    pass

# 3. wiki: titles of pages changed since, from the brain's own search file
d = os.path.join(tempfile.mkdtemp(), "notion.sqlite")
db = sqlite3.connect(d)
db.execute("CREATE TABLE kb (title TEXT, body TEXT, src TEXT, kind TEXT, date TEXT)")
db.executemany("INSERT INTO kb VALUES (?,?,?,?,?)", [("Gold rules", "x", "Notion: Gold rules", "notion", "2027-01-01"),
                                                    ("Gold rules", "y", "Notion: Gold rules", "notion", "2027-01-01"),
                                                    ("Old page", "z", "Notion: Old page", "notion", "2026-12-01")])
db.commit()
db.close()
rows = feeds.wiki(brain({}, d), SINCE)
assert [r["what"] for r in rows] == ["wiki page changed: Gold rules"] and rows[0]["source"].endswith("Gold rules"), rows

# 5. the bridge thread's attack on 467 (2 Jan 2027): one state per id, the newest only, timed when first seen
b = brain({"00-hq/record/index.json": json.dumps(INDEX)})
feeds.shared_record(b, SINCE)
idx2 = json.loads(json.dumps(INDEX))
idx2["facts"][0]["history"].append({"value": "-210.10", "unit": "USD", "as_of": "2027-01-01", "period": "48 closed trades"})
later = SINCE + timedelta(minutes=30)
b.gh.file = lambda p: json.dumps(idx2)
rows = feeds.shared_record(b, later)
fx = [r for r in rows if r["what"].startswith("fact ")]
assert len(fx) == 1 and "-210.10 USD" in fx[0]["what"] and "was -222.74 USD" in fx[0]["what"], fx
now_lines = feeds.standing(b, NOW + timedelta(minutes=30))
gold = [x for x in now_lines if "gold.demo.result_real" in x]
assert len(gold) == 1 and "-210.10" in gold[0] and "-222.74" not in gold[0], now_lines
# posts: waiting -> posted gives one change line, and "now" shows only posted; new plans are one planned line, not news
q = {"items": [dict(QUEUE["items"][0])] + [{"id": f"p{i}", "world": "b3", "channels": ["x"], "status": "waiting",
                                            "due": "2027-01-02T10:00:00+00:00"} for i in range(14)]}
pb = brain({"00-hq/marketing/autopilot/queue/2027-01-01.json": json.dumps(q)})
with mock.patch.object(record, "now_utc", lambda: NOW):
    assert feeds.posts(pb, SINCE) == []  # all new plans: nothing is news yet
    q["items"][0]["status"] = "posted"
    pb.gh.file = lambda p: json.dumps(q) if p.endswith("2027-01-01.json") else None
    ch = feeds.posts(pb, SINCE + timedelta(minutes=30))
assert [r["what"] for r in ch] == ["post 20270101-tg-evening (b3, telegram): waiting -> posted"], ch
view = feeds.standing(pb, NOW)
assert any("20270101-tg-evening" in v and ": posted" in v for v in view) and not any(": waiting" in v for v in view), view
assert "posts planned: 14, next at 02 Jan 15:30 IST" in view, view

# 4. all three are sources of the one record, after the old nine
names = [n for n, _ in record.SOURCES]
assert names[-3:] == ["shared record", "posts", "wiki"] and len(names) == 12
print("feeds: all checks passed")
