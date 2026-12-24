"""A446 tests: python3 00-hq/agents/test_feeder.py"""
import datetime, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import feeder

ROOT = feeder.ROOT
WORLD_DIR = {"b1": "01-botbhai", "b2": "02-jobcard", "b3": "03-kits", "b4": "04-extensions", "b5": "05-deals",
             "b6": "06-finops", "b7": "07-trading", "b8": "08-microapps", "hq": "00-hq", "legal": "00-hq", "advisory": "00-hq"}  # A491 teams


def setup(queue):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "00-hq/tasks"))
    json.dump(queue, open(os.path.join(d, "00-hq/tasks/b1.json"), "w"))
    return d

R = [{"key": "post", "world": "b1", "owner": "Kavi", "days": "daily", "title": "t", "details": "d", "read": []},
     {"key": "wk", "world": "b1", "owner": "Kavi", "days": [1], "title": "t", "details": "d"},
     {"key": "x", "world": "b3", "owner": "Echo", "days": "daily", "title": "t", "details": "d"}]
MON, TUE = datetime.date(2026, 12, 7), datetime.date(2026, 12, 8)

d = setup([])
q, added, _ = feeder.feed("b1", MON, d, R)
assert added == ["R-b1-post-20261207"], added            # daily only on Monday, other world untouched
q, added, _ = feeder.feed("b1", TUE, d, R)
assert added == ["R-b1-post-20261208", "R-b1-wk-20261208"], added
d = setup([{"id": "R-b1-post-20261208", "status": "review"}])
_, added, _ = feeder.feed("b1", TUE, d, R)
assert added == ["R-b1-wk-20261208"], added                # idempotent: same id never added twice
d = setup([{"id": f"K{i}", "status": "todo"} for i in range(6)])
_, added, _ = feeder.feed("b1", TUE, d, R)
assert added == [], added                                  # backlog cap: no pile-up when the models are rate-limited

# A491: read_optional files join "read" only once they exist (draft legal pages before their PR merges)
d = setup([])
os.makedirs(os.path.join(d, "x"))
open(os.path.join(d, "x/here.md"), "w").write("hi")
Ropt = [{"key": "pages", "world": "b1", "owner": "Niti", "days": "daily", "title": "t", "details": "d", "read": ["a.md"],
         "read_optional": ["x/here.md", "x/not-yet.md"]}]
q, added, _ = feeder.feed("b1", MON, d, Ropt)
assert q[-1]["read"] == ["a.md", "x/here.md"], q[-1]["read"]

# real recipes: valid worlds, owners, unique keys per world, every read file exists, playbooks exist
recipes = json.load(open(os.path.join(ROOT, "00-hq/agents/recurring.json")))["recipes"]
seen = set()
for r in recipes:
    assert r["world"] in WORLD_DIR, r
    assert (r["world"], r["key"]) not in seen, r; seen.add((r["world"], r["key"]))
    assert r["owner"] and r["title"] and r["details"], r
    for f in r.get("read", []):
        assert os.path.exists(os.path.join(ROOT, f.split("#L")[0])), f  # "path#L1-L9" = a line range (runner.read_context)
    if r.get("playbook"):
        hits = [1 for dp, _, fs in os.walk(os.path.join(ROOT, "00-hq/vendor/agency-agents")) if r["playbook"] + ".md" in fs]
        hits += [1] if os.path.isfile(os.path.join(ROOT, "00-hq/agents/sops", r["playbook"] + ".md")) else []  # A479 role SOPs
        assert hits, r["playbook"]
# A613: a recipe that names a role hands it to the task, and the role is real
import sys as _s; _s.path.insert(0, os.path.join(ROOT, "00-hq/agents/org"))
import org  # noqa: E402
for r in recipes:
    if r.get("role"):
        role = org.roles()[r["role"]]
        assert r["owner"] in role["aliases"] and r["kind"] == role["kind"], r["key"]
Rrole = [{"key": "k", "world": "b1", "owner": "Atithi", "role": "design-first-visitor", "days": "daily", "title": "t", "details": "d"}]
q, added, _ = feeder.feed("b1", MON, setup([]), Rrole)
assert q[-1]["role"] == "design-first-visitor"
assert {r["world"] for r in recipes} == set(WORLD_DIR), "every world gets recurring work"
print("feeder: all tests passed")
