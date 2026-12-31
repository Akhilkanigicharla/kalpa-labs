#!/usr/bin/env python3
"""Tests for autoship.py (Akhil, 19 Dec 2026: research, improve, update and deploy as automatic jobs, no Claude).
Standard library + git only; no network, no model, nothing sent. A temporary git repo with a local 'origin' plays GitHub."""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402

ok = fail = 0


def t(name, cond):
    global ok, fail
    print(("  ✓ " if cond else "  ✗ ") + name)
    ok, fail = ok + bool(cond), fail + (not cond)


POL = A.load(A.POLICY)
UTC = dt.timezone.utc

# ---- the policy file itself
t("policy: every product file is allowed", all(A.path_ok(f, POL)[0] for p in POL["products"] for f in p["files"]))
t("policy: every product file exists", all(os.path.isfile(os.path.join(A.ROOT, f)) for p in POL["products"] for f in p["files"]))
t("policy: gate workflows exist and can be started by hand", all(
    "workflow_dispatch" in open(os.path.join(A.ROOT, ".github/workflows", w)).read() for w in POL["gates"]["workflows"]))
t("policy: Kalpa quality is a gate", "quality.yml" in POL["gates"]["workflows"])
t("policy: deploy keeps the apps off and deploys in reserve",
  POL["deploy"]["stage_apps"] is False and POL["deploy"]["reserve_deploys"] >= 1)

# ---- paths
for path, want in [("00-hq/site/index.html", True), ("00-hq/site/kits/index.html", True), ("03-kits/tracker-app/web/app.css", True),
                   ("00-hq/site/privacy.html", False), ("00-hq/site/netlify/functions/kit-order.mjs", False),
                   ("00-hq/site/netlify.toml", False), ("00-hq/autoship/policy.json", False), (".github/workflows/quality.yml", False),
                   ("00-hq/site/kits/pay/x/index.html", False), ("03-kits/tracker-app/web/sw.js", False), ("../etc/passwd", False),
                   ("00-hq/site/sitemap.xml", False), ("05-deals/site/index.html", False), ("00-hq/site/kits/ssc-cgl/index.html", False)]:
    t(f"path {path} -> {'allowed' if want else 'refused'}", A.path_ok(path, POL)[0] is want)

# ---- diff + scope
DIFF = """diff --git a/00-hq/site/index.html b/00-hq/site/index.html
--- a/00-hq/site/index.html
+++ b/00-hq/site/index.html
@@ -10 +10 @@
-<img src="og.png">
+<img src="og.png" width="1200" height="630" alt="Kalpa Labs">
"""
d = A.parse_diff(DIFF)
t("parse_diff reads added + removed lines", d["00-hq/site/index.html"] == {"added": ['<img src="og.png" width="1200" height="630" alt="Kalpa Labs">'],
                                                                          "removed": ['<img src="og.png">']})
t("small allowed html change is in scope", A.check_change([("1", "1", "00-hq/site/index.html")], d, POL) == [])
price = A.parse_diff(DIFF.replace('alt="Kalpa Labs"', 'alt="Kits from ₹149"'))
t("a price on a changed line is refused", any("protected" in p for p in A.check_change([("1", "1", "00-hq/site/index.html")], price, POL)))
removed_price = A.parse_diff(DIFF.replace('-<img src="og.png">', '-<p>₹199 only</p>'))
t("removing a price line is refused too", A.check_change([("1", "1", "00-hq/site/index.html")], removed_price, POL) != [])
ext = A.parse_diff(DIFF.replace('<img src="og.png" width', '<script src="https://cdn.example.com/x.js"></script><img src="og.png" width'))
t("an outside script is refused", A.check_change([("1", "1", "00-hq/site/index.html")], ext, POL) != [])
t("too many lines is refused", any("lines" in p for p in A.check_change([("50", "20", "00-hq/site/index.html")], d, POL)))
t("too many files is refused", any("files" in p for p in A.check_change(
    [("1", "0", "00-hq/site/index.html"), ("1", "0", "00-hq/site/404.html"), ("1", "0", "00-hq/site/tap.css"),
     ("1", "0", "00-hq/site/llms.txt")], {}, POL)))
t("binary change is refused", any("binary" in p for p in A.check_change([("-", "-", "00-hq/site/index.html")], {}, POL)))
t("payment function is refused", any("forbidden" in p for p in A.check_change([("1", "0", "00-hq/site/netlify/functions/kit-order.mjs")], {}, POL)))
t("a logic change needs a test", any("test" in p for p in A.check_change([("2", "1", "03-kits/tracker-app/web/app.js")], {}, POL)))
t("logic change with its test is fine", A.check_change([("2", "1", "03-kits/tracker-app/web/app.js"),
                                                        ("5", "0", "03-kits/tracker-app/tests/test_app.py")], {}, POL) == [])
t("no change is not shipped", A.check_change([], {}, POL) == ["no change"])
t("inline onload handler refused (CSP blocks it live)", A.line_hits(['<link rel="stylesheet" href="/tap.css" media="print" onload="this.media=\'all\'">'], POL) != [])
t("inline script refused, script file allowed", A.line_hits(["<script>alert(1)</script>"], POL) != [] and A.line_hits(['<script src="/tap.js" defer></script>'], POL) == [])
t("secret-looking line refused", A.line_hits(["const API_KEY = 'x'"], POL) != [])

# ---- pause switch and /shipgo
tmp = tempfile.mkdtemp()
cpath = os.path.join(tmp, "control.json")
A.save(cpath, {"paused": False})
t("/shipoff pauses", "paused" in A.set_control("/shipoff", path=cpath) and A.load(cpath)["paused"] is True)
t("/ship_on (underscore) resumes", "on again" in A.set_control("/ship_on", path=cpath) and A.load(cpath)["paused"] is False)
at = dt.datetime(2026, 12, 19, 12, 0, tzinfo=UTC)
A.set_control("/shipgo", path=cpath, at=at)
t("/shipgo records the time", A.load(cpath)["go_at"] == "2026-12-19T12:00:00Z")
t("unknown command changes nothing", A.set_control("/pause", path=cpath) == "" and "paused_at" in A.load(cpath))
t("GitHub variable AUTOSHIP=off pauses", A.control({"AUTOSHIP": "off"})["paused"] is True)
t("no variable = follow control.json", A.control({})["paused"] is False)

# ---- research: evidence must be real, scope decides ready / needs_sir
prod = POL["products"][0]
sigs = ["lighthouse: Image elements do not have explicit width and height (score 0.50) at <img src=\"og.png\">"]
ideas = ["simple-icons/simple-icons (20000 stars): icons https://github.com/simple-icons/simple-icons"]
q = {"items": []}
good = {"title": "Give the hero image a width and height", "why": "stops layout shift on phones",
        "evidence": "Image elements do not have explicit width and height", "files": ["00-hq/site/index.html"], "change": "add width/height"}
t("real evidence + allowed file = ready", A.validate_proposal(good, prod, sigs, ideas, POL, q)[0] == "ready")
t("invented evidence is dropped", A.validate_proposal({**good, "evidence": "users say the page is slow"}, prod, sigs, ideas, POL, q)[0] == "drop")
t("a GitHub link counts as evidence", A.validate_proposal({**good, "evidence": "https://github.com/simple-icons/simple-icons"},
                                                          prod, sigs, ideas, POL, q)[0] == "ready")
t("privacy page waits for Akhil", A.validate_proposal({**good, "files": ["00-hq/site/privacy.html"]}, prod, sigs, ideas, POL, q)[0] == "needs_sir")
t("price talk waits for Akhil", A.validate_proposal({**good, "change": "show the price ₹149 bigger"}, prod, sigs, ideas, POL, q)[0] == "needs_sir")
t("missing file is dropped", A.validate_proposal({**good, "files": ["00-hq/site/kits/notes/nope.html"]}, prod, sigs, ideas, POL, q)[0] == "drop")
q["items"].append({"id": A.proposal_id(prod["id"], good["title"]), "status": "merged"})
t("same idea twice is dropped", A.validate_proposal(good, prod, sigs, ideas, POL, q)[0] == "drop")
t("parse_json reads fenced JSON lists", A.parse_json('```json\n[{"title": "x"}]\n```') == [{"title": "x"}])
t("parse_json survives prose around JSON", A.parse_json('Sure! {"verdict": "APPROVE"} done') == {"verdict": "APPROVE"})

# ---- signals: lighthouse report + checks, forbidden-file findings dropped
lh = {"audits": {
    "unsized-images": {"title": "Image elements do not have explicit width and height", "score": 0.5, "scoreDisplayMode": "metricSavings",
                       "details": {"items": [{"node": {"snippet": '<img src="og.png">'}}]}},
    "color-contrast": {"title": "Background and foreground colors do not have a sufficient contrast ratio", "score": 0,
                       "scoreDisplayMode": "binary"},
    "fine": {"title": "Fine", "score": 1, "scoreDisplayMode": "binary"},
    "info": {"title": "Info only", "score": None, "scoreDisplayMode": "informative"}}}
os.makedirs(os.path.join(tmp, "lh"))
A.save(os.path.join(tmp, "lh", "hq-site.json"), lh)
fake = lambda cmd: (["   WARN Input caps: 00-hq/site/netlify/functions/tlb-buy.mjs  no input length cap",
                     "   WARN Headings: 00-hq/site/index.html  two h1"] if "eng_check.py" in cmd[1] else [])
s = A.signals(prod, POL, run=fake, root=tmp, lh_dir=os.path.join(tmp, "lh"))
t("lighthouse failing audits become findings, worst first", s[0].startswith("lighthouse: Background and foreground")
  and any("og.png" in x for x in s))
t("passing and info audits are not findings", not any("Fine" in x or "Info only" in x for x in s))
t("finding about a payment function is dropped", not any("tlb-buy" in x for x in s))
t("finding about an allowed page is kept", any("two h1" in x for x in s))

lh_app = {"categories": {"seo": {"auditRefs": [{"id": "is-crawlable"}]}},
          "audits": {"is-crawlable": {"title": "Page is blocked from indexing", "score": 0, "scoreDisplayMode": "binary"},
                     "color-contrast": {"title": "Low contrast", "score": 0, "scoreDisplayMode": "binary"}}}
A.save(os.path.join(tmp, "lh", "app.json"), lh_app)
la = A.lighthouse_lines(os.path.join(tmp, "lh", "app.json"), skip_categories=["seo"])
t("noindex app: its SEO audits are not findings, others are", la == ["lighthouse: Low contrast (score 0.00)"])
t("making the tracker indexable is refused", A.line_hits(['<meta name="robots" content="index">'], POL) != [])
t("removing a build placeholder is refused", A.line_hits(["<title>{{exam}} tracker</title>"], POL) != [])
calls = []
ideas = A.github_ideas(["a b", "c d"], "tok", fetch=lambda path, tok: calls.append(path) or {"items": [
    {"full_name": "o/r", "stargazers_count": 999, "description": "x", "html_url": "https://github.com/o/r"}]})
t("GitHub search: short queries, one line per project", len(calls) == 2 and ideas == ["o/r (999 stars): x https://github.com/o/r"])

# ---- coder edits
os.makedirs(os.path.join(tmp, "w"))
with open(os.path.join(tmp, "w", "a.html"), "w") as f:
    f.write("<h1>Hi</h1>\n<img src=og.png>\n<p>x</p>\n<p>x</p>\n")
okk, pr = A.apply_edits([{"file": "w/a.html", "search": "<img src=og.png>", "replace": "<img src=og.png alt=\"\">"}], ["w/a.html"], root=tmp)
t("an exact unique edit is applied", okk and 'alt=""' in open(os.path.join(tmp, "w", "a.html")).read())
okk, pr = A.apply_edits([{"file": "w/a.html", "search": "<p>x</p>", "replace": "<p>y</p>"}], ["w/a.html"], root=tmp)
t("an edit whose text appears twice is refused", not okk and "2 times" in pr[0])
okk, pr = A.apply_edits([{"file": "w/b.html", "search": "a", "replace": "b"}], ["w/a.html"], root=tmp)
t("an edit to a file outside the proposal is refused", not okk)
before = open(os.path.join(tmp, "w", "a.html")).read()
okk, pr = A.apply_edits([{"file": "w/a.html", "search": "<h1>Hi</h1>", "replace": "<h1>Hello</h1>"},
                         {"file": "w/a.html", "search": "missing", "replace": "z"}], ["w/a.html"], root=tmp)
t("one bad edit = nothing written", not okk and open(os.path.join(tmp, "w", "a.html")).read() == before)
t("no edits = nothing", A.apply_edits([], ["w/a.html"], root=tmp)[0] is False)

# ---- review verdict
t("APPROVE passes", A.review_verdict('{"verdict": "APPROVE", "reasons": ["ok"]}')[0] is True)
t("REJECT fails", A.review_verdict('{"verdict": "REJECT", "reasons": ["adds tracking"]}')[0] is False)
t("unclear answer fails", A.review_verdict("looks good to me")[0] is False)

# ---- gates: newest run per workflow on this exact commit
since = dt.datetime(2026, 12, 19, 10, 0, tzinfo=UTC)
runs = [{"path": ".github/workflows/quality.yml", "head_sha": "abc", "created_at": "2026-12-19T10:05:00Z", "status": "completed", "conclusion": "failure"},
        {"path": ".github/workflows/quality.yml", "head_sha": "abc", "created_at": "2026-12-19T10:20:00Z", "status": "completed", "conclusion": "success"},
        {"path": ".github/workflows/quality.yml", "head_sha": "old", "created_at": "2026-12-19T10:30:00Z", "status": "completed", "conclusion": "success"},
        {"path": ".github/workflows/sloplint.yml", "head_sha": "abc", "created_at": "2026-12-19T09:00:00Z", "status": "completed", "conclusion": "success"}]
g = A.gate_runs(runs, "abc", since)
t("gate uses the newest run of this commit", g["quality.yml"]["conclusion"] == "success")
t("a run from before the start does not count", "sloplint.yml" not in g)

# ---- deploy plan
c_auto = {"sha": "a" * 40, "at": "2026-12-19T11:00:00+00:00", "subject": "Autoship: alt text", "body": "x\n\nAutoship-Id: S1",
          "files": ["00-hq/site/index.html"]}
c_other = {"sha": "b" * 40, "at": "2026-12-19T11:30:00+00:00", "subject": "Payments: PayPal", "body": "",
           "files": ["00-hq/site/netlify/functions/app-paypal-order.mjs"]}
c_fake = {**c_auto, "sha": "c" * 40, "files": ["00-hq/site/privacy.html"]}
auto, held = A.classify([c_auto, c_other, c_fake], POL, {})
t("autoship commit inside the rules is automatic", [c["sha"][0] for c in auto] == ["a"])
t("other commits and out-of-rules autoship commits are held", [c["sha"][0] for c in held] == ["b", "c"])
auto, held = A.classify([c_auto, c_other], POL, {"go_at": "2026-12-19T12:00:00Z"})
t("/shipgo after a commit lets it go", held == [] and auto[1].get("by_go"))
auto, held = A.classify([c_auto, c_other], POL, {"go_at": "2026-12-19T11:15:00Z"})
t("/shipgo does not cover later commits", [c["sha"][0] for c in held] == ["b"])

D = dt.date(2026, 12, 19)
rows = [{"date": dt.date(2026, 12, 3), "site": "kalpa-labs", "credits": 15 * 5}]  # 75 used, plenty left
t("paused wins", A.plan(POL, {"paused": True}, {}, "h", False, [c_auto], rows, D)["action"] == "paused")
t("nothing new = none", A.plan(POL, {}, {}, "h", True, [c_auto], rows, D)["action"] == "none")
t("held changes = held", A.plan(POL, {}, {}, "h", False, [c_auto, c_other], rows, D)["action"] == "held")
t("only autoship changes + budget = go", A.plan(POL, {}, {}, "h", False, [c_auto], rows, D)["action"] == "go")
t("one automatic deploy every 2 days", A.plan(POL, {}, {"last_auto_deploy_date": "2026-12-18"}, "h", False, [c_auto], rows, D)["action"] == "wait")
t("/shipgo skips the 2-day wait", A.plan(POL, {"go_at": "2026-12-19T12:00:00Z"}, {"last_auto_deploy_date": "2026-12-18"}, "h", False,
                                         [c_other], rows, D)["action"] == "go")
rows_low = [{"date": dt.date(2026, 12, 3), "site": "kalpa-labs", "credits": 210}]  # 2 deploys left before the 240 cap
t("keeps a deploy in reserve for Akhil", A.plan(POL, {}, {}, "h", False, [c_auto], rows_low, D)["action"] == "go")
rows_lower = [{"date": dt.date(2026, 12, 3), "site": "kalpa-labs", "credits": 225}]  # 1 left: reserve
t("last deploy of the month stays with Akhil", A.plan(POL, {}, {}, "h", False, [c_auto], rows_lower, D)["action"] == "wait")
rel = {"by": "Akhil, chat 25 Dec 12:55 UTC", "at": "2026-12-19T10:00:00Z", "expires": "2026-12-20T10:00:00Z"}
noon = dt.datetime(2026, 12, 19, 12, 0, tzinfo=dt.timezone.utc)
t("no word from Akhil = the reserve stays", A.reserve_release({}, noon) is None)
t("a release without whose word it is = none", A.reserve_release({"reserve_release": dict(rel, by=" ")}, noon) is None)
t("a release after it expires = none", A.reserve_release({"reserve_release": rel}, noon + dt.timedelta(days=2)) is None)
t("Akhil's release counts before it expires", A.reserve_release({"reserve_release": rel}, noon) == rel)
_now = A.now
A.now = lambda: noon
t("his word releases the last deploy of the month",
  A.plan(POL, {"reserve_release": rel}, {}, "h", False, [c_auto], rows_lower, D)["action"] == "go")
t("his word does not pass held changes", A.plan(POL, {"reserve_release": rel}, {}, "h", False, [c_auto, c_other], rows_lower, D)["action"] == "held")
rows_none = [{"date": dt.date(2026, 12, 3), "site": "kalpa-labs", "credits": 240}]  # nothing left
t("his word cannot spend past the Netlify cap", A.plan(POL, {"reserve_release": rel}, {}, "h", False, [c_auto], rows_none, D)["action"] == "wait")
A.now = _now
rows_today = rows + [{"date": D, "site": "kalpa-labs", "credits": 15}]
t("one deploy a day (budget tool)", A.plan(POL, {}, {}, "h", False, [c_auto], rows_today, D)["action"] == "wait")

# ---- Telegram never needs a token to run
sent = []
t("notify without a token prints instead", A.notify({}, "hello") is False)
t("notify sends to the CEO chat", A.notify({"TELEGRAM_BOT_TOKEN": "x", "CEO_CHAT_ID": "1"}, "hi", post=lambda u, d: sent.append(json.loads(d))) and
  sent[0]["chat_id"] == "1" and sent[0]["text"] == "hi")


# ---- whole loop in a throwaway repo: code -> check-diff -> merge (git route) -> deploy-plan sees an autoship commit
def sh(*a, cwd):
    return subprocess.run(a, cwd=cwd, check=True, capture_output=True, text=True).stdout


repo, origin = os.path.join(tmp, "repo"), os.path.join(tmp, "origin.git")
sh("git", "init", "-q", "--bare", "-b", "main", origin, cwd=tmp)
sh("git", "clone", "-q", origin, repo, cwd=tmp)
for k, v in (("user.name", "t"), ("user.email", "t@example.com")):
    sh("git", "config", k, v, cwd=repo)
os.makedirs(os.path.join(repo, "00-hq/site"))
os.makedirs(os.path.join(repo, "00-hq/autoship"))
with open(os.path.join(repo, "00-hq/site/index.html"), "w") as f:
    f.write("<h1>Kalpa</h1>\n<img src=og.png>\n")
sh("git", "add", "-A", cwd=repo); sh("git", "commit", "-qm", "start", cwd=repo); sh("git", "push", "-q", "origin", "main", cwd=repo)
live = sh("git", "rev-parse", "HEAD", cwd=repo).strip()
tmp_pol = tempfile.mkdtemp()
saved = (A.ROOT, A.QUEUE, A.STATE, A.CONTROL)
A.POLICY = os.path.join(tmp_pol, "policy.json"); A.save(A.POLICY, {**POL, "site_hold_until": ""})  # today's hold must not decide the test
A.B.SPECS = os.path.join(repo, "none.json")  # the builder's own list has its own tests (test_build_tasks.py)
A.ROOT, A.QUEUE, A.STATE, A.CONTROL = repo, os.path.join(repo, "00-hq/autoship/queue.json"), os.path.join(repo, "00-hq/autoship/state.json"), cpath
A.save(cpath, {"paused": False})
A.save(A.QUEUE, {"items": [{"id": "S1", "product": "hq-site", "status": "ready", "title": "Alt text on the hero image", "why": "a11y",
                            "evidence": "e", "files": ["00-hq/site/index.html"], "change": "add alt", "check": "seo", "tries": 0}]})
A.save(A.STATE, {"last_deployed_commit": live})
old_call = A.runner.call
FIRST = A.runner.ROUTES["code"][0][2]
A.runner.call = lambda models, msg, env, post: (('{"edits": []}', FIRST) if models[0][2] == FIRST else
                                                ('{"edits": [{"file": "00-hq/site/index.html", "search": "<img src=og.png>", '
                                                 '"replace": "<img src=og.png alt=\\"Kalpa Labs\\">"}]}', models[0][2]))
A.runner.load_usage = A.runner.save_usage = lambda *a, **k: None
rc = A.main(["code"], env={"OPENROUTER_API_KEY": "x"})
t("code: free model's edit applied and in scope", rc == 0 and "alt=" in open(os.path.join(repo, "00-hq/site/index.html")).read())
t("code: an empty answer goes to the next free model, which is recorded", A.load(A.QUEUE)["items"][0]["status"] == "coded"
  and A.load(A.QUEUE)["items"][0]["coder_model"] == A.runner.ROUTES["code"][1][2])
sh("git", "checkout", "-qb", "autoship/S1", cwd=repo)
sh("git", "commit", "-qam", "autoship S1", cwd=repo)
tested = sh("git", "rev-parse", "HEAD", cwd=repo).strip()
t("check-diff: branch in scope", A.main(["check-diff", "--base", live], env={}) == 0)
sh("git", "push", "-q", "origin", "autoship/S1", cwd=repo)
sh("git", "checkout", "-q", "main", cwd=repo)


def no_pr(method, path, token, body=None):
    import urllib.error
    raise urllib.error.HTTPError(path, 403, "GitHub Actions is not permitted to create pull requests", {}, None)


A.gh_req = no_pr
rc = A.main(["merge", "--branch", "autoship/S1", "--id", "S1", "--sha", tested], env={"GITHUB_TOKEN": "x"})
remote_log = sh("git", "log", "-1", "--format=%B", "origin/main", cwd=repo) if rc == 0 else ""
sh("git", "fetch", "-q", "origin", cwd=repo)
remote_log = sh("git", "log", "-1", "--format=%B", "origin/main", cwd=repo)
t("merge: squashed onto main with the Autoship-Id line (no pull request allowed)", rc == 0 and "Autoship-Id: S1" in remote_log)
t("merge: queue says merged", A.load(A.QUEUE)["items"][0]["status"] == "merged")
head = sh("git", "rev-parse", "origin/main", cwd=repo).strip()
commits = A.source_commits(live, head, POL["deploy"]["paths"])
t("deploy plan: the merged change is an autoship commit", len(commits) == 1 and A.classify(commits, POL, {})[1] == [])
t("deploy plan: go with budget left", A.plan(POL, {}, {}, head, False, commits, rows, D)["action"] == "go")
A.runner.call = old_call
A.ROOT, A.QUEUE, A.STATE, A.CONTROL = saved
shutil.rmtree(tmp, ignore_errors=True)

# ---- one word = one deploy: recording the deploy removes Akhil's release
import types
rdir = tempfile.mkdtemp()
_c, _s, _d = A.CONTROL, A.STATE, A.DEPLOYS
A.CONTROL, A.STATE, A.DEPLOYS = (os.path.join(rdir, n) for n in ("control.json", "state.json", "deploys.csv"))
A.save(A.CONTROL, {"paused": False, "reserve_release": {"by": "Akhil", "at": "2026-12-25T12:55:00Z", "expires": "2099-01-01T00:00:00Z"}})
A.cmd_record(types.SimpleNamespace(sha="abc1234def", deploy_id="d1", rolled_back_to=""), {})
t("a made deploy uses up the release", "reserve_release" not in A.load(A.CONTROL) and A.reserve_release(A.load(A.CONTROL)) is None)
A.CONTROL, A.STATE, A.DEPLOYS = _c, _s, _d
shutil.rmtree(rdir, ignore_errors=True)

print(f"\nautoship tests: {ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
