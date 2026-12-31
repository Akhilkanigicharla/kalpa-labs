#!/usr/bin/env python3
"""The free builder's work list (24 Dec 2026, Akhil: "Remove that dependency, make them build autonomy, company should run
with or without you"). autoship.py used to look only for small fixes on three site pages; overnight on 23-24 Dec it found
nothing it was allowed to do. This adds real company work: build-tasks.json (written by a session, by plan_tasks.py, or by
Akhil) is turned into queue items of kind "task", written by a free model, tested here, then sent through autoship's same
gates: rules, Kalpa quality on the exact commit, a reviewer from another model family, squash merge. No Claude, no tap.

What a task may never touch is in policy.json "build" (payments, prices, legal, secrets, messages to people, trading, the
gates themselves). The code a model writes is run only as the user KL_BUILD_USER, with an empty environment, in a copy
without .git, so it can't read a key. Standard library only.

plan_tasks.py adds tasks when the list runs short. The workflow is .github/workflows/autoship.yml.
"""
import fnmatch, json, os, re, shutil, subprocess, sys, tempfile
import ui_rules, waiting

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPECS = os.path.join(HERE, "build-tasks.json")
KIND = "task"
CHECK_RX = re.compile(r"^(?:python3|node --test|node) ([\w./-]+\.(?:py|mjs|js))$")  # one test file, no shell
ROUNDS = 5          # model answers per try (first draft + repairs with the failing output)
# OpenRouter's free list on 24 Dec 2026 (trial/pick_model.py): GLM 5.3 and Nemotron 3.5 Super answer there, Nemotron 3 Ultra (first in
# the agents' route) answered 404 all day. These go first for building, then Z.ai's own free GLM-4.7-Flash
# (large daily allowance, skipped until ZAI_API_KEY is set), then the rest of the agents' route.
FIRST = ("z-ai/glm-5.3:free", "nvidia/nemotron-3.5-super-vl:free")
ZAI = ("ZAI_API_KEY", "https://api.z.ai/api/paas/v4/chat/completions", "glm-4.7-flash")
THINK_ROOM = "32000"  # a reasoning model spent a whole 8,000-token answer on thinking and never reached the code
LOCAL_CHARS = 18000  # the model on the runner has a 16,384-token window: prompt, last draft and answer must fit

BUILD_SYS = """You are a careful software engineer in the Kalpa Labs repo. Do exactly the TASK, nothing else, in the house style of the
files shown. Small, readable code; standard library only (no new packages); validate input; no network calls in tests.
Never touch prices, payments, legal text, secrets or outside scripts. Every logic change needs a real test in the test file.
A code file stays at or under 300 lines. Write only the files named in the task, no __init__.py. Tests are run from the repo
root as plain scripts (python3 path/to/test_x.py); our folders are not installed packages, so a Python test starts with
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))) (or the folder of the file it tests), imports that file by its
bare name (import presend) and ends with unittest.main(). Answer ONLY with file blocks, no explanation:

=== EDIT path/of/existing/file
<<<<<<< SEARCH
exact lines copied from the file (must appear exactly once)
=======
the new lines
>>>>>>> REPLACE
=== NEW path/of/new/file
the whole content of the new file
=== END"""

REVIEW_SYS = """You are an independent code reviewer for a small software company. Read the task and the diff.
APPROVE only if ALL hold: it does what the task says and nothing else; the test really checks the new behaviour (it would fail
without the change); it breaks nothing that worked; it adds no price, payment, legal or secret text, no network call in a test,
no outside script, no tracking and no invented fact. Answer ONLY JSON: {"verdict": "APPROVE" or "REJECT", "reasons": ["..."]}."""


def profile(pol, item):
    """The rules for this queue item: policy.json as it is for site fixes, its "build" part for tasks."""
    if (item or {}).get("kind") != KIND:
        return pol
    b = pol["build"]
    return {**pol, "allowed": b["allowed"], "forbidden": pol["forbidden"] + b["forbidden"],
            "forbidden_lines": b["forbidden_lines"], "limits": {**pol["limits"], **b["limits"]},
            "gates": {**pol["gates"], **b["gates"]}, "second_try": b.get("second_try", "off")}


def in_scope(path, pol):
    p = path.replace("\\", "/")
    if p.startswith("/") or ".." in p.split("/"):
        return False
    return any(fnmatch.fnmatch(p, a) for a in pol["allowed"]) and not any(fnmatch.fnmatch(p, f) for f in pol["forbidden"])


def spec_problems(spec, pol, root=ROOT):
    """[] when a task is safe and complete enough to hand to a free model."""
    if not isinstance(spec, dict):
        return ["not a task"]
    bad = [f"missing {k}" for k in ("title", "why", "change") if not str(spec.get(k) or "").strip()]
    files, new = spec.get("files") or [], spec.get("new_files") or []
    if not all(isinstance(f, str) for f in files + new) or not files + new:
        return bad + ["no files"]
    p = profile(pol, {"kind": KIND})
    if len(files + new) > p["limits"]["max_files"]:
        bad.append("too many files")
    bad += [f"{f}: out of scope" for f in files + new if not in_scope(f, p)]
    bad += [f"{f} does not exist" for f in files if not os.path.isfile(os.path.join(root, f))]
    bad += [f"{f} already exists" for f in new if os.path.exists(os.path.join(root, f))]
    checks = spec.get("check") or []
    if not checks:
        bad.append("no check")
    for c in checks:
        m = CHECK_RX.match(str(c))
        if not m or ".." in m.group(1).split("/") or not (m.group(1) in new or os.path.isfile(os.path.join(root, m.group(1)))):
            bad.append(f"check not allowed: {c}")
    return bad


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def read(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def add_specs(queue, pol, at, specs=None, root=ROOT):
    """New tasks from build-tasks.json become ready queue items (once each). A bad one is kept with the reason, not built."""
    waiting.come_back(queue["items"])
    known, added = {i["id"] for i in queue["items"]}, 0
    for s in (load(SPECS, {}).get("tasks", []) if specs is None else specs):
        if s.get("id") in known or not s.get("id"):
            continue
        bad = spec_problems(s, pol, root)
        queue["items"].append({
            "id": s["id"], "kind": KIND, "product": s.get("world", ""), "priority": s.get("priority", "P2"),
            "status": "needs_sir" if bad else "ready", "why_status": "; ".join(bad)[:300] or "in scope", "title": s.get("title", "")[:160],
            "why": s.get("why", ""), "evidence": s.get("source", ""), "files": (s.get("files") or []) + (s.get("new_files") or []),
            "new_files": s.get("new_files") or [], "read": s.get("read") or [], "change": s.get("change", ""),
            "check": s.get("check") or [], "created": at, "tries": 0,
            **{k: s[k] for k in ("role", "checker", "ui_rules") if s.get(k)}})
        added += 1
    return added


# ------------------------------------------------------------------ the model's answer -> files
BLOCK_RX = re.compile(r"^=== (EDIT|NEW) (\S+)[ \t]*\n(.*?)(?=^=== (?:EDIT |NEW |END))", re.M | re.S)
PAIR_RX = re.compile(r"^<{5,9} ?SEARCH[ \t]*\n(.*?)^={5,9}[ \t]*\n(.*?)^>{5,9} ?REPLACE", re.M | re.S)


def apply_answer(text, item, root):
    """Writes the blocks into root. All or nothing. -> problems ([] = applied)."""
    text = (text or "") + "\n=== END\n"
    out, bad = {}, []
    blocks = BLOCK_RX.findall(text)
    extra = [path for _, path, _ in blocks if path not in item["files"]]
    if extra and len(extra) == len(blocks):
        return [f"{extra[0]} is not one of this task's files"]
    for kind, path, body in blocks:
        if path in extra:  # never written; the task's own test decides whether the rest stands without it
            print(f"  left out {path}: not one of this task's files", file=sys.stderr)
            continue
        if kind == "NEW":
            if path not in item["new_files"]:
                bad.append(f"{path} exists: use EDIT")
                continue
            body = re.sub(r"\A```\w*\n|\n```[ \t]*\n*\Z", "\n", body).strip("\n") + "\n"
            out[path] = body
            continue
        full = os.path.join(root, path)
        cur = out.get(path) or read(full)
        pairs = PAIR_RX.findall(body)
        if cur is None or not pairs:
            bad.append(f"{path}: no usable SEARCH/REPLACE block")
            continue
        for search, replace in pairs:
            n = cur.count(search) if search.strip() else 0
            if n != 1:
                bad.append(f"{path}: SEARCH text found {n} times, it must appear exactly once: {search.strip()[:80]!r}")
                break
            cur = cur.replace(search, replace, 1)
        out[path] = cur
    if not out and not bad:
        bad = ["no file blocks in the answer"]
    if bad:
        return bad
    for path, body in out.items():
        os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
        with open(os.path.join(root, path), "w", encoding="utf-8") as f:
            f.write(body)
    return []


def reset(item, root):
    """Back to the commit: tracked files restored, new ones removed."""
    for f in item["files"]:
        full = os.path.join(root, f)
        if f in item["new_files"]:
            if os.path.isfile(full):
                os.remove(full)
        else:
            subprocess.run(["git", "checkout", "-q", "HEAD", "--", f], cwd=root, check=True)
    if item["new_files"]:
        subprocess.run(["git", "reset", "-q", "HEAD", "--", *item["new_files"]], cwd=root, capture_output=True)


def already_broken(item, root, env):
    """Old tests of this task that fail before anything is written (a package missing here, say): they can't judge the new code,
    and Kalpa quality runs them with the right setup anyway."""
    old = [c for c in item["check"] if c.split()[-1] not in item["files"]]
    return [c for c in old if run_checks({"files": [], "check": [c]}, root, env)]


def run_checks(item, root, env):
    """The task's own tests, in a copy without .git, as the keyless user. -> '' when green, else the failing output."""
    user, box = env.get("KL_BUILD_USER"), tempfile.mkdtemp(prefix="kl-build-")
    try:
        with subprocess.Popen(["git", "archive", "HEAD"], cwd=root, stdout=subprocess.PIPE) as tar:  # streamed: 200 MB, too much for a 1 GB server
            subprocess.run(["tar", "-x", "-C", box], stdin=tar.stdout, check=True)
        for f in item["files"]:
            if os.path.isfile(os.path.join(root, f)):
                os.makedirs(os.path.dirname(os.path.join(box, f)), exist_ok=True)
                shutil.copyfile(os.path.join(root, f), os.path.join(box, f))
        clean = ["env", "-i", "PATH=" + env.get("PATH", "/usr/bin:/bin"), "HOME=/tmp", "LANG=C.UTF-8", "PYTHONDONTWRITEBYTECODE=1"]
        if user:
            os.chmod(box, 0o755)  # we still have to step into the folder after handing it over
            subprocess.run(["sudo", "chown", "-R", user, box], check=True)
            clean = ["sudo", "-u", user] + clean
        for c in item["check"]:
            try:
                r = subprocess.run(clean + c.split(), cwd=box, capture_output=True, text=True, timeout=300)
            except subprocess.TimeoutExpired:
                return f"$ {c}\ntook longer than 5 minutes"
            if r.returncode:
                return f"$ {c}\nexit {r.returncode}\n{(r.stdout + r.stderr)[-3500:]}"
        return ""
    finally:
        subprocess.run((["sudo"] if user else []) + ["rm", "-rf", box], check=False)


def shared_failure(jobs, others):
    """True when every job that failed here also failed on two or more other branches' newest runs: then the checks themselves are
    red (a scanner, a blocked download), not this task's code. others = {branch: set of failed job names}."""
    return bool(jobs) and all(sum(j in failed for failed in others.values()) >= 2 for j in jobs)


# ------------------------------------------------------------------ write, test, repair
def prompt(item, root, limit):
    parts = [f"TASK: {item['title']}", f"WHY: {item['why']}", f"WHAT: {item['change']}",
             "FILES YOU MAY EDIT: " + (", ".join(f for f in item["files"] if f not in item["new_files"]) or "none"),
             "NEW FILES TO WRITE: " + (", ".join(item["new_files"]) or "none"), "IT MUST PASS: " + " ; ".join(item["check"])]
    parts += [t for t in (ui_rules.role_text(item, root), ui_rules.text(item, root)) if t]
    if item.get("tries") and item.get("why_status"):
        parts.append("THE LAST TRY WAS REFUSED BECAUSE: " + item["why_status"])
    for f in [f for f in item["files"] if f not in item["new_files"]] + item.get("read", []):
        text = read(os.path.join(root, f))
        if text is not None:
            parts.append(f"=== CURRENT {f}\n{text}")
    return [{"role": "system", "content": BUILD_SYS}, {"role": "user", "content": "\n\n".join(parts)[:limit]}]


def code(item, pol, env, dry_run=False, root=ROOT, call=None, route=None):
    """-> (ok, problems, model). On ok the change is in the work tree (new files marked for git diff). model None = the free models
    ran out before the task had its rounds; the last draft waits in a temp file, so the model on the runner repairs it."""
    import autoship as A, runner
    call = call or (lambda entry, msg: runner.call([entry], msg, {"KL_MAX_TOKENS": THINK_ROOM, **env}, runner.http_post))
    route = route or [(runner.OR, runner.OR_URL, m) for m in FIRST] + [ZAI] + runner.ROUTES["code"]
    item["tries"] = item.get("tries", 0) + 1
    problems, model, rounds, quiet = ["no model answered"], None, 0, False
    if dry_run:
        return False, problems, None
    broken = already_broken(item, root, env)
    if broken:
        print(f"  not used as proof, red before any change: {broken}", file=sys.stderr)
        item["check"] = [c for c in item["check"] if c not in broken]
    if not item["check"]:
        return False, ["its only test was already failing before any change"], "none"
    keep = env.get("RUNNER_TEMP") and os.path.join(env["RUNNER_TEMP"], f"kl-draft-{item['id']}.json")
    repair = load(keep, []) if keep else []
    for entry in route:
        local = entry[0] == "KL_LOCAL_URL"
        cut = (lambda r: [{**m, "content": m["content"][:6000]} for m in r]) if local else (lambda r: r)
        msg = prompt(item, root, LOCAL_CHARS if local else 110000) + cut(repair)
        for _ in range(3):  # this model's draft, then up to 2 repairs with its own failing output in front of it
            if rounds >= ROUNDS:
                return False, problems, model
            text, m = call(entry, msg)
            if not text:
                quiet = True
                break
            model, rounds = m, rounds + 1
            problems = apply_answer(text, item, root)
            if not problems:
                have = [f for f in item["new_files"] if os.path.isfile(os.path.join(root, f))]
                if have:
                    subprocess.run(["git", "add", "-N", "--", *have], cwd=root, check=True)
                ns, diff = A.work_change([f for f in item["files"] if f in have or f not in item["new_files"]], cwd=root)
                problems = A.check_change(ns, diff, pol)
            if not problems:
                failing = run_checks(item, root, env)
                if not failing:
                    return True, [], model
                problems = ["tests failed: " + failing]
            print(f"  {m} round {rounds}: {problems[0][:400]}", file=sys.stderr)
            reset(item, root)
            repair = [{"role": "assistant", "content": text[:20000]},
                      {"role": "user", "content": "That did not pass. Fix it and answer again with ALL file blocks, starting "
                       "from the CURRENT files above (your blocks were not saved).\n" + "\n".join(problems)[:4000]}]
            msg = msg[:2] + cut(repair)
            if keep:
                with open(keep, "w", encoding="utf-8") as f:
                    json.dump(repair, f)
    return False, problems, None if quiet and not env.get("KL_LOCAL_URL") else model
