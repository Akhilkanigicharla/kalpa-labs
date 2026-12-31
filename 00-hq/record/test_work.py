#!/usr/bin/env python3
"""work.py: entries are one file each and never edited; a checker is never the writer; real and simulated facts never
replace each other; disputed values are both shown; "why" answers only from a recorded cause."""
import os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import work as W  # noqa: E402
import ask as A  # noqa: E402

r = tempfile.mkdtemp()
who = {"kind": "claude", "name": "C65a", "known_by": "session:cse_x"}
e = {"who": who, "asked": "job OW-x", "changed": "grounding: jobs name their files", "where": ["PR 417"],
     "proof": ["run 1"], "result": "works", "known": "seen", "cause": "jobs went out with no files, so models refused",
     "at": "2026-12-31T10:00:00Z"}
p = W.add(e, r)
assert p.endswith("00-hq/record/entries/2026-12-31/20261231T100000Z-claude-c65a.json"), p
try:
    W.add(e, r); raise SystemExit("an entry was written twice")
except ValueError as x:
    assert "never edited" in str(x)
for bad, why in ((dict(e, checked_by="C65a", at="2026-12-31T10:00:01Z"), "checked_by may not be the writer"),
                 (dict(e, result="done", at="2026-12-31T10:00:02Z"), "result must be"),
                 (dict(e, who={"kind": "claude", "name": "y"}, at="2026-12-31T10:00:03Z"), "known_by"),
                 (dict(e, proof=[], at="2026-12-31T10:00:04Z"), "missing proof")):
    try:
        W.add(bad, r); raise SystemExit(f"accepted: {why}")
    except ValueError as x:
        assert why in str(x), (why, str(x))
es = W.entries(r)
assert len(es) == 1 and not es[0]["_checked"]
# why: from the cause field only
w = A.why("why did the brain's jobs come back empty files refused", r)
assert w["cause"].startswith("jobs went out") and "not checked yet" in w["line"]
assert A.why("why is the home page white", r)["cause"] is None
# a correction replaces, and the replaced entry no longer answers
W.add(dict(e, at="2026-12-31T11:00:00Z", cause="no files were attached by code", replaces=es[0]["id"]), r)
assert A.why("jobs empty files refused", r)["cause"] == "no files were attached by code"
# facts: simulated replaced by simulated; real is its own key; disputed shows both
W.set_fact("gold.v2_2.profit_double_costs", "6047", "USD", "2018-2026 walk-forward", "simulated", "entry-brain-2026-12-24.md", as_of="2026-12-24", root=r)
W.set_fact("gold.v2_2.profit_double_costs", "-743", "USD", "2018-2026 broker lots", "simulated", "GitHub run 51720556180", "Kw7Z", as_of="2026-12-25", root=r)
c = W.current("gold.v2_2.profit_double_costs", r)
assert [v["value"] for v in c["values"]] == ["-743"] and not c["disputed"]
f = W.fact("gold.v2_2.profit_double_costs", r)
assert f["history"][0]["status"] == "replaced" and f["history"][0]["replaced_by"] == "2026-12-25"
try:
    W.set_fact("gold.v2_2.profit_double_costs", "-70", "USD", "11-24 Dec", "real", "demo", root=r); raise SystemExit("real replaced simulated")
except ValueError as x:
    assert "needs its own key" in str(x)
W.set_fact("gold.demo.win_rate", "25%", "of trades", "11-24 Dec 2026", "real", "demo record", as_of="2026-12-24", root=r)
W.set_fact("gold.demo.win_rate", "27%", "of trades", "27 Nov-24 Dec 2026", "real", "other count", dispute=True, as_of="2026-12-31", root=r)
c = W.current("gold.demo.win_rate", r)
assert c["disputed"] and len(c["values"]) == 2 and "disputed, both shown" in A.say_fact("gold.demo.win_rate", r)
assert "(simulated" in A.say_fact("gold.v2_2.profit_double_costs", r) and "checked by Kw7Z" in A.say_fact("gold.v2_2.profit_double_costs", r)
# check: code without an entry is reported; warn mode never fails
assert W.check(files=["00-hq/agents/x.py"], warn=True, root=r) == 0
assert W.check(files=["00-hq/agents/x.py"], root=r) == 1
assert W.check(files=["00-hq/agents/x.py", "00-hq/record/entries/2026-12-31/20261231T100000Z-claude-c65a.json"], root=r) == 0
W.use({"entries": W.entries(r), "facts": W.all_facts(r)})  # the brain's way: from the index, no files
assert A.reply("why did the brain's jobs come back empty files refused").startswith("no files were attached")
assert A.reply("gold demo win rate").startswith("gold.demo.win_rate: 25%") and A.reply("gold price today") is None
assert "No root cause" in A.reply("why is the home page white")
W.use(None)
print("work record: all checks passed")
