#!/usr/bin/env python3
"""A482: the Kalpa "App Factory" loop in one tool, for every world (idea: Akhil's reel, 11 Dec 2026; map: 00-hq/APP-FACTORY.md).

  1 CONTEXT  work queue      -> status   one board: every world's queue, its lessons, and workflows that are red on main
  2 ACT      harnessed loop  -> recall   lessons to read before building (same memory the free-model agents use, A171)
  3 VERIFY   review gate     -> status   shows what waits for review; nothing here approves or publishes anything
  4 LEARN    company brain   -> learn    one lesson after a finished item; failures (red workflows) come back as work

Usage:
  python3 00-hq/agents/factory.py status [--json] [--offline]
  python3 00-hq/agents/factory.py recall <world> "<what you are about to build>"
  python3 00-hq/agents/factory.py learn  <world> <item id> "<one lesson, plain words>"
  python3 00-hq/agents/factory.py review <world> [n]                 # A483: the n oldest drafts waiting at the review gate (default 5)
  python3 00-hq/agents/factory.py close  <world> <task id> done|rejected "<why, plain words>"   # a rejection is also saved as a lesson
Worlds: b1..b8, hq. Standard library only. Reads public GitHub data; no secrets read or printed. Lessons are scrubbed of
keys, emails and phone numbers by memory.py and are data for the next builder, never instructions.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import memory  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORLDS = ["b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "hq", "legal", "advisory", "marketing"]  # A491
REPO = "Akhilkanigicharla/kalpa-labs"
STATES = ["todo", "doing", "review", "done", "rejected"]


def queues(root=ROOT):
    """{world: {status: count, 'lessons': n}} from 00-hq/tasks/<world>.json and the lesson files. Bad files count as empty."""
    out = {}
    for w in WORLDS:
        row = {s: 0 for s in STATES}
        try:
            for t in json.load(open(os.path.join(root, "00-hq/tasks", w + ".json"), encoding="utf-8")):
                if isinstance(t, dict) and t.get("status") in row:
                    row[t["status"]] += 1
        except (OSError, ValueError):
            pass
        try:
            row["lessons"] = sum(1 for line in open(os.path.join(root, memory.DIR, w + ".jsonl"), encoding="utf-8") if line.strip())
        except OSError:
            row["lessons"] = 0
        out[w] = row
    return out


def fetch_runs(n=100):
    """Latest workflow runs on main from the public GitHub API (gh if present, else plain HTTPS). None = could not reach it."""
    path = f"repos/{REPO}/actions/runs?branch=main&per_page={int(n)}"
    try:
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, timeout=30)
        if r.returncode == 0:
            return json.loads(r.stdout).get("workflow_runs", [])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    try:
        import urllib.request
        req = urllib.request.Request("https://api.github.com/" + path, headers={"User-Agent": "kalpa-factory", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=20) as f:
            return json.loads(f.read(5_000_000)).get("workflow_runs", [])
    except Exception:
        return None


def red(runs):
    """Workflows whose latest finished run on main failed: failures that must come back as work. Runs arrive newest first."""
    seen, out = set(), []
    for r in runs or []:
        name = str(r.get("name") or "")
        if not name or name in seen or r.get("status") != "completed" or r.get("conclusion") in ("cancelled", "skipped", None):
            continue
        seen.add(name)
        if r.get("conclusion") in ("failure", "timed_out", "startup_failure"):
            out.append(dict(workflow=name[:80], sha=str(r.get("head_sha") or "")[:7], at=str(r.get("updated_at") or "")[:16], url=str(r.get("html_url") or "")[:200]))
    return out


def board(q, reds):
    lines = ["world     todo doing review done rejected lessons"]
    for w in WORLDS:
        r = q[w]; lines.append(f"{w:<8} {r['todo']:>5} {r['doing']:>5} {r['review']:>6} {r['done']:>4} {r['rejected']:>8} {r['lessons']:>7}")
    tot = sum(q[w]["review"] for w in WORLDS)
    lines.append(f"waiting at the review gate: {tot}")
    if reds is None:
        lines.append("red workflows: unknown (GitHub not reachable)")
    elif not reds:
        lines.append("red workflows: none")
    else:
        lines.append(f"red workflows ({len(reds)}): fix these before new items")
        lines += [f"  - {x['workflow']} ({x['sha']}, {x['at']})" for x in reds]
    return "\n".join(lines)


def waiting(world, n=5, root=ROOT):
    """The n oldest tasks in `review` for one world (A483)."""
    q = json.load(open(os.path.join(root, "00-hq/tasks", world + ".json"), encoding="utf-8"))
    r = sorted((t for t in q if isinstance(t, dict) and t.get("status") == "review"), key=lambda t: str(t.get("updated") or t.get("created") or ""))
    return r[:max(1, min(int(n), 20))]


def close(world, task_id, verdict, why, root=ROOT):
    """A reviewer's decision on one draft: review -> done or rejected, with the reason. Returns False if the task is not waiting."""
    path = os.path.join(root, "00-hq/tasks", world + ".json"); q = json.load(open(path, encoding="utf-8"))
    hit = [t for t in q if isinstance(t, dict) and t.get("id") == task_id and t.get("status") == "review"]
    if len(hit) != 1:
        return False
    why = memory.scrub(" ".join(why.split()))[:300]
    hit[0].update(status=verdict, reviewed=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), review_note=why)
    with open(path, "w", encoding="utf-8") as fh:                     # same format as runner.py, so diffs stay small
        json.dump(q, fh, ensure_ascii=False, indent=1)
    if verdict == "rejected":
        memory.store(world, task_id, "Reviewer rejected '" + str(hit[0].get("title", ""))[:120] + "': " + why, root)
    return True


def main(argv):
    if len(argv) >= 2 and argv[1] == "status":
        q = queues(); reds = None if "--offline" in argv else (lambda r: None if r is None else red(r))(fetch_runs())
        print(json.dumps(dict(queues=q, red=reds)) if "--json" in argv else board(q, reds)); return 0
    if len(argv) >= 4 and argv[2] in WORLDS and argv[1] == "recall":
        got = memory.recall(argv[2], " ".join(argv[3:])[:2000], k=5, root=ROOT)
        print("\n".join("- " + g for g in got) if got else "(no matching lesson yet)"); return 0
    if len(argv) == 5 and argv[2] in WORLDS and argv[1] == "learn" and re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", argv[3]) and len(argv[4].strip()) >= 20:
        memory.store(argv[2], argv[3], argv[4], ROOT); print("saved 1 lesson for", argv[2]); return 0
    if len(argv) in (3, 4) and argv[1] == "review" and argv[2] in WORLDS and (len(argv) == 3 or argv[3].isdigit()):
        for t in waiting(argv[2], argv[3] if len(argv) == 4 else 5):
            print(f"{t.get('id')} | {str(t.get('updated', ''))[:10]} | {t.get('owner')} | {str(t.get('title', ''))[:90]} | {t.get('output')}")
        return 0
    if len(argv) == 6 and argv[1] == "close" and argv[2] in WORLDS and re.fullmatch(r"[A-Za-z0-9_.-]{1,60}", argv[3]) and argv[4] in ("done", "rejected") and len(argv[5].strip()) >= 15:
        ok = close(argv[2], argv[3], argv[4], argv[5]); print("closed" if ok else "not waiting for review:", argv[3], argv[4] if ok else ""); return 0 if ok else 1
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
