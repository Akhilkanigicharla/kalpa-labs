"""A397: merge one world's agent results onto the newest main when `git pull --rebase` conflicts.

Used by the agents workflow "Save results" step after `git rebase --abort`:
    python3 00-hq/agents/save_merge.py
It reads the files our last commit changed (ours = HEAD, theirs = origin/main, base = HEAD~1, the main
our run started from), resets to origin/main, writes a per-file merge and stages it. Queue rows merge by
id (the further status wins: a row Claude marked done is never reopened, a row Claude queued meanwhile is
kept); a row our run left as it was in base takes main's copy (so Claude can reopen it), and a row deleted
on main stays deleted; usage takes the max calls per model for the same day; lesson memory is a line
union that skips lines main pruned; a knowledge file that already exists upstream is kept as it is. Anything that will not parse keeps the upstream copy, so a save never breaks main.
"""
import json
import os
import subprocess
import sys

RANK = {"todo": 0, "review": 1, "rejected": 1, "replaced": 2, "done": 2}


def _rows(text):
    rows = json.loads(text)
    if not isinstance(rows, list) or not all(isinstance(r, dict) and "id" in r for r in rows):
        raise ValueError("queue is not a list of rows with ids")
    return rows


def _key(row):
    return (RANK.get(row.get("status"), 0), str(row.get("updated", "")))


def merge_queue(ours, theirs, base=None):
    if theirs is None:
        return ours
    mine = {r["id"]: r for r in _rows(ours)}
    old = {r["id"]: r for r in _rows(base)} if base is not None else {}
    out = []
    for row in _rows(theirs):
        other = mine.pop(row["id"], None)
        untouched = other is not None and old.get(row["id"]) == other  # our run did not change it: main's copy wins
        out.append(other if other is not None and not untouched and _key(other) > _key(row) else row)
    out.extend(r for i, r in mine.items() if i not in old)  # rows new to our run; rows deleted on main stay deleted
    return json.dumps(out, ensure_ascii=False, indent=1)


def merge_usage(ours, theirs):
    if theirs is None:
        return ours
    a, b = json.loads(ours), json.loads(theirs)
    if a.get("date") != b.get("date"):
        return ours if str(a.get("date")) > str(b.get("date")) else theirs
    calls = dict(b.get("calls", {}))
    for k, v in a.get("calls", {}).items():
        calls[k] = max(v, calls.get(k, 0))
    spent = list(b.get("spent", [])) + [s for s in a.get("spent", []) if s not in b.get("spent", [])]
    shut = {k: v for d in (b, a) if isinstance(d.get("spent_models"), dict) for k, v in d["spent_models"].items()}
    tok = {k: max(a.get("tokens", {}).get(k, [0]), b.get("tokens", {}).get(k, [0])) for k in {*a.get("tokens", {}), *b.get("tokens", {})}}
    return json.dumps({**b, "calls": calls, "spent": spent, "tokens": tok, "spent_models": shut}, indent=1, sort_keys=True)


def merge_lines(ours, theirs, base=None):
    if theirs is None:
        return ours
    have = theirs.splitlines()
    old = set(base.splitlines()) if base is not None else set()
    extra = [ln for ln in ours.splitlines() if ln and ln not in have and ln not in old]  # lines main pruned stay pruned
    return "\n".join(have + extra) + "\n"


def merge_file(path, ours, theirs, base=None):
    try:
        if path.startswith("00-hq/tasks/") and path.endswith(".json"):
            return merge_queue(ours, theirs, base)
        if path.startswith("00-hq/agents/usage/"):
            return merge_usage(ours, theirs)
        if path.endswith(".jsonl"):
            return merge_lines(ours, theirs, base)
    except (ValueError, TypeError, AttributeError):
        return theirs if theirs is not None else ours
    return theirs if theirs is not None else ours  # knowledge/*.md: the copy already on main stays


def _git(*args, check=True):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check).stdout


def _show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def main():
    _git("fetch", "-q", "origin", "main")
    paths = [p for p in _git("diff", "--name-only", "HEAD~1", "HEAD").splitlines() if p]
    merged = {p: merge_file(p, _show("HEAD", p), _show("origin/main", p), _show("HEAD~1", p))
              for p in paths if _show("HEAD", p) is not None}
    _git("reset", "-q", "--hard", "origin/main")
    for p, text in merged.items():
        os.makedirs(os.path.dirname(p) or ".", exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(text)
        _git("add", p)
    print(f"save_merge: {len(merged)} file(s) merged onto origin/main")


if __name__ == "__main__":
    sys.exit(main())
