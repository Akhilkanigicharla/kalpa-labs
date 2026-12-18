#!/usr/bin/env python3
"""Rebuild the coder's memory of delivered tasks from GitHub (18 Dec 2026, free backup for the paused Claude build sprint).

The Oracle coder keeps its state on the server (/var/lib/kalpa-coder/state.json). When the server is down, the GitHub
backup (.github/workflows/coder-backup.yml) runs the same kalpa_coder.py on a free runner and must not redo a task that
already has a pull request. This reads the repo's pull requests (JSON from the GitHub API) and marks every queue task
whose branch name (coder/<date>-<slug of the task>) or text (title or body) matches a coder/* pull request as delivered.

Usage: python3 seed_state.py PRS.json [QUEUE.md]  -> prints the state JSON on stdout. Standard library only.
"""
import json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalpa_coder as K

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def norm(t):
    return " ".join((t or "").lower().replace("`", "").split())


def seed(prs, queue_text):
    coder_prs = [p for p in prs if (p.get("head") or {}).get("ref", "").startswith("coder/")]
    tasks = {}
    for line in queue_text.splitlines():
        m = K.TASK_LINE.match(line)
        if not m:
            continue
        t = m.group(1)
        for p in coder_prs:
            text = norm(p.get("title", "")) + " " + norm(p.get("body", ""))
            ref = p["head"]["ref"]
            if ref.split("-", 1)[-1] == K.slug(t) or norm(t) in text:
                tasks[K.task_id(t)] = {"task": t, "tries": 1, "pr": p.get("html_url", "")}
                break
    return {"tasks": tasks}


if __name__ == "__main__":
    prs = json.load(open(sys.argv[1], encoding="utf-8"))
    queue = open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, K.QUEUE), encoding="utf-8").read()
    print(json.dumps(seed(prs, queue), indent=1))
