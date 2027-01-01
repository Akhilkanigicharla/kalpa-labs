"""python3 00-hq/agents/test_grounding.py: jobs get their files, and an empty answer never passes (31 Dec 2026)."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grounding as G
import runner

d = tempfile.mkdtemp()
for p, body in (("08-microapps/map-story/README.md", "map story"), ("00-hq/site/map-story/index.html", "<p>buy</p>"),
                ("00-hq/agents/company-facts.md", "facts"), ("03-kits/shop/shop.json", "{}")):
    os.makedirs(os.path.join(d, os.path.dirname(p)), exist_ok=True)
    open(os.path.join(d, p), "w").write(body)
paths = ["08-microapps/map-story/README.md", "00-hq/site/map-story/index.html", "00-hq/agents/company-facts.md", "03-kits/shop/shop.json"]
no_list = lambda url: b"{}"

# 1. a job's own list wins; then the open-work job's list; then "read:" in its steps; then the picker; else held
t = {"id": "x", "title": "anything", "read": ["00-hq/agents/company-facts.md", "missing.md"]}
assert G.ground(t, d, paths) and t["read"] == ["00-hq/agents/company-facts.md"]
t = {"id": "OW-a", "title": "anything", "details": "From the open-work list (the brain handed it out). Steps: x"}
assert G.ground(t, d, paths, fetch=lambda url: json.dumps({"read": ["03-kits/shop/shop.json"]}).encode()) and t["read"] == ["03-kits/shop/shop.json"]
t = {"id": "OW-b", "title": "a", "details": "Steps: do it; read: 00-hq/agents/company-facts.md, nope.md; proof: x"}
assert G.ground(t, d, paths, fetch=no_list) and t["read"] == ["00-hq/agents/company-facts.md"]
t = {"id": "y", "title": "Three questions buyers ask about Map Story"}
assert G.ground(t, d, paths, fetch=no_list) and "08-microapps/map-story/README.md" in t["read"]
t = {"id": "z", "title": "Plan the winter garden party", "status": "todo"}
assert not G.ground(t, d, paths, fetch=no_list) and t["status"] == "held" and "no repo file" in t["held_reason"]

# 2. hollow answers: a refusal, "UNVERIFIED", too short, or no file named
long = "Map Story sells a made video for 499 rupees. " * 6
assert "could not do the job" in G.hollow("I cannot complete this task because the required source files are not provided. " + long)
assert G.hollow("All UNVERIFIED claims below. " + long) == ""  # one honest flag alone is not empty work
assert "names none of the files" in G.hollow(long, ["08-microapps/map-story/README.md"], cite=True)
assert G.hollow(long, ["08-microapps/map-story/README.md"]) == ""  # a post or caption never names internal files
assert G.hollow(long + " (source: map-story/README.md)", ["08-microapps/map-story/README.md"], cite=True) == ""

rows = "".join(f"{i}. Buyer kind {i} pays for a made video. (Source: UNVERIFIED)\n" for i in range(6))
assert "claims say UNVERIFIED" in G.hollow(long + rows + "1. Teachers (Source: 08-microapps/map-story/README.md)", [], cite=True)
assert G.hollow(long + "1. a (Source: a/b.md) 2. b (Source: a/c.md) 3. c (Source: UNVERIFIED)", [], cite=True) == ""

# 3. a judge's PASS on a hollow answer becomes a FIX, carried to the next try; a grounded PASS still passes
task = {"id": "OW-c", "title": "t", "status": "todo", "read": ["08-microapps/map-story/README.md"], "proof": "each row names a file"}
res = {"draft": "I cannot complete this task because the required source files are not provided. " + long, "model": "m",
       "verdict": "PASS\nscores: accuracy 5/5", "vmodel": "v"}
assert runner.apply(task, res, root=d) == "todo" and "could not do the job" in task["vigil_notes"] and not task.get("output")
res = {"draft": long, "model": "m", "verdict": "PASS", "vmodel": "v"}
assert runner.apply(task, res, root=d) == "todo" and "names none of the files" in task["vigil_notes"]
res = {"draft": long + " Source: README.md.", "model": "m", "verdict": "PASS", "vmodel": "v"}
assert runner.apply(task, res, root=d) == "review" and task["output"].endswith("OW-c.md")

# 4. hollow answers already in review or done are reopened with the reason
os.makedirs(os.path.join(d, "00-hq/knowledge"), exist_ok=True)
open(os.path.join(d, "00-hq/knowledge/OW-d.md"), "w").write("# OW-d\n\n_Agent: x · Vigil: PASS 5/5_\n\nI cannot complete this task because the required source files are not provided.")
q = [{"id": "OW-d", "status": "done", "output": "00-hq/knowledge/OW-d.md"}, {"id": "OW-c", **task}]
assert G.reopen(q, d) == ["OW-d"] and q[0]["status"] == "todo" and q[0]["tries"] == 0 and "Reopened" in q[0]["vigil_notes"]
assert q[1]["status"] == "review"  # a grounded answer stays
print("grounding: all checks passed")

# Written jobs: every recipe loads, becomes a task with its files, and the code check holds back thin answers.
import recipes  # noqa: E402
grounding = G
book = recipes.load_all()
assert len(book) >= 3, book.keys()
for r in book.values():
    t = recipes.to_task(r)
    assert all(os.path.exists(os.path.join(grounding.ROOT, p)) for p in t["read"]), (r["id"], t["read"])
    assert grounding.ground(t) and "Steps:\n1. " in t["details"] and t["check"] == r["check"]
c = {"table_rows_min": 2, "every_row_names_a_file": True}
good = "| A | B |\n|---|---|\n| x | 00-hq/a/b.md |\n| y | 00-hq/c/d.json |"
assert recipes.check(good, c) == "", recipes.check(good, c)
assert "at least 2 rows" in recipes.check("| A |\n|---|\n| x 00-hq/a/b.md |", c)
assert "name no file" in recipes.check("| A | B |\n|---|---|\n| x | 00-hq/a/b.md |\n| y | no file |", c)
steps = "\n".join(f"{i}. step {i} (00-hq/x/y.md)" for i in range(1, 7)) + "\nrefund within 24 hours"
assert recipes.check(steps, {"numbered_steps_min": 6, "every_row_names_a_file": True, "mentions": ["24 hours", "refund"]}) == ""
assert 'leaves out "refund"' in recipes.check(steps.replace("refund", "money back"), {"mentions": ["refund"]})
rt = recipes.to_task(book["R03-price-check"])
assert "rows" in grounding.hollow("| P | Q |\n|---|---|\n| a | 00-hq/agents/company-facts.md |", rt["read"], rt)
assert recipes.check("| A | B |\n|---|---|\n| x | company-facts.md |\n| y | money-loop.json |", c, ["00-hq/status/money-loop.json", "00-hq/agents/company-facts.md"]) == ""
assert "name no file" in recipes.check("| A | B |\n|---|---|\n| x | COMPANY FACTS |\n| y | money-loop.json |", c, ["00-hq/status/money-loop.json"])

# After three failures a job moves once to another model; the second time it is set aside with one line.
route = [("K", "u", "m1"), ("K", "u", "m2")]
t = {"id": "x", "vigil_notes": "FIX:\n- price wrong", "tries": 3}
assert G.retry_or_reject(t, {"model": "m1"}, False) == "todo"
assert G.retry_or_reject(t, {"model": "m1"}, True) == "todo" and t["tries"] == 1 and t["avoid_models"] == ["m1"]
assert [m[2] for m in G.avoid(route, t)] == ["m2"] and "Moved to another model" in t["vigil_notes"]
t["vigil_notes"] = "FIX:\n- still wrong"
assert G.retry_or_reject(t, {"model": "m2"}, True) == "rejected" and t["vigil_notes"].startswith("Set aside after m1, m2")
assert G.avoid(route, {"avoid_models": ["m1", "m2"]}) == route  # nothing else left: the whole route
import tempfile as _tf  # noqa: E402
from datetime import datetime as _dt, timezone as _tz  # noqa: E402
qd = _tf.mkdtemp(); qp = os.path.join(qd, "recipes.json")
os.makedirs(os.path.join(qd, "00-hq/knowledge")); os.makedirs(os.path.join(qd, "00-hq/agents"))
import shutil  # noqa: E402
shutil.copy(os.path.join(grounding.ROOT, "00-hq/agents/price_check.py"), os.path.join(qd, "00-hq/agents/price_check.py"))
shutil.copy(os.path.join(grounding.ROOT, "00-hq/agents/company-facts.md"), os.path.join(qd, "00-hq/agents/company-facts.md"))
day = _dt(2027, 1, 1, tzinfo=_tz.utc)
added = recipes.feed(qp, day, root=qd)
assert added[0].startswith("R01") and len(added) == 3, added  # money jobs first, then by id
q = json.load(open(qp)); r03 = [t for t in q if t["recipe"] == "R03-price-check"][0]
assert r03["status"] == "review" and "prices found" in open(os.path.join(qd, r03["output"])).read()
assert recipes.feed(qp, day, root=qd) == []  # nothing twice while one is open or the gap has not passed
assert "quota_share" and __import__("quota_share").allowed(100, "recipes") == 85
print("recipes: all checks passed")
