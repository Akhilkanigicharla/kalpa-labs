#!/usr/bin/env python3
"""The brain's turn in the Kingdom, every 2 hours, with no Claude (31 Dec 2026). It claims a quest only when the work is really finished:
the page opens the proof itself and refuses anything else.

  python3 00-hq/office/play.py [--dry-run]     Needs OFFICE_BRAIN_KEY (the page's own key) and GITHUB_TOKEN.

Quest jobs live on the open work list as QUEST-<id>. The free teams' result is the task W-QUEST-<id>; the free builder's is a merged pull
request that says "quest <id>". Page quests (an address of ours or the store) are simply looked at each time."""
import json, os, re, sys, tomllib, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "00-hq/office"))
from refresh import finished  # noqa: E402

CFG = tomllib.loads((ROOT / "00-hq/office/wrangler.toml").read_text())
PAGE = f"https://{CFG['name']}.{CFG['vars']['SUBDOMAIN']}.workers.dev"


def ask(url, key, body=None):
    """(status, answer). A refusal is an answer too, so it never stops the run."""
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "kalpa-office"},
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.load(e)
        except ValueError:
            return e.code, {}
    except OSError:
        return 0, {}


def team_tasks(root=ROOT):
    out = {}
    for f in sorted((root / "00-hq/tasks").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        out |= {t["id"]: t for t in (d if isinstance(d, list) else d.get("tasks", [])) if t.get("id")}
    return out


def proof(quest, tasks, merged, root=ROOT):
    """What to show the page for this quest, or None while the work isn't finished."""
    rule, qid = quest.get("proof") or {}, quest["id"]
    if rule.get("kind") == "file":
        t = tasks.get(f"W-QUEST-{qid}") or {}
        path = root / t.get("output", "")
        if not finished(t) or not t["output"].startswith(rule["folder"]) or not path.is_file():
            return None
        return dict(path=t["output"], words=" ".join(path.read_text(encoding="utf-8").split())[:80])
    if rule.get("kind") == "pr":
        n = next((p["number"] for p in merged(qid) if re.search(rf"\bquest {re.escape(qid)}\b", f"{p.get('title')}\n{p.get('body')}", re.I)), None)
        return dict(number=n) if n else None
    if rule.get("kind") == "page":
        return dict(words=rule["words"]) if rule.get("words") else {} if rule.get("users") else None
    return None


def play(quests, tasks, merged, mark, root=ROOT):
    said = []
    for q in quests:
        if q.get("state") == "waits for Akhil's tap":
            continue
        p = proof(q, tasks, merged, root)
        if p is not None:
            status, a = mark(dict(id=q["id"], s="done", note="The work is finished and its proof opens.", proof=p))
            said.append(f"{q['id']}: {a.get('now') if status == 200 else 'not yet, ' + str(a.get('why', status))}")
    return said


def main(argv, env=os.environ):
    key, repo = env.get("OFFICE_BRAIN_KEY", ""), CFG["vars"]["REPO"]
    if not key:
        print("OFFICE_BRAIN_KEY isn't set yet, so the brain can't play. Nothing was changed.")
        return 0
    status, quests = ask(PAGE + "/brain/quests", key)
    if status != 200:
        print(f"::warning::the page answered {status}, so the brain's turn waits for the next run")
        return 0

    def merged(qid):
        q = urllib.parse.quote(f'repo:{repo} is:pr is:merged base:main "quest {qid}"')
        code, a = ask(f"https://api.github.com/search/issues?q={q}&per_page=20", env.get("GITHUB_TOKEN", ""))
        return a.get("items", []) if code == 200 else []
    mark = (lambda b: (0, {"why": "dry run"})) if "--dry-run" in argv else lambda b: ask(PAGE + "/brain/mark", key, b)
    print("\n".join([f"{len(quests)} quests are the brain's to win", *play(quests, team_tasks(), merged, mark)]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
