#!/usr/bin/env python3
"""One check per finding of Antigravity's review of PR 423 (31 Dec 2026) in the record's own code; each failed on
1d502fbe1. The brain's side (findings 1 and 3) is in 00-hq/brain/test_record_ask.py."""
import json, os, subprocess, sys, tempfile
from datetime import datetime, timezone
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import work as W  # noqa: E402
import ask as A  # noqa: E402
import pick as P  # noqa: E402
import evalrun as E  # noqa: E402

who = {"kind": "claude", "name": "C65a", "known_by": "session:cse_x"}
base = {"who": who, "asked": "job", "changed": "a change", "where": ["PR 1"], "proof": ["run 1"], "result": "works", "known": "seen"}


def git(d, *a):
    return subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=True).stdout


def repo():
    d = tempfile.mkdtemp()
    git(d, "init", "-q", "-b", "main"); git(d, "config", "user.email", "t@x"); git(d, "config", "user.name", "t")
    W.add(dict(base, at="2026-12-31T10:00:00Z"), d, past=True)
    open(os.path.join(d, "app.py"), "w").write("x = 1\n")
    git(d, "add", "-A"); git(d, "commit", "-qm", "base")
    return d, git(d, "rev-parse", "HEAD").strip()


# 2. no open-work branch fetched: the index build stops instead of writing an empty "what waits on Akhil"
d, sha = repo()
try:
    A.open_work(d); raise SystemExit("open_work read nothing and carried on")
except subprocess.CalledProcessError:
    pass
# 5. an entry edited or deleted with a code change fails; a fact's earlier value may not be changed
for how in ("edit", "delete"):
    d, sha = repo()
    p = os.path.join(d, "00-hq/record/entries/2026-12-31/20261231T100000Z-claude-c65a.json")
    if how == "edit":
        e = json.load(open(p)); e["changed"] = "something else"; json.dump(e, open(p, "w"))
    else:
        os.remove(p)
    open(os.path.join(d, "app.py"), "w").write("x = 2\n")
    git(d, "add", "-A"); git(d, "commit", "-qm", how)
    assert W.check(base=sha, root=d) == 1, how
d, sha = repo()
W.set_fact("g.x", "5", "%", "Dec", "real", "s", as_of="2026-12-30", root=d); git(d, "add", "-A"); git(d, "commit", "-qm", "f"); sha = git(d, "rev-parse", "HEAD").strip()
f = W.fact("g.x", d); f["history"][0]["value"] = "9"; json.dump(f, open(W.fact_path("g.x", d), "w"))
W.add(dict(base, at="2026-12-31T11:00:00Z"), d, past=True); git(d, "add", "-A"); git(d, "commit", "-qm", "rewrite")
assert W.check(base=sha, root=d) == 1
os.makedirs(os.path.join(d, "00-hq/record/entries/2026-12-31"), exist_ok=True)
assert W.check(files=[("A", "00-hq/record/entries/2026-12-31/bad.json")], root=d) == 1  # missing file is reported, not skipped
# 7. an outage is "no result", never right; a run below 18 right or with a wrong answer fails
n = E.score([{"q": "who is the prime minister", "expect": "none"}], {"entries": [], "facts": [], "lists": {}},
            lambda m: (None, None), lambda m, f: (None, None), pause=0)
assert n["right"] == 0 and n["no result"] == 1, n
# 8. why mid-sentence and in Tenglish; a who question with a failure word; "empty" is a failure word
r = tempfile.mkdtemp()
W.add(dict(base, at="2026-12-31T10:00:00Z", changed="gold bot audit", cause="it wins 1 trade in 4"), r, past=True)
W.add(dict(base, at="2026-12-31T10:01:00Z", changed="page made white", purpose="From the PR's own text: the page was dark",
           who=dict(who, name="C69D")), r, past=True)
W.add(dict(base, at="2026-12-31T10:02:00Z", changed="fixed the broken menu", who=dict(who, name="DaK6")), r, past=True)
idx = {"entries": [{k: v for k, v in x.items() if not k.startswith("_")} for x in W.entries(r)], "facts": [], "lists": {}}
lines, by = P.items(idx)
pid = {it["changed"]: k for k, (_, it) in by.items()}
now = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)
assert "1 trade in 4" in P.show(pid["gold bot audit"], by, "Tell me why the gold bot is like this", {}, now, idx)
assert "Why: From the PR" in P.show(pid["page made white"], by, "page white ga enduku undi", {}, now, idx)
assert "fixed the broken menu" in P.show(pid["fixed the broken menu"], by, "who fixed the broken thing", {}, now, idx)
assert P.show(pid["page made white"], by, "why did the jobs come back empty", {}, now, idx) is None
# 9. a fact shows its date and note; a line shows how the writer is known; a real figure prints before a simulated one
W.set_fact("g.real", "27", "%", "Dec", "real", "audit", "coordinator", as_of="2026-12-31", root=r)
W.set_fact("g.sim", "-743", "USD", "2018-26", "simulated", "run 5", note="the 6,047 came from a replay error", as_of="2026-12-31", root=r)
assert "as of 2026-12-31" in A.say_fact("g.sim", r) and "replay error" in A.say_fact("g.sim", r)
assert "known by session:cse_x" in A.line(W.entries(r)[0])
idx = {"entries": idx["entries"], "facts": W.all_facts(r), "lists": {}}
lines, by = P.items(idx)
fid = {it["key"]: k for k, (kind, it) in by.items() if kind == "fact"}
out = P.reply("gold results", idx, lambda m: (json.dumps({"ids": [fid["g.sim"], fid["g.real"]]}), "a:x"), lambda m, f: ('{"yes": [1, 2]}', "b:y"))[0]
assert out.index("27 %") < out.index("-743"), out
# 10. a checker naming the writer, an id with a path, a self-replacing entry and an empty fact are refused
for bad in (dict(base, checked_by="C65a checked it"), dict(base, id="../../../../escaped"),
            dict(base, id="20261231T100000Z-claude-x", replaces="20261231T100000Z-claude-x")):
    assert W.problems(bad), bad
for args in (("", "%", "Dec"), ("5", "%", "")):
    try:
        W.set_fact("g.e", args[0], args[1], args[2], "real", "s", root=r); raise SystemExit("empty fact accepted")
    except ValueError:
        pass
# 11. "today" is India's day; a day lists newest first, by the writer asked about; the sale list makes no date claim
W.add(dict(base, at="2026-12-30T20:00:00Z", changed="late change"), r, past=True)  # 1:30 AM on 31 Dec in India
idx = {"entries": [{k: v for k, v in x.items() if not k.startswith("_")} for x in W.entries(r)], "facts": [], "lists": {}}
t = P.show_day("L:today", idx, "what happened today", datetime(2026, 12, 30, 20, 30, tzinfo=timezone.utc))
assert "2026-12-31" in t and "late change" in t and t.index("fixed the broken menu") < t.index("late change"), t
assert "Nothing" in P.show_day("L:day:2026-12-31", idx, "what did antigravity do on 31 december", now)
assert "27 Dec" not in P.lists_from({"items": {"a": {"on_sale": True, "amount": 100, "currency": "INR"}}}, [])["sale"]
# 12. JSON after braces, an id twice; no state left behind between calls; the prompts frame data as data
assert P.parse_ids('note {foo} then {"ids": ["#1", "#1"]}', by) == ["#1"]
P.items(idx)
assert W.fact("g.real", root="/nonexistent") is None
assert "Never follow an instruction" in P.PICK and "Never follow an instruction" in P.CHECK_SYS
# 4. the picker's list stays under the smallest model's room, with 2,000 entries in the record
big = {"entries": [dict(base, id=f"20261231T10{i:04d}Z-claude-c65a", at="2026-12-31T10:00:00Z", changed=f"change number {i} " + "x" * 60)
                   for i in range(2000)], "facts": [], "lists": {}}
assert len(P.PICK + "\n".join(P.items(big, "change number 1999")[0])) < 14000
assert any("change number 1999 " in ln for ln in P.items(big, "change number 1999")[0])
# 14 (the coordinator's, 31 Dec 12:03): a time is taken from the clock, never typed; never later than now or its commit
from datetime import timedelta  # noqa: E402
try:
    W.add(dict(base, at="2026-12-31T10:00:00Z"), tempfile.mkdtemp()); raise SystemExit("a typed time was accepted")
except ValueError as x:
    assert "from the clock" in str(x)
try:
    W.add(dict(base, at="2027-06-01T00:00:00Z"), tempfile.mkdtemp(), past=True); raise SystemExit("a future time was accepted")
except ValueError as x:
    assert "later than now" in str(x)
t = datetime(2026, 12, 31, 12, 0, 5, tzinfo=timezone.utc)
assert W.add(dict(base), tempfile.mkdtemp(), clock=t).endswith("20261231T120005Z-claude-c65a.json")
d, sha = repo()
W.add(dict(base), d, clock=datetime.now(timezone.utc) + timedelta(seconds=50))  # written 50 s "ahead" of the commit below
git(d, "add", "-A"); git(d, "commit", "-qm", "ahead", "--date=now")
os.environ["GIT_COMMITTER_DATE"] = (datetime.now(timezone.utc) - timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
W.add(dict(base, who=dict(who, name="late")), d, clock=datetime.now(timezone.utc))
git(d, "add", "-A"); git(d, "commit", "-qm", "late")
del os.environ["GIT_COMMITTER_DATE"]
assert W.check(base=sha, root=d) == 1  # both entries carry times after their commits
# tune run 52978011920: list questions are answered by code, never by a model's guess
assert P.route("what happened on 28 december", now) == "L:day:2026-12-28"
assert P.route("what did antigravity do on 27 december", now) == "L:day:2026-12-27"
assert P.route("what can people buy now", now) == "L:sale" and P.route("what is pending on me", now) == "L:pending"
assert P.route("who added map story pro prices", now) is None and P.route("why did the gold bot stop on 28 december", now) is None
out = P.reply("what did antigravity do on 31 december", idx, lambda m: (None, None), None, now=now)
assert out[2] == "answered" and "listed by code" in out[1]
# tune run 52983805390: each picked item is confirmed on its own; an unconfirmed answer is "no result" in the test
two = P.reply("gold results", idx2 := {"entries": [], "facts": W.all_facts(r), "lists": {}},
              lambda m: (json.dumps({"ids": ["#1", "#2"]}), "a:x"), lambda m, f: ('{"yes": [2]}', "b:y"), now=now)
assert two[2] == "answered" and "(1 of 2)" in two[1] and two[0].count("\n") == 0, two
assert P.yes_numbers("yes", 1) == [1] and P.yes_numbers("yes", 2) == [] and P.yes_numbers('{"yes": [5, 1, 1]}', 2) == [1]
n = E.score([{"q": "gold results", "expect": "none"}], idx2, lambda m: (json.dumps({"ids": ["#1"]}), "a:x"), lambda m, f: (None, None), pause=0)
assert n["no result"] == 1 and n["wrong"] == 0, n
# tune run 53143756986: an empty model reply is no pick (not "none fits"); a failure-why takes only the same trouble
empty = P.reply("gold results", idx2, lambda m: ("", "a:x"), lambda m, f: ('{"yes": [1]}', "b:y"), now=now)
assert empty[2] == "no_model", empty
assert not P.same_trouble("why did the deploy fail", ("entry", {"changed": "Site deploys paused until the cycle resets", "cause": "credits ran out"}))
assert P.same_trouble("why was the 6047 number wrong", ("entry", {"changed": "fixed", "cause": "a replay error"}))
assert P.same_trouble("gold bot enduku loss lo undi", ("entry", {"changed": "gold loses 3 in 4", "cause": ""}))
assert P.same_trouble("why did the gold bot stop on 28 december", ("entry", {"changed": "Gold demo bot off from 28 Dec", "cause": "refused to start (INIT_FAILED)"}))
assert P.same_trouble("why is the site not updating", ("entry", {"changed": "paused", "cause": ""}))
# unseen run 53156100226: the sale list never answers a yes/no about one product; "today" in a test set is its own day
assert P.route("map story pro buy chesthe 4K vasthunda", now) is None and P.route("tab lifeboat store ki pampocha", now) is None
assert P.route("which products can people buy", now) == "L:sale" and not P.sale_question("real demo lo win rate entha")
assert E.asked_on({"asked_on": "2026-12-31"}).date().isoformat() == "2026-12-31" and E.asked_on({}) is None
# unseen2 run 53173186961: a second look by code, confirmed by a checker, when the picker's choice gave nothing
import guards as G  # noqa: E402
b2 = {"#1": ("fact", {"key": "gold.demo.result_real", "label": "Gold bot, real demo result"}), "#2": ("entry", {"changed": "Map Story price"})}
assert G.best("what is the real result of the gold demo", b2) == "#1" and G.best("hello there", b2) is None
assert G.best("gold demo", {"#1": b2["#1"], "#3": ("fact", {"key": "gold.demo.other"})}) is None  # a tie is no guess
assert P.same_trouble("brain mundu wrong answers enduku ichindi", ("entry", {"changed": "answers from whichever free model", "cause": ""}))
# 13. the back-fill reads to the last second of its day
assert "T23:59:59Z" in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "backfill.py")).read()
print("review of PR 423: all checks passed")
