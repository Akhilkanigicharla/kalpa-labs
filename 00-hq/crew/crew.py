#!/usr/bin/env python3
"""One job, one builder (A620). Several Claude sessions and the free builder work on the same repo; this stops two of them
editing the same files. A claim is a tiny commit on the branch claim/<id>. GitHub accepts the first push of that branch and
refuses the second, so two builders can never hold one job. Nothing on main changes. Standard library and git only.

  python3 00-hq/crew/crew.py claim ID --files a b     take it before you edit (folders work: 03-kits/engine/)
  python3 00-hq/crew/crew.py list | busy PATH... | release ID     (--who claude is the default; the other one is free-builder)
"""
import argparse, datetime, json, os, re, subprocess, sys

ID_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{1,48}$")
BUILDERS, HOURS = ("claude", "antigravity", "free-builder"), 24


def git(root, *args, ok=True, **kw):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, **kw)
    if ok and r.returncode:
        raise SystemExit(f"git {args[0]} failed: {r.stderr.strip()[-400:]}")
    return r


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def overlap(a, b):
    """True when two paths touch: the same file, or one is a folder that holds the other ('x/', 'x/*' and 'x' all work)."""
    a, b = (re.sub(r"/?\*?$", "", p) for p in (a, b))
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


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


def release(root, task_id, claim):
    """Ends the claim now. It is overwritten, not deleted: cloud sessions may push a branch but not delete one."""
    ended = {"who": claim["who"], "files": claim["files"], "until": now().isoformat(timespec="seconds")}
    return push_claim(root, task_id, ended, claim["sha"])


def take(root, task_id, who, files, hours):
    """-> problems, [] when the job is yours."""
    if not ID_RX.match(task_id):
        return ["the job id may hold only letters, numbers and hyphens"]
    if not files or any(f.startswith("/") or ".." in f.split("/") for f in files):
        return ["name the files this job will change (--files), as paths inside the repo"]
    held = claims(root)
    old = held.get(task_id)
    if old and old["live"] and old["who"] != who:
        return [f"{task_id} is held by {old['who']} until {old['until']}"]
    bad = busy(root, files, task_id, held)
    if bad:
        return bad
    claim = {"who": who, "files": files, "at": now().isoformat(timespec="seconds"),
             "until": (now() + datetime.timedelta(hours=hours)).isoformat(timespec="seconds")}
    if not push_claim(root, task_id, claim, old["sha"] if old else ""):
        return [f"somebody else took {task_id} a moment ago"]
    held = claims(root)
    bad = busy(root, files, task_id, held)  # two different jobs, same file, same second: both step back
    if bad and task_id in held:
        release(root, task_id, held[task_id])
    return [b + " (claim given back, try again)" for b in bad]


def main(argv=None):
    p = argparse.ArgumentParser(description="Claim a job so no two builders edit the same files.")
    p.add_argument("cmd", choices=["claim", "release", "list", "busy"])
    p.add_argument("args", nargs="*")
    p.add_argument("--who", default="claude", choices=BUILDERS)
    p.add_argument("--files", nargs="+", default=[])
    p.add_argument("--hours", type=float, default=HOURS)
    a = p.parse_args(argv)
    root = git(os.getcwd(), "rev-parse", "--show-toplevel").stdout.strip()
    git(root, "fetch", "-q", "--no-tags", "origin", "+refs/heads/main:refs/remotes/origin/main")
    if a.cmd in ("claim", "release") and len(a.args) != 1:
        p.error(f"{a.cmd} needs one job id")
    bad = []
    if a.cmd == "list":
        for i, c in claims(root).items():
            if c["live"]:
                print(f"{i}: {c['who']}, until {c['until']}, {', '.join(c['files'])}")
    elif a.cmd == "busy":
        bad = busy(root, a.args)
    elif a.cmd == "claim":
        bad = take(root, a.args[0], a.who, a.files, a.hours)
        if not bad:
            print(f"{a.args[0]} is yours for {a.hours:g} hours.")
    elif a.cmd == "release":
        c = claims(root).get(a.args[0])
        if not c:
            print("Nothing to release.")
        elif c["who"] != a.who:
            bad = [f"{a.args[0]} belongs to {c['who']}"]
        elif not release(root, a.args[0], c):
            bad = ["GitHub refused the release; run crew.py list and try again"]
    for b in bad:
        print("- " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
