#!/usr/bin/env python3
"""Autoship: Kalpa improves and ships its live products by itself, with no Claude session (Akhil, 19 Dec 2026: "Make sure
searching enhancing and updating and pushing into production all in automate jobs even your tokens out the deployment must
be happen"; same day: "Run everything on Oracle or n8n or GitHub").

Loop (GitHub Actions, started by the Oracle timer; free models through 00-hq/agents/runner.py routes):
  research   reads each live product's own check results (engineering, SEO, design polish, open bugs) and the top GitHub
             projects for it, asks a free model for at most 2 small changes each, and keeps a proposal only if its evidence
             is one of those real lines and its files are inside policy.json "allowed" (else it waits for Akhil).
  code       a free coding model turns the oldest ready proposal into exact search/replace edits (max 3 files, 60 lines).
  check-diff the change on the branch must pass policy.json again: paths, size, no price/payment/legal/secret/script lines,
             logic files need a test.
  wait       Kalpa quality, sloplint and lighthouse run on the branch's exact commit (they include gitleaks, TruffleHog,
             the 390 px tap sweep light + dark, SEO, polish, engineering checks and the no-Claude guard); all must pass.
  review     a free model from another family than the coder reads the diff and must answer APPROVE.
  merge      squash onto main with an "Autoship-Id:" line (pull request when GitHub allows Actions to open one).
  deploy-plan once a day: is there anything new on the live site, was all of it made by autoship inside the rules, is the
             Netlify budget fine, is it paused? Anything not made by autoship waits until Akhil sends /shipgo.
  record / rollback / notify   write deploys.csv + state.json, restore the last good deploy, tell Akhil on Telegram.

Never: secrets, prices, payment settings, legal pages, policy text, customer messages, workflows, this folder's own rules.
Pause: /shipoff in the Kalpa Telegram bot chat (00-hq/marketing/autopilot reads it), or the GitHub variable AUTOSHIP=off.

  python3 00-hq/autoship/autoship.py research [--dry-run]
  python3 00-hq/autoship/autoship.py code [--dry-run]           -> edits the work tree, prints the proposal id
  python3 00-hq/autoship/autoship.py check-diff --base SHA
  python3 00-hq/autoship/autoship.py wait --ref BRANCH --sha SHA
  python3 00-hq/autoship/autoship.py review --base SHA --id ID --coder-model MODEL
  python3 00-hq/autoship/autoship.py merge --branch BRANCH --id ID --sha SHA
  python3 00-hq/autoship/autoship.py deploy-plan [--sha SHA]
  python3 00-hq/autoship/autoship.py record --deploy-id ID --sha SHA [--rolled-back-to ID]
  python3 00-hq/autoship/autoship.py notify TEXT | status
Standard library only (git + the GitHub REST API). Prints no tokens.
"""
from __future__ import annotations

import argparse, csv, datetime as dt, fnmatch, hashlib, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents"))
sys.path.insert(0, os.path.join(ROOT, "00-hq", "tools"))
import runner  # noqa: E402  (free-model routes, daily quotas, call())
import build_tasks as B, second_try, ui_rules  # noqa: E402  (the free builder: queued company work, not only site findings)
from findings import github_ideas, lighthouse_lines, run_lines  # noqa: E402,F401
from reserve import reserve_release  # noqa: E402  (Akhil's one-deploy release of the kept-back deploy)

POLICY = os.path.join(HERE, "policy.json")
CONTROL = os.path.join(HERE, "control.json")
STATE = os.path.join(HERE, "state.json")
QUEUE = os.path.join(HERE, "queue.json")
DEPLOYS = os.path.join(ROOT, "00-hq", "log", "deploys.csv")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
REPO = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")
API = "https://api.github.com"
TRAILER = "Autoship-Id:"
TEST_RX = re.compile(r"(^|/)(tests?/|test_)|\.test\.m?js$")


def load(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_ts(s):
    return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def git(*args, cwd=None, check=True):
    r = subprocess.run(["git", *args], cwd=cwd or ROOT, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args[:3])} failed: {r.stderr.strip()[:300]}")
    return r.stdout


# ------------------------------------------------------------------ rules (policy.json)
def policy_for(item_id):
    items = load(QUEUE, {"items": []})["items"]
    return B.profile(load(POLICY), next((i for i in items if i["id"] == item_id), {}))


def path_ok(path, pol):
    """(ok, why). Forbidden wins over allowed; anything not allowed is out of scope."""
    p = path.replace("\\", "/")
    if ".." in p.split("/") or p.startswith("/"):
        return False, "path leaves the repo"
    for pat in pol["forbidden"]:
        if fnmatch.fnmatch(p, pat):
            return False, f"forbidden ({pat})"
    if any(fnmatch.fnmatch(p, pat) for pat in pol["allowed"]):
        return True, "allowed"
    return False, "not in the allowed list"


def line_hits(lines, pol):
    hits = []
    for pat in pol["forbidden_lines"]:
        rx = re.compile(pat, re.I)
        if any(rx.search(l) for l in lines):
            hits.append(pat)
    return hits


def is_test(path):
    return bool(TEST_RX.search(path))


def parse_diff(text):
    """Unified diff (-U0 is fine) -> {file: {"added": [...], "removed": [...]}}."""
    out, cur = {}, None
    for line in text.splitlines():
        if line.startswith("diff --git "):
            cur = None
        elif line.startswith("+++ "):
            name = line[4:].strip()
            if name != "/dev/null":
                cur = name[2:] if name.startswith("b/") else name
                out.setdefault(cur, {"added": [], "removed": []})
        elif line.startswith("--- "):
            name = line[4:].strip()
            if name != "/dev/null":
                old = name[2:] if name.startswith("a/") else name
                out.setdefault(old, {"added": [], "removed": []})
                cur = old
        elif cur and line.startswith("+") and not line.startswith("+++"):
            out[cur]["added"].append(line[1:])
        elif cur and line.startswith("-") and not line.startswith("---"):
            out[cur]["removed"].append(line[1:])
    return out


def check_change(numstat, diff, pol):
    """numstat: [(added, removed, path)] with '-' for binary; diff: parse_diff(). -> list of problems ([] = in scope)."""
    lim, problems = pol["limits"], []
    if not numstat:
        return ["no change"]
    if len(numstat) > lim["max_files"]:
        problems.append(f"{len(numstat)} files changed (max {lim['max_files']})")
    total = 0
    for a, r, path in numstat:
        if a == "-" or r == "-":
            problems.append(f"{path}: binary change")
            continue
        total += int(a) + int(r)
        ok, why = path_ok(path, pol)
        if not ok:
            problems.append(f"{path}: {why}")
    if total > lim["max_lines"]:
        problems.append(f"{total} lines changed (max {lim['max_lines']})")
    for path, d in diff.items():
        hits = line_hits(d["added"] + d["removed"], pol)
        if hits:
            problems.append(f"{path}: touches a protected line ({', '.join(hits[:3])})")
    paths = [p for _, _, p in numstat]
    logic = [p for p in paths if os.path.splitext(p)[1] in pol["test_required_for"] and not is_test(p)]
    if logic and not any(is_test(p) for p in paths):
        problems.append(f"logic change without a test ({', '.join(logic)})")
    return problems


def work_change(files, cwd=None):
    """Uncommitted edits to the proposal's files vs HEAD (what the coder just wrote; the queue file is not part of it)."""
    ns = [tuple(l.split("\t", 2)) for l in git("diff", "--numstat", "HEAD", "--", *files, cwd=cwd).splitlines()]
    return ns, parse_diff(git("diff", "-U0", "HEAD", "--", *files, cwd=cwd))


def git_change(base, head="HEAD", cwd=None):
    ns = []
    for line in git("diff", "--numstat", f"{base}..{head}", cwd=cwd).splitlines():
        a, r, p = line.split("\t", 2)
        ns.append((a, r, p))
    return ns, parse_diff(git("diff", "-U0", f"{base}..{head}", cwd=cwd))


# ------------------------------------------------------------------ pause switch + go (Telegram /shipoff /shipon /shipgo)
def control(env=None):
    env = os.environ if env is None else env
    c = load(CONTROL, {}) or {}
    c.setdefault("paused", False)
    if str(env.get("AUTOSHIP", "")).strip().lower() in ("off", "pause", "paused", "stop", "0", "false"):
        c["paused"], c["paused_by"] = True, "GitHub variable AUTOSHIP"
    return c


def set_control(cmd, by="telegram", path=CONTROL, at=None):
    """Akhil's commands. Returns the reply line. /shipgo = 'what is on main now may go live at the next deploy slot'."""
    c = load(path, {}) or {}
    at = at or now()
    cmd = cmd.strip().lower().replace("_", "")
    if cmd == "/shipoff":
        c.update(paused=True, paused_at=iso(at), paused_by=by)
        msg = "Autoship paused: no new changes, merges or deploys until you send /shipon."
    elif cmd == "/shipon":
        c.update(paused=False, resumed_at=iso(at))
        msg = "Autoship is on again. Next research 09:55 IST, deploy check 20:25 IST."
    elif cmd == "/shipgo":
        c.update(go_at=iso(at), go_by=by)
        msg = ("Go noted: the site changes waiting on main now may go live at the next deploy check (20:25 IST), "
               "after every check passes and if the Netlify budget allows.")
    elif cmd == "/shipstatus":
        return status_text(c)
    else:
        return ""
    save(path, c)
    return msg


def status_text(c=None):
    c = c or control()
    q, st = load(QUEUE, {"items": []}), load(STATE, {}) or {}
    n = {}
    for it in q["items"]:
        n[it["status"]] = n.get(it["status"], 0) + 1
    return (f"Autoship: {'PAUSED' if c.get('paused') else 'on'}. Ideas ready {n.get('ready', 0)}, merged {n.get('merged', 0)}, "
            f"waiting for you {n.get('needs_sir', 0)}. Last deploy {st.get('last_deploy_id', '?')[:8]} "
            f"({st.get('last_deploy_at', '?')[:10]}). Commands: /shipoff /shipon /shipgo /shipstatus")


# ------------------------------------------------------------------ research
def touches_forbidden(line, pol):
    """A finding about a file autoship may never change is no use to it (e.g. payment functions)."""
    for tok in line.split():
        tok = tok.strip("'\",:;()[]")
        if "/" in tok and any(fnmatch.fnmatch(tok, f) for f in pol["forbidden"]):
            return True
    return False


def signals(product, pol, run=run_lines, root=ROOT, lh_dir=None):
    """Real findings for one product: lines from its own checks. Only these (or a GitHub link) count as evidence."""
    out = []
    if lh_dir:
        out += lighthouse_lines(os.path.join(lh_dir, f"{product['id']}.json"), skip_categories=product.get("skip_lighthouse", ()))
    for line in run(["python3", "00-hq/tools/eng_check.py", product["world"]]):
        if re.match(r"\s*WARN\b", line):
            out.append("eng: " + re.sub(r"\s+", " ", line.strip())[:220])
    if product.get("seo", True):
        for line in run(["python3", "00-hq/site/tests/test_seo.py", product["folder"], product["url"]]):
            if re.match(r"\s*(WARN|FAIL)\b", line):
                out.append("seo: " + line.strip()[:220])
    names = [os.path.basename(f) for f in product["files"]]
    for line in run(["node", "00-hq/design/polishcheck.mjs"]):
        if re.search(r"\b(WARN|FAIL)\b", line) and any(n in line for n in names):
            out.append("polish: " + line.strip()[:220])
    bugs = os.path.join(root, "00-hq", "BUGS.md")
    if os.path.exists(bugs):
        for line in open(bugs, encoding="utf-8"):
            low = line.lower()
            if "|" in line and "open" in low and (product["id"] in low or any(n.lower() in low for n in names)):
                out.append("bug: " + re.sub(r"\s+", " ", line.strip(" |\n"))[:220])
    seen, uniq = set(), []
    for s in out:
        if s not in seen and not touches_forbidden(s, pol):
            seen.add(s)
            uniq.append(s)
    return uniq[:30]


RESEARCH_SYS = """You improve one live product of Kalpa Labs, a one-person company in Hyderabad. You may only suggest SMALL changes
(one idea = at most 3 files, at most 60 changed lines) to the files listed. Never touch prices, payments, legal text, policies,
secrets, scripts from other sites, or customer messages. The site's Content-Security-Policy blocks inline scripts and
onload=/onclick= attributes, so never suggest them. Every idea must fix or improve one finding below; copy that finding
line EXACTLY into "evidence" (or a GitHub link from the list). No finding, no idea. Plain English, no hype.
Answer ONLY a JSON list (max 2 items): [{"title": "...", "why": "...", "evidence": "...", "files": ["path"], "change": "what
exactly to change, where", "check": "which existing test or check proves it"}]. Answer [] if nothing is worth doing."""


def research_prompt(product, sigs, ideas, previews):
    body = [f"PRODUCT: {product['label']} ({product['url']})", f"KEEP AS IT IS: {product.get('keep', '')}",
            "FILES YOU MAY CHANGE:", *product["files"],
            "", "FINDINGS (from its own checks today):", *(sigs or ["(none)"]),
            "", "TOP GITHUB PROJECTS FOR IDEAS:", *(ideas or ["(none)"]),
            "", "START OF EACH FILE:"]
    for path, text in previews.items():
        body += [f"--- {path}", text]
    return [{"role": "system", "content": RESEARCH_SYS}, {"role": "user", "content": "\n".join(body)}]


def parse_json(text):
    if not text:
        return None
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    for cand in (t, t[t.find("["): t.rfind("]") + 1] if "[" in t else "", t[t.find("{"): t.rfind("}") + 1] if "{" in t else ""):
        try:
            return json.loads(cand)
        except (ValueError, TypeError):
            continue
    return None


def norm(s):
    return re.sub(r"\s+", " ", str(s or "")).strip().lower()


def proposal_id(product_id, title):
    return "S" + hashlib.sha1(f"{product_id}|{norm(title)}".encode()).hexdigest()[:8]


def validate_proposal(p, product, sigs, ideas, pol, queue, root=ROOT):
    """-> (status, why): ready / needs_sir / drop."""
    if not isinstance(p, dict) or not all(isinstance(p.get(k), str) and p[k].strip() for k in ("title", "why", "evidence", "change")):
        return "drop", "missing fields"
    files = p.get("files")
    if not isinstance(files, list) or not files or not all(isinstance(f, str) for f in files):
        return "drop", "no files"
    ev = norm(p["evidence"])
    pool = [norm(s) for s in sigs] + [norm(i) for i in ideas]
    if len(ev) < 12 or not any(ev in s or (s in ev and len(s) > 20) for s in pool):
        return "drop", "evidence is not one of today's findings"
    pid = proposal_id(product["id"], p["title"])
    if any(it["id"] == pid for it in queue["items"]):
        return "drop", "already proposed"
    if len(files) > pol["limits"]["max_files"]:
        return "needs_sir", "too many files"
    for f in files:
        ok, why = path_ok(f, pol)
        if not ok:
            return "needs_sir", f"{f}: {why}"
        if not os.path.isfile(os.path.join(root, f)):
            return "drop", f"{f} does not exist"
    if line_hits([p["title"], p["change"]], pol):
        return "needs_sir", "touches a protected subject"
    return "ready", "in scope"


def cmd_research(a, env):
    pol, q = load(POLICY), load(QUEUE, {"items": []})
    if control(env).get("paused"):
        print("autoship paused: no research")
        return 0
    runner.load_usage("autoship")
    token = env.get("GITHUB_TOKEN", "")
    added = []
    for product in pol["products"]:
        sigs = signals(product, pol, lh_dir=a.lighthouse_dir)
        ideas = github_ideas(product["github_search"], token, gh_get) if token else []
        previews = {f: open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read()[:1500] for f in product["files"]
                    if os.path.isfile(os.path.join(ROOT, f))}
        print(f"{product['id']}: {len(sigs)} findings, {len(ideas)} GitHub projects")
        if not sigs and not ideas:
            continue
        if a.dry_run and not any(env.get(k) for k in (runner.OR, runner.GQ, runner.GM)):
            continue
        text, model = runner.call(runner.ROUTES["reasoning"], research_prompt(product, sigs, ideas, previews), env, runner.http_post)
        items = parse_json(text) or []
        for p in (items if isinstance(items, list) else [])[: pol["limits"]["proposals_per_product"]]:
            status, why = validate_proposal(p, product, sigs, ideas, pol, q)
            print(f"  {status}: {str(p.get('title', ''))[:80]} ({why})")
            if status == "drop":
                continue
            item = {"id": proposal_id(product["id"], p["title"]), "product": product["id"], "status": status, "why_status": why,
                    "title": p["title"][:160], "why": p["why"][:400], "evidence": p["evidence"][:300], "files": p["files"][:5],
                    "change": p["change"][:1200], "check": str(p.get("check", ""))[:300], "model": model, "created": iso(now()),
                    "tries": 0}
            q["items"].append(item)
            added.append(item)
    ready = [i for i in q["items"] if i["status"] == "ready"]
    for old in ready[: max(0, len(ready) - pol["limits"]["ready_cap"])]:  # keep the queue small: oldest extra ideas expire
        old["status"], old["why_status"] = "expired", "queue full"
    q["items"] = q["items"][-300:]
    if not a.dry_run:
        save(QUEUE, q)
        runner.save_usage("autoship")
    print(f"research: {len(added)} new ({sum(i['status'] == 'ready' for i in added)} ready, "
          f"{sum(i['status'] == 'needs_sir' for i in added)} waiting for Akhil)")
    return 0


# ------------------------------------------------------------------ code
CODE_SYS = """You are a careful web developer. Make the change described, as SMALL exact edits to the files given. Keep the house
style. Never change prices, payment, legal or policy text, secrets, or add scripts from other sites. The site's
Content-Security-Policy is script-src 'self': no inline <script> blocks and no onload=/onclick= attributes (they are blocked
live); put behaviour in the page's own .js file instead. Answer ONLY JSON:
{"edits": [{"file": "path", "search": "exact text copied from the file, unique in it", "replace": "new text"}], "note": "one line"}
"search" must appear exactly once in that file. Use at most 6 edits. If the change is unsafe or unclear, answer {"edits": []}."""


def pick_next(queue, day=None, pol=None):
    """Highest priority first (P0 before P2), then oldest; each kind of work has its own daily merge cap. While a person's
    site deploy is under way (policy site_hold_until, an IST date), anything the site is built from waits."""
    ready = [it for it in queue["items"] if it["status"] == "ready" and not it.get("parked") and not it.get("held") and it.get("tries", 0) < 2 and it.get("quota_day") != iso(now())[:10]
             and not (pol and merges_on(queue, day, it.get("kind")) >= B.profile(pol, it)["limits"]["merges_per_day"])
             and not (pol and str(day) < pol.get("site_hold_until", "") and any(f.startswith(tuple(pol["site_parts"])) for f in it["files"]))]
    return min(ready, key=lambda it: (it.get("priority", "P2"), it.get("created", "")), default=None)


def merges_on(queue, day, kind=None):
    return sum(1 for it in queue["items"] if it["status"] == "merged" and it.get("kind") == kind
               and str(it.get("merged_at", ""))[:10] == day)


def apply_edits(edits, files, root=None):
    """Applies {file, search, replace} edits in memory first; writes only if every edit matches exactly once."""
    root = root or ROOT
    if not isinstance(edits, list) or not edits:
        return False, ["no edits"]
    texts, problems = {}, []
    for e in edits[:6]:
        f = e.get("file") if isinstance(e, dict) else None
        if f not in files:
            problems.append(f"edit to a file outside the proposal: {f}")
            continue
        if f not in texts:
            texts[f] = open(os.path.join(root, f), encoding="utf-8").read()
        s, r = e.get("search"), e.get("replace")
        if not isinstance(s, str) or not isinstance(r, str) or not s:
            problems.append(f"{f}: empty search")
            continue
        n = texts[f].count(s)
        if n != 1:
            problems.append(f"{f}: search text found {n} times")
            continue
        texts[f] = texts[f].replace(s, r, 1)
    if problems:
        return False, problems
    for f, t in texts.items():
        with open(os.path.join(root, f), "w", encoding="utf-8") as fh:
            fh.write(t)
    return True, []


def cmd_code(a, env):
    pol, q = load(POLICY), load(QUEUE, {"items": []})
    if control(env).get("paused"):
        print("autoship paused: no code")
        return 3
    day = now().astimezone(IST).strftime("%Y-%m-%d")
    B.add_specs(q, pol, iso(now()))
    it = pick_next(q, day, pol)
    if not it:
        print("autoship: nothing ready to build (or today's merge caps are reached)")
        save(QUEUE, q)
        return 3
    pol = B.profile(pol, it)
    runner.load_usage("autoship")
    if it.get("kind") == B.KIND:
        got = (False, ["our builder was skipped for this test"], "none") if env.get("KL_SECOND_ONLY") else B.code(it, pol, env, a.dry_run)
        if not got[0] and got[2] and not a.dry_run:  # our builder had its models and still failed: DeepSeek Harness gets one go
            got = second_try.code(it, pol, env, got)
        return finish_code(a, env, q, it, *got)
    files = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in it["files"]}
    if any(len(t) > pol["limits"]["max_file_kb"] * 1024 for t in files.values()):
        it.update(status="needs_sir", why_status="file too big for the free coder")
        save(QUEUE, q)
        return 3
    msg = [{"role": "system", "content": CODE_SYS},
           {"role": "user", "content": "\n".join([f"CHANGE: {it['title']}", f"WHY: {it['why']}", f"WHAT: {it['change']}",
                                                  f"CHECK: {it['check']}", ""] + [f"=== {f}\n{t}" for f, t in files.items()])}]
    it["tries"] = it.get("tries", 0) + 1
    ok, problems, model = False, ["no model answered"], None
    if not (a.dry_run and not any(env.get(k) for k in (runner.OR, runner.GQ, runner.GM))):
        for entry in runner.ROUTES["code"][:3]:  # one model at a time: an empty or unusable answer goes to the next model
            text, m = runner.call([entry], msg, env, runner.http_post)
            if not text:
                continue
            model = m
            ans = parse_json(text) or {}
            ok, problems = apply_edits(ans.get("edits") if isinstance(ans, dict) else None, list(files))
            if ok:
                ns, diff = work_change(list(files))
                problems = check_change(ns, diff, pol)
                if problems:
                    git("checkout", "--", *files.keys())
                    ok = False
            if ok:
                break
            print(f"  {m}: {'; '.join(problems)[:200]}", file=sys.stderr)
    return finish_code(a, env, q, it, ok, problems, model)


def finish_code(a, env, q, it, ok, problems, model):
    it["coder_model"], it["last_try"] = model, iso(now())
    if not ok:
        it["why_status"] = "; ".join(problems)[:600]
        it["tries"] -= model is None or str(model).startswith("local/")  # every free model was busy or used up: not the task's fault
        if str(model).startswith("local/"):  # the small model on the runner could not do it either: next task now, this one after the free calls reset
            it["quota_day"] = it["last_try"][:10]
        if it["tries"] >= 2:
            it["status"] = "failed"
    else:
        it["status"] = "coded"
    runner.save_usage("autoship")
    save(QUEUE, q)
    print(json.dumps({"id": it["id"], "ok": ok, "model": model, "problems": problems, "title": it["title"]}))
    if ok and env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as f:
            f.write(f"id={it['id']}\nmodel={model}\n")
    return 0 if ok else 5 if model is None else 4  # 5 = no model answered (the workflow then starts one on the runner); 4 = the free model's edit was not usable this time (recorded in the queue; not a crash)


def cmd_mark(a, env):
    q = load(QUEUE, {"items": []})
    it = next((i for i in q["items"] if i["id"] == a.id), None)
    if not it:
        return 1
    if it.get("kind") == B.KIND and a.status == "rejected" and it.get("tries", 0) < 2:
        it.update(status="ready", why_status=(str(it.get("why_status") or "") + "; " + a.why)[-300:])  # one more try, told why
    elif it["status"] in ("rejected", "failed", "merged"):
        it["why_status"] = (str(it.get("why_status") or "") + "; " + a.why)[:300]
    else:
        it.update(status=a.status, why_status=a.why[:300])
    save(QUEUE, q)
    print(f"{a.id}: {it['status']} ({it['why_status'][:120]})")
    return 0


def note(a, why, give_back=False, parked=""):
    """What a gate saw, for the next try and the morning report. give_back: not the code's fault. parked: keep the branch (parked.py)."""
    q = load(QUEUE, {"items": []})
    it = next((i for i in q["items"] if i["id"] == getattr(a, "id", None)), None)
    if it and it.get("kind") == B.KIND:
        it.update(why_status=why, parked=parked, tries=max(0, it.get("tries", 0) - bool(give_back)))
        save(QUEUE, q)


def cmd_check_diff(a, env):
    pol = policy_for(a.id)
    ns, diff = git_change(a.base, a.head)
    problems = check_change(ns, diff, pol)
    print("in scope" if not problems else "OUT OF SCOPE:\n  " + "\n  ".join(problems))
    return 0 if not problems else 1


# ------------------------------------------------------------------ independent review
REVIEW_SYS = """You are an independent code reviewer for a small company's live website. Read the proposed change and its diff.
APPROVE only if ALL hold: it does what the proposal says and nothing else; it cannot break the page on a phone; it adds no
price, payment, legal, policy or secret text, no outside script, no tracking; it keeps HTML valid and accessible; text is
plain, honest English (or correct Telugu). Answer ONLY JSON: {"verdict": "APPROVE" or "REJECT", "reasons": ["..."]}."""


def review_verdict(text):
    d = parse_json(text)
    if isinstance(d, dict) and str(d.get("verdict", "")).upper() == "APPROVE":
        return True, d.get("reasons") or []
    return False, (d.get("reasons") if isinstance(d, dict) else None) or ["no clear APPROVE"]


def cmd_review(a, env):
    q = load(QUEUE, {"items": []})
    it = next((i for i in q["items"] if i["id"] == a.id), None)
    if not it:
        print("unknown proposal")
        return 1
    diff = git("diff", f"{a.base}..{a.head}")[:30000]
    judges = runner.judges_for(a.coder_model or "")
    runner.load_usage("autoship")
    msg = [{"role": "system", "content": B.REVIEW_SYS if it.get("kind") == B.KIND else REVIEW_SYS},
           {"role": "user", "content": f"PROPOSAL: {it['title']}\nWHY: {it['why']}\nWHAT: {it['change']}\n\n{ui_rules.text(it)}\n\nDIFF:\n{diff}"}]
    text, model = runner.call(judges, msg, env, runner.http_post)
    runner.save_usage("autoship")
    if not text:  # no reviewer today is not a "no": the task keeps its try
        it.update(status="ready", parked=a.head if it.get("kind") == B.KIND else "", tries=max(0, it.get("tries", 1) - 1), why_status="no free reviewer answered; the next run asks again")
        save(QUEUE, q)
        print("review: no free model answered")
        return 1
    ok, reasons = review_verdict(text)
    print(f"review by {model}: {'APPROVE' if ok else 'REJECT'}: {'; '.join(map(str, reasons))[:400]}")
    if not ok:
        it.update(status="rejected", why_status=f"review {model}: {'; '.join(map(str, reasons))[:250]}")
        save(QUEUE, q)
    elif model == a.coder_model:
        print("reviewer is the coder's own model: not independent")
        return 1
    return 0 if ok else 1


# ------------------------------------------------------------------ GitHub API
def gh_req(method, path, token, body=None):
    req = urllib.request.Request(API + path if path.startswith("/") else path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                          "User-Agent": "kalpa-autoship", "X-GitHub-Api-Version": "2022-11-28"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = r.read()
        return json.loads(raw) if raw else {}


def gh_get(path, token):
    return gh_req("GET", path, token)


def gate_runs(runs, sha, since):
    """Newest run per workflow file for this exact commit, created after `since`."""
    best = {}
    for r in runs:
        if r.get("head_sha") != sha or parse_ts(r["created_at"]) < since:
            continue
        wf = os.path.basename(r.get("path", "").split("@")[0])
        if wf not in best or parse_ts(r["created_at"]) > parse_ts(best[wf]["created_at"]):
            best[wf] = r
    return best


def red_elsewhere(ref, token):
    """{branch: jobs that failed} for the newest failed Kalpa quality run of up to 6 other branches."""
    seen = {}
    for r in gh_get(f"/repos/{REPO}/actions/workflows/quality.yml/runs?status=failure&per_page=30", token).get("workflow_runs", []):
        if r["head_branch"] != ref and r["head_branch"] not in seen and len(seen) < 6:
            jobs = gh_get(f"/repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=100", token).get("jobs", [])
            seen[r["head_branch"]] = {j["name"] for j in jobs if j.get("conclusion") == "failure"}
    return seen


def cmd_wait(a, env, sleep=time.sleep):
    """Dispatch each gate workflow on a ref that points at this exact commit and wait until all have passed on it.
    --reuse: a gate that already passed on this commit (e.g. a push run) is not run again. A moving branch (main: the agents
    push every half hour) gets a short-lived pin branch autoship-check/<sha> so the runs test exactly this commit."""
    pol, token = policy_for(getattr(a, "id", None)), env["GITHUB_TOKEN"]
    gates, ref, pin = ui_rules.gates(pol["gates"]["workflows"], next((i for i in load(QUEUE, {"items": []})["items"] if i["id"] == getattr(a, "id", None)), None)), a.ref, None
    if a.reuse:
        for wf in list(gates):
            runs = gh_get(f"/repos/{REPO}/actions/workflows/{wf}/runs?head_sha={a.sha}&per_page=20", token).get("workflow_runs", [])
            done = sorted((r for r in runs if r.get("status") == "completed"), key=lambda r: r["created_at"])
            if done and done[-1].get("conclusion") == "success":
                print(f"{wf}: already passed on {a.sha[:12]} ({done[-1]['html_url']})")
                gates.remove(wf)
        if not gates:
            return 0
    if ref == "main":
        pin = ref = f"autoship-check/{a.sha[:12]}"
        try:
            gh_req("POST", f"/repos/{REPO}/git/refs", token, {"ref": f"refs/heads/{pin}", "sha": a.sha})
        except urllib.error.HTTPError as e:
            if e.code != 422:  # 422 = the pin already exists (a retry)
                raise
    since = now() - dt.timedelta(minutes=2)
    try:
        for wf in gates:
            gh_req("POST", f"/repos/{REPO}/actions/workflows/{wf}/dispatches", token, {"ref": ref})
            print(f"started {wf} on {ref}")
        deadline = time.time() + 60 * pol["gates"]["wait_minutes"]
        while time.time() < deadline:
            sleep(60)
            runs = gh_get(f"/repos/{REPO}/actions/runs?branch={urllib.parse.quote(ref)}&event=workflow_dispatch&per_page=50",
                          token).get("workflow_runs", [])
            best = gate_runs(runs, a.sha, since)
            done = {wf: r for wf, r in best.items() if r.get("status") == "completed"}
            bad = [f"{wf}={r.get('conclusion')}" for wf, r in done.items() if r.get("conclusion") != "success"]
            if bad:
                print("gates FAILED: " + ", ".join(bad) + " " + " ".join(r["html_url"] for r in done.values()))
                jobs = [j["name"] for r in done.values() if r.get("conclusion") != "success"
                        for j in gh_get(f"/repos/{REPO}/actions/runs/{r['id']}/jobs?per_page=100", token).get("jobs", [])
                        if j.get("conclusion") not in ("success", "skipped")]
                note(a, "these checks failed: " + ", ".join(jobs[:6]), give_back=B.shared_failure(jobs, red_elsewhere(ref, token)))
                return 1
            if all(wf in done for wf in gates):
                print("gates passed: " + ", ".join(f"{wf} {done[wf]['html_url']}" for wf in gates))
                return 0
        print("gates timed out")
        note(a, "its checks were still running; the next run picks it up", give_back=True, parked=a.sha)
        return 1
    finally:
        if pin:
            try:
                gh_req("DELETE", f"/repos/{REPO}/git/refs/heads/{pin}", token)
            except urllib.error.HTTPError:
                pass


# ------------------------------------------------------------------ merge
def cmd_merge(a, env):
    q, token = load(QUEUE, {"items": []}), env["GITHUB_TOKEN"]
    it = next(i for i in q["items"] if i["id"] == a.id)
    if control(env).get("paused"):
        print("autoship paused: not merging")
        return 3
    git("fetch", "-q", "origin", "main")
    base = git("merge-base", "origin/main", a.sha).strip()
    mine = set(git("diff", "--name-only", base, a.sha).split())
    moved = set(git("diff", "--name-only", base, "origin/main").split())
    if mine & moved:
        print(f"main changed the same files since the test ({', '.join(sorted(mine & moved))}): try again next run")
        it.update(status="ready", why_status="main moved under it")
        save(QUEUE, q)
        return 1
    title = f"Autoship: {it['title']}"[:120]
    body = (f"{it['why']}\n\nEvidence: {it['evidence']}\nChange: {it['change']}\n\nGates: {', '.join(policy_for(a.id)['gates']['workflows'])} on "
            f"{a.sha[:12]}; independent free-model review APPROVE; policy check in scope.\n\n{TRAILER} {it['id']}")
    merged = None
    try:  # a pull request keeps the record on GitHub; needs "Allow GitHub Actions to create pull requests"
        pr = gh_req("POST", f"/repos/{REPO}/pulls", token, {"title": title, "head": a.branch, "base": "main", "body": body})
        res = gh_req("PUT", f"/repos/{REPO}/pulls/{pr['number']}/merge", token,
                     {"merge_method": "squash", "sha": a.sha, "commit_title": f"{title} (#{pr['number']})", "commit_message": body})
        merged, it["pr"] = res.get("sha"), pr["number"]
    except urllib.error.HTTPError as e:
        print(f"pull request route not available ({e.code}); squashing with git")
    if not merged:
        for i in range(3):
            git("fetch", "-q", "origin", "main")
            git("checkout", "-q", "-B", "autoship-merge", "origin/main")
            git("merge", "--squash", a.sha)
            git("commit", "-q", "-m", title, "-m", body)
            if git("push", "-q", "origin", "HEAD:main", check=False) is not None and \
                    git("rev-parse", "HEAD").strip() == git("ls-remote", "origin", "refs/heads/main").split()[0]:
                merged = git("rev-parse", "HEAD").strip()
                break
            time.sleep(10 * (i + 1))
    if not merged:
        print("merge failed")
        return 1
    try:
        gh_req("DELETE", f"/repos/{REPO}/git/refs/heads/{urllib.parse.quote(a.branch)}", token)
    except urllib.error.HTTPError:
        pass
    it.update(status="merged", merged_at=now().astimezone(IST).strftime("%Y-%m-%d %H:%M IST"), merged_sha=merged, tested_sha=a.sha)
    save(QUEUE, q)
    print(f"merged {it['id']} as {merged[:12]}")
    return 0


# ------------------------------------------------------------------ deploy plan
def source_commits(last, head, paths):
    """Commits after the live one that change a site source path (tests excluded), oldest first."""
    out = []
    log = git("log", "--reverse", "--format=%H%x1f%cI%x1f%s%x1f%b%x1e", f"{last}..{head}", "--", *paths)
    for rec in log.split("\x1e"):
        if not rec.strip():
            continue
        sha, when, subj, body = (rec.strip("\n").split("\x1f") + ["", "", "", ""])[:4]
        files = [f for f in git("show", "--name-only", "--format=", sha).split() if any(f.startswith(p) for p in paths)]
        files = [f for f in files if not is_test(f)]
        if files:
            out.append({"sha": sha, "at": when, "subject": subj, "body": body, "files": files})
    return out


def classify(commits, pol, ctl):
    """auto = made by autoship inside the rules; held = everything else, unless Akhil's /shipgo came after it."""
    auto, held = [], []
    go = parse_ts(ctl["go_at"]) if ctl.get("go_at") else None
    for c in commits:
        made = TRAILER in c["body"] or TRAILER in c["subject"]
        inside = all(path_ok(f, pol)[0] for f in c["files"])
        if made and inside:
            auto.append(c)
        elif go and parse_ts(c["at"]) <= go:
            auto.append({**c, "by_go": True})
        else:
            held.append(c)
    return auto, held


def budget_ok(pol, rows=None, today=None, release=None):
    import deploy_budget as B
    today = today or now().astimezone(IST).date()
    rows = B.read_rows(DEPLOYS) if rows is None else rows
    r = B.check(rows, pol["deploy"]["site_name"], today, int(os.environ.get("KL_NETLIFY_CYCLE_DAY", "1") or 1), cap=(release or {}).get("cap") or B.CAP, allow_same_day=bool((release or {}).get("allow_same_day")))
    left_after = r["deploys_left"] - 1
    if r["code"] != 0:
        return False, f"Netlify budget says {r['verdict']} ({r['used']}/{r['cap']} credits)", r
    if left_after < pol["deploy"]["reserve_deploys"]:  # Akhil's word (reserve.py) may spend the kept-back one, never past the cap
        if not (release and r["deploys_left"] >= 1):
            return False, f"only {r['deploys_left']} deploys left this month; {pol['deploy']['reserve_deploys']} kept for Akhil", r
    return True, f"{r['deploys_left'] - 1} deploys left after this one" + (f" (kept-back one, on {str(release['by'])[:120]})" if left_after < pol["deploy"]["reserve_deploys"] else ""), r


def plan(pol, ctl, st, head, staged_same, commits, rows=None, today=None):
    if ctl.get("paused"):
        return {"action": "paused", "why": f"paused by {ctl.get('paused_by', 'Akhil')}"}
    if staged_same:
        return {"action": "none", "why": "the live site already has everything on main"}
    auto, held = classify(commits, pol, ctl)
    if held:
        return {"action": "held", "why": f"{len(held)} change(s) not made by autoship wait for Akhil's /shipgo",
                "held": [f"{c['sha'][:7]} {c['subject'][:90]}" for c in held], "auto": [c["subject"][:90] for c in auto]}
    last_auto = st.get("last_auto_deploy_date")
    today = today or now().astimezone(IST).date()
    if last_auto and not any(c.get("by_go") for c in auto) and \
            (today - dt.date.fromisoformat(last_auto)).days < pol["deploy"]["min_days_between"]:
        return {"action": "wait", "why": f"last automatic deploy {last_auto}; at most one every {pol['deploy']['min_days_between']} days"}
    ok, why, _ = budget_ok(pol, rows, today, release=reserve_release(ctl, now()))
    if not ok:
        return {"action": "wait", "why": why}
    return {"action": "go", "why": why, "auto": [c["subject"][:90] for c in auto], "head": head}


def cmd_deploy_plan(a, env):
    pol, ctl, st = load(POLICY), control(env), load(STATE, {}) or {}
    head = git("rev-parse", a.sha).strip()
    last = st.get("last_deployed_commit")
    commits = source_commits(last, head, pol["deploy"]["paths"]) if last else []
    p = plan(pol, ctl, st, head, a.staged_same == "yes", commits)
    p["head"], p["last"] = head, last
    print(json.dumps(p, indent=1))
    if a.out:
        save(a.out, p)
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as f:
            f.write(f"action={p['action']}\n")
    if p["action"] == "held" and not a.dry_run:  # tell Akhil once per new set of waiting changes
        key = hashlib.sha1("|".join(p["held"]).encode()).hexdigest()[:12]
        if st.get("held_note") != key:
            lines = "\n".join("• " + h for h in p["held"][:8]) + (f"\n• …and {len(p['held']) - 8} more" if len(p["held"]) > 8 else "")
            notify(env, f"🚦 Site changes waiting for your go ({len(p['held'])}), not made by autoship:\n{lines}\n\n"
                        f"Send /shipgo to put them live at the next deploy check (20:25 IST), after every check passes. "
                        f"Do nothing and they keep waiting.")
            st["held_note"] = key
            save(STATE, st)
    return 0


def cmd_record(a, env):
    pol, st, ctl = load(POLICY), load(STATE, {}) or {}, load(CONTROL, {}) or {}
    today = now().astimezone(IST).strftime("%Y-%m-%d")
    new = not os.path.exists(DEPLOYS)
    with open(DEPLOYS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date_ist", "site", "deploy_id", "why", "approx_credits"])
        why = f"autoship: main {a.sha[:7]}" + (f"; FAILED smoke, rolled back to {a.rolled_back_to[:8]}" if a.rolled_back_to else "")
        w.writerow([today, pol["deploy"]["site_name"], a.deploy_id, why, 15])
    if not a.rolled_back_to:
        st.update(last_deployed_commit=a.sha, last_deploy_id=a.deploy_id, last_deploy_at=iso(now()), last_auto_deploy_date=today)
    drop = [k for k in ("go_at", "reserve_release") if k in ctl and (k != "go_at" or not a.rolled_back_to)]
    if drop:  # a made deploy (kept or rolled back) uses Akhil's one reserve release; the go only when it stays live
        save(CONTROL, {k: v for k, v in ctl.items() if k not in drop})
    st["history"] = (st.get("history", []) + [{"at": iso(now()), "sha": a.sha, "deploy": a.deploy_id, "rolled_back_to": a.rolled_back_to}])[-50:]
    save(STATE, st)
    return 0


def cmd_remind_token(a, env):
    """The deploy is ready but GitHub has no Netlify key: say so at most every 3 days (the marker is saved in state.json)."""
    st = load(STATE, {}) or {}
    today = now().astimezone(IST).date()
    last = st.get("token_note")
    if last and (today - dt.date.fromisoformat(last)).days < 3:
        print("Netlify key missing; reminder already sent " + last)
        return 0
    notify(env, "🔑 Autoship has site changes that passed every check and are ready to go live, but GitHub has no Netlify key "
                "yet. Laptop job (5 min): Netlify > User settings > Applications > New access token, then GitHub > kalpa-labs > "
                "Settings > Secrets > Actions > New secret NETLIFY_AUTH_TOKEN. After that the 20:25 IST check deploys by itself.")
    st["token_note"] = today.isoformat()
    save(STATE, st)
    return 0


def deploy_note(plan_d, deploy_id, sha, back, smoke, left=None):
    items = (plan_d or {}).get("auto") or []
    lines = "\n".join("• " + i for i in items[:8]) or "• (site changes on main)"
    if back:
        return (f"⚠️ Autoship deployed main {sha[:7]}, but the live check failed, so the last good version ({back[:8]}) is back. "
                f"The live site is as before. The change waits until it is fixed.\n{lines}")
    if smoke != "success":
        return (f"⚠️ Autoship deployed main {sha[:7]} (deploy {deploy_id[:8]}) and the live check failed, and the automatic "
                f"rollback could not run. Please look: Netlify > kalpa-labs > Deploys > publish the previous one.\n{lines}")
    tail = f" Netlify deploys left this month: {left}." if left is not None else ""
    return (f"✅ Live now on kalpalabs.dpdns.org (deploy {deploy_id[:8]}, main {sha[:7]}):\n{lines}\n"
            f"Checked before and after: draft pen test + 390 px taps, live smoke + pen test.{tail} Pause anytime: /shipoff")


def cmd_deploy_note(a, env):
    pol = load(POLICY)
    try:
        _, _, r = budget_ok(pol)
        left = r["deploys_left"]
    except Exception:
        left = None
    notify(env, deploy_note(load(a.plan, {}) if a.plan else {}, a.deploy_id, a.sha, a.rolled_back_to, a.smoke, left))
    return 0


# ------------------------------------------------------------------ Telegram
def notify(env, text, post=None):
    tok, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("CEO_CHAT_ID", "")
    if not tok or not chat or chat.startswith(("-", "@")):  # "-"/"@" = group or channel: notes stay private
        print("telegram not set (or not a private chat); note was:\n" + text)
        return False
    post = post or (lambda url, data: urllib.request.urlopen(urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}), timeout=30).status)
    try:
        post(f"https://api.telegram.org/bot{tok}/sendMessage",
             json.dumps({"chat_id": chat, "text": text[:3900], "disable_web_page_preview": True}).encode())
        return True
    except Exception as e:  # never print the token
        print(f"telegram failed: {type(e).__name__}")
        return False


def main(argv=None, env=None):
    env = dict(os.environ) if env is None else env
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("research"); s.add_argument("--dry-run", action="store_true"); s.add_argument("--lighthouse-dir")
    s = sub.add_parser("code"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("check-diff"); s.add_argument("--base", required=True); s.add_argument("--head", default="HEAD"); s.add_argument("--id")
    s = sub.add_parser("wait"); s.add_argument("--id"); s.add_argument("--ref", required=True); s.add_argument("--sha", required=True)
    s.add_argument("--reuse", action="store_true")
    s = sub.add_parser("review"); s.add_argument("--base", required=True); s.add_argument("--head", default="HEAD")
    s.add_argument("--id", required=True); s.add_argument("--coder-model", default="")
    s = sub.add_parser("merge"); s.add_argument("--branch", required=True); s.add_argument("--id", required=True)
    s.add_argument("--sha", required=True)
    s = sub.add_parser("deploy-plan"); s.add_argument("--sha", default="HEAD"); s.add_argument("--staged-same", default="no")
    s.add_argument("--out"); s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("deploy-note"); s.add_argument("--deploy-id", required=True); s.add_argument("--sha", required=True)
    s.add_argument("--rolled-back-to", default=""); s.add_argument("--smoke", default="success"); s.add_argument("--plan")
    sub.add_parser("remind-token")
    s = sub.add_parser("record"); s.add_argument("--deploy-id", required=True); s.add_argument("--sha", required=True)
    s.add_argument("--rolled-back-to", default="")
    s = sub.add_parser("mark"); s.add_argument("--id", required=True); s.add_argument("--why", required=True)
    s.add_argument("--status", choices=["rejected", "failed", "ready", "needs_sir"], default="rejected")
    s = sub.add_parser("notify"); s.add_argument("text")
    sub.add_parser("status")
    a = p.parse_args(argv)
    if a.cmd == "notify":
        return 0 if notify(env, a.text) else 1
    if a.cmd == "status":
        print(status_text(control(env)))
        return 0
    return {"research": cmd_research, "code": cmd_code, "check-diff": cmd_check_diff, "wait": cmd_wait, "review": cmd_review,
            "merge": cmd_merge, "deploy-plan": cmd_deploy_plan, "record": cmd_record, "mark": cmd_mark,
            "deploy-note": cmd_deploy_note, "remind-token": cmd_remind_token}[a.cmd](a, env)


if __name__ == "__main__":
    sys.exit(main())
