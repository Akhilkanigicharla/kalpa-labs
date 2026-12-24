#!/usr/bin/env python3
"""One job, one builder (A616). Claude, Antigravity and the free builder work on the same repo; this stops two of them
editing the same files. A claim is a tiny commit on the branch claim/<id>. GitHub accepts the first push of that branch and
refuses the second, so two builders can never hold one job. Nothing on main changes. Standard library and git only.

  python3 00-hq/crew/crew.py next                          the next Antigravity job
  python3 00-hq/crew/crew.py claim ID --who antigravity    take it (files come from queue.json, or --files a b)
  python3 00-hq/crew/crew.py check ID                      before every push: right files, hand-over written
  python3 00-hq/crew/crew.py list | busy PATH... | release ID --who NAME
"""
import argparse, datetime, fnmatch, json, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ID_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{1,48}$")
HEADINGS = ("## What changed", "## Checks I ran", "## Not done", "## Time and quota")
HOOK = """#!/bin/sh
# Added by 00-hq/crew/crew.py claim: Antigravity never pushes to main.
while read -r _ _ ref _; do
  [ "$ref" = "refs/heads/main" ] && { echo "Refused: push your agy/ branch, never main." >&2; exit 1; }
done
exit 0
"""


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        return json.load(f)


def git(root, *args, ok=True, **kw):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, **kw)
    if ok and r.returncode:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.strip()[-400:]}")
    return r


def now():
    return datetime.datetime.now(datetime.timezone.utc)


# ------------------------------------------------------------------ rules (shared with crew_gate.py)
def overlap(a, b):
    """True when two paths touch: the same file, or one is a folder that holds the other ('x/', 'x/*' and 'x' all work)."""
    a, b = (re.sub(r"/?\*?$", "", p) for p in (a, b))
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def allowed(path, lane):
    if path.startswith("/") or ".." in path.split("/"):
        return False
    p = path.lower()
    return any(fnmatch.fnmatch(path, g) for g in lane["allowed"]) and not any(fnmatch.fnmatch(p, g.lower()) for g in lane["forbidden"])


def change_problems(task_id, claim, files, lines, lane):
    """Why this change may not go in. files = paths changed, lines = added + deleted, claim = the claim's JSON or None."""
    note = f"00-hq/crew/handover/{task_id}.md"
    if not claim:
        return [f"{task_id} is not claimed: run crew.py claim {task_id} --who antigravity"]
    code = [f for f in files if f != note]
    bad = [f"{f} is outside this job's files" for f in code if not any(overlap(f, c) for c in claim["files"])]
    bad += [f"{f} is not Antigravity's to change" for f in code if not allowed(f, lane)]
    if note not in files:
        bad.append(f"no hand-over: write {note}")
    if len(code) > lane.get("max_files", 999):
        bad.append(f"{len(code)} files changed, the limit is {lane['max_files']}")
    if lines > lane.get("max_lines", 10 ** 9):
        bad.append(f"{lines} lines changed, the limit is {lane['max_lines']}")
    return bad


def note_problems(text):
    """A hand-over needs all four parts, each with something under it."""
    bad = []
    for h in HEADINGS:
        part = re.search(re.escape(h) + r"[ \t]*\n(.*?)(?=\n## |\Z)", text or "", re.S)
        if not part or not part.group(1).strip():
            bad.append(f"hand-over: '{h[3:]}' is missing or empty")
    return bad


# ------------------------------------------------------------------ claims
def claims(root):
    """{id: claim}, live ones only have live=True. sha is needed to replace or release exactly that claim."""
    git(root, "fetch", "-q", "--prune", "--no-tags", "origin", "+refs/heads/claim/*:refs/crew/*")
    out = {}
    for line in git(root, "for-each-ref", "--format=%(objectname) %(refname)", "refs/crew").stdout.split("\n"):
        if not line.strip():
            continue
        sha, ref = line.split()
        try:
            c = json.loads(git(root, "log", "-1", "--format=%B", sha).stdout)
            c["live"] = datetime.datetime.fromisoformat(c["until"]) > now()
            c["files"], c["who"] = [str(f) for f in c["files"]], str(c["who"])
        except (ValueError, KeyError, TypeError):
            c = {"who": "unknown", "files": [], "live": True, "until": "?"}  # unreadable: never overwrite it silently
        out[ref[len("refs/crew/"):]] = {**c, "sha": sha}
    return out


def builder_busy(root):
    """Files the free builder has waiting or in hand (its queue on main), as {path: job id}."""
    r = git(root, "show", "origin/main:00-hq/autoship/queue.json", ok=False)
    try:
        items = json.loads(r.stdout)["items"] if r.returncode == 0 else []
    except (ValueError, KeyError):
        items = []
    return {f: i["id"] for i in items if i.get("status") in ("ready", "coded") for f in i.get("files", [])}


def busy(root, files, mine=None, held=None):
    """Plain sentences for every file somebody else holds right now."""
    held = claims(root) if held is None else held
    out = [f"{f} is held by {c['who']} for {i} until {c['until']}" for i, c in held.items() if i != mine and c["live"]
           for f in files if any(overlap(f, h) for h in c["files"])]
    return out + [f"{f} is in the free builder's queue as {i}" for f in files for h, i in builder_busy(root).items() if overlap(f, h)]


def push_claim(root, task_id, claim, old_sha=""):
    """True when GitHub took it. The lease makes it all or nothing: '' means the branch must not exist yet."""
    tree = git(root, "hash-object", "-w", "-t", "tree", "--stdin", input="").stdout.strip()
    who = {f"GIT_{r}_{k}": v for r in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "kalpa-crew"), ("EMAIL", "kalpa-crew@localhost"))}
    sha = git(root, "commit-tree", tree, "-m", json.dumps(claim), env={**os.environ, **who}).stdout.strip()
    ref = f"refs/heads/claim/{task_id}"
    return git(root, "push", "-q", f"--force-with-lease={ref}:{old_sha}", "origin", f"{sha}:{ref}", ok=False).returncode == 0


def release(root, task_id, sha):
    ref = f"refs/heads/claim/{task_id}"
    return git(root, "push", "-q", f"--force-with-lease={ref}:{sha}", "origin", f":{ref}", ok=False).returncode == 0


def take(root, task_id, who, files, hours):
    """-> problems, [] when the job is yours."""
    lane = load("lanes.json")["builders"].get(who)
    if not ID_RX.match(task_id) or not lane:
        return ["the job id may hold only letters, numbers and hyphens, and --who must be a builder in lanes.json"]
    if not files:
        return ["name the files this job will change (--files), or add the job to queue.json"]
    bad = [f"{f} is not {lane['label']}'s to change" for f in files if not allowed(f, lane)]
    if bad:
        return bad
    held = claims(root)
    old = held.get(task_id)
    if old and old["live"] and old["who"] != who:
        return [f"{task_id} is held by {old['who']} until {old['until']}"]
    if who == "antigravity":
        bad = [f"finish or release {i} first: one job at a time" for i, c in held.items() if c["who"] == who and c["live"] and i != task_id]
    bad += busy(root, files, task_id, held)
    if bad:
        return bad
    claim = {"who": who, "files": files, "at": now().isoformat(timespec="seconds"),
             "until": (now() + datetime.timedelta(hours=hours)).isoformat(timespec="seconds")}
    if not push_claim(root, task_id, claim, old["sha"] if old else ""):
        return [f"somebody else took {task_id} a moment ago"]
    held = claims(root)
    bad = busy(root, files, task_id, held)  # two different jobs, same file, same second: both step back
    if bad and task_id in held:
        release(root, task_id, held[task_id]["sha"])
    return [b + " (claim given back, try again)" for b in bad]


def add_hook(root):
    path = git(root, "rev-parse", "--git-path", "hooks/pre-push").stdout.strip()
    path = os.path.join(root, path)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(HOOK)
        os.chmod(path, 0o755)


def next_task(root, who):
    held = claims(root)
    for t in load("queue.json")["tasks"]:
        done = git(root, "cat-file", "-e", f"origin/main:00-hq/crew/handover/{t['id']}.md", ok=False).returncode == 0
        c = held.get(t["id"])
        if t["who"] == who and not done and not (c and c["live"] and c["who"] != who):
            return t


def check(root, task_id, who):
    """Run before a push: the same rules GitHub applies later."""
    if git(root, "merge-base", "origin/main", "HEAD", ok=False).returncode:  # a shallow clone: get the history once
        git(root, "fetch", "-q", "--unshallow", "origin", ok=False)
    base = git(root, "merge-base", "origin/main", "HEAD").stdout.strip()
    rows = [r.split("\t") for r in git(root, "diff", "--numstat", "--no-renames", base).stdout.splitlines()]
    new = git(root, "ls-files", "--others", "--exclude-standard").stdout.splitlines()
    lines = sum(int(a) + int(d) for a, d, _ in rows if a != "-")
    note = os.path.join(root, "00-hq", "crew", "handover", f"{task_id}.md")
    text = ""
    if os.path.isfile(note):
        with open(note, encoding="utf-8") as f:
            text = f.read()
    c = claims(root).get(task_id)
    c = c if c and c["who"] == who else None
    lane = load("lanes.json")["builders"][who]
    return change_problems(task_id, c, [r[2] for r in rows] + new, lines, lane) + (note_problems(text) if text else [])


def main(argv=None):
    p = argparse.ArgumentParser(description="Claim a job so no two builders edit the same files.")
    p.add_argument("cmd", choices=["next", "claim", "release", "list", "busy", "check"])
    p.add_argument("args", nargs="*")
    p.add_argument("--who", default="antigravity")
    p.add_argument("--files", nargs="+", default=[])
    p.add_argument("--hours", type=float, default=load("lanes.json")["claim_hours"])
    a = p.parse_args(argv)
    root = git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    git(root, "fetch", "-q", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main")
    if a.cmd in ("claim", "release", "check") and len(a.args) != 1:
        p.error(f"{a.cmd} needs one job id")
    bad = []
    if a.cmd == "next":
        t = next_task(root, a.who)
        print(json.dumps(t, indent=1, ensure_ascii=False) if t else "No job is waiting. Stop here and say so.")
    elif a.cmd == "list":
        for i, c in claims(root).items():
            print(f"{i}: {c['who']}, {'until ' + c['until'] if c['live'] else 'ran out'}, {', '.join(c['files'])}")
    elif a.cmd == "busy":
        bad = busy(root, a.args)
    elif a.cmd == "claim":
        t = next((t for t in load("queue.json")["tasks"] if t["id"] == a.args[0]), {})
        bad = take(root, a.args[0], a.who, a.files or t.get("files", []), a.hours)
        if not bad:
            branch = load("lanes.json")["builders"][a.who]["branch"]
            if branch:
                add_hook(root)
            print(f"{a.args[0]} is yours for {a.hours:g} hours." + (f" Work on the branch {branch}{a.args[0]}." if branch else ""))
    elif a.cmd == "release":
        c = claims(root).get(a.args[0])
        if not c:
            print("Nothing to release.")
        elif c["who"] != a.who:
            bad = [f"{a.args[0]} belongs to {c['who']}"]
        elif not release(root, a.args[0], c["sha"]):
            bad = ["GitHub refused the release; run crew.py list and try again"]
    elif a.cmd == "check":
        bad = check(root, a.args[0], a.who)
        print("Ready to push." if not bad else "Fix these before you push:")
    for b in bad:
        print("- " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
