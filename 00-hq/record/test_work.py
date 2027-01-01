#!/usr/bin/env python3
"""work.py: entries are one file each and never edited; a checker is never the writer; real and simulated facts never
replace each other; disputed values are both shown; "why" answers only from a recorded cause."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import work as W  # noqa: E402
import ask as A  # noqa: E402

r = tempfile.mkdtemp()
who = {"kind": "claude", "name": "C65a", "known_by": "session:cse_x"}
e = {"who": who, "asked": "job OW-x", "changed": "grounding: jobs name their files", "where": ["PR 417"],
     "proof": ["run 1"], "result": "works", "known": "seen", "cause": "jobs went out with no files, so models refused",
     "at": "2026-12-31T10:00:00Z"}
p = W.add(e, r, past=True)
assert p.endswith("00-hq/record/entries/2026-12-31/20261231T100000Z-claude-c65a.json"), p
try:
    W.add(dict(e, id="20261231T100000Z-claude-c65a"), r, past=True); raise SystemExit("an entry was written twice")
except ValueError as x:
    assert "never edited" in str(x)
for bad, why in ((dict(e, checked_by="C65a", at="2026-12-31T10:00:01Z"), "checked_by may not be the writer"),
                 (dict(e, result="done", at="2026-12-31T10:00:02Z"), "result must be"),
                 (dict(e, who={"kind": "claude", "name": "y"}, at="2026-12-31T10:00:03Z"), "known_by"),
                 (dict(e, proof=[], at="2026-12-31T10:00:04Z"), "missing proof")):
    try:
        W.add(bad, r, past=True); raise SystemExit(f"accepted: {why}")
    except ValueError as x:
        assert why in str(x), (why, str(x))
es = W.entries(r)
assert len(es) == 1 and not es[0]["_checked"]
# a correction replaces the old entry
W.add(dict(e, at="2026-12-31T11:00:00Z", cause="no files were attached by code", replaces=es[0]["id"]), r, past=True)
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
assert c["disputed"] and len(c["values"]) == 2 and "Disputed, both shown" in A.say_fact("gold.demo.win_rate", r)
assert "simulated figure" in A.say_fact("gold.v2_2.profit_double_costs", r) and "checked by Kw7Z" in A.say_fact("gold.v2_2.profit_double_costs", r)
# check: code without an entry is reported; warn mode never fails
assert W.check(files=["00-hq/agents/x.py"], warn=True, root=r) == 0
assert W.check(files=["00-hq/agents/x.py"], root=r) == 1
assert W.check(files=["00-hq/agents/x.py", "00-hq/record/entries/2026-12-31/20261231T100000Z-claude-c65a.json"], root=r) == 0
print("work record: all checks passed")

# pick.py: a model only picks ids; code refuses unknown ids and prints; a second family confirms; no model = exact only
import pick as P  # noqa: E402
W.add(dict({k: v for k, v in e.items() if k != "cause"}, at="2026-12-31T12:00:00Z", changed="site: home page white", purpose="From the PR's own text (before the change): the page was dark"), r, past=True)
idx = {"entries": [{k: v for k, v in x.items() if not k.startswith("_")} for x in W.entries(r)], "facts": W.all_facts(r),
       "lists": {"sale": "On sale: Map Story skill Rs 299", "pending": ""}}
lines, by = P.items(idx)
ids = {it["changed"]: pid for pid, (kind, it) in by.items() if kind == "entry"}
fact_id = next(pid for pid, (kind, it) in by.items() if kind == "fact" and it["key"] == "gold.demo.win_rate")
say = lambda ids_: (lambda m: (json.dumps({"ids": [i.replace("#", "") if i.startswith("#") else i for i in ids_]}), "fam-a"))  # noqa: E731
from testfakes import prove  # noqa: E402
yes, no = prove(), (lambda m, f: ('{"yes": []}', "fam-b"))
out, how, _ = P.reply("gold bot win rate entha", idx, say([fact_id]), yes)
assert "Disputed, both shown" in out and "exact check by fam-b" in how
junk = P.reply("gold bot win rate", idx, say(["e999", "rm -rf"]), yes)  # ids not in the list are never followed:
assert "rm -rf" not in junk[0] and ("second look by code" in junk[1] or junk[0] == "Not in the record."), junk  # code's own match, checked
assert P.reply("gold bot win rate", idx, say([fact_id]), no)[0] == "Not in the record."  # the second family says no
assert P.reply("why did the site fail", idx, say([ids["site: home page white"]]), yes)[0] == "Not in the record."  # purpose, not a failure cause
assert "Why: From the PR's own text" in P.reply("why is the page white now", idx, say([ids["site: home page white"]]), yes)[0]
assert P.reply("what can people buy", idx, say(["L:sale"]), yes)[0].startswith("On sale")
assert "for 2026-12-31" in P.reply("what happened on 31 december", idx, say(["L:day:2026-12-31"]), yes)[0]
assert P.reply("anything", idx, lambda m: ("I think the answer is 42", "fam-a"), yes)[0] == "Not in the record."
assert P.reply("gold bot win rate entha", idx)[0] == "Not in the record."  # no model: no loose match
print("pick: all checks passed")
