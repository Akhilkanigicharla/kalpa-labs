#!/usr/bin/env python3
"""The brain's hands for the shared open-work list (24 Dec 2026, Akhil: "I want company brain to run take tasks and check
marketing team and do all the make all the jobs"). The brain itself never writes files (brain.py Policy), so it starts
brain-task.yml, which runs this on a GitHub runner with the workflow's own token.

  add  akhil-MMDD-HHMMSS --waits builder|team|akhil|claude [--world b1..b8|hq|marketing]   a job on the open-work list
  team ID     copies an open-work job into its team's queue (00-hq/tasks/<world>.json) as task OW-ID, status todo
  done ID --proof TEXT   marks the job done on the open-work list, with the proof (a merged PR, a file)

Same list and format as 00-hq/crew/open_work.py (branch open-work, one JSON file per job). The repo is public, so text with
a key, an e-mail address or a phone number is refused. Standard library only."""
import argparse, base64, json, os, re, sys, time, urllib.error, urllib.request
from datetime import datetime, timezone

import private

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "agents"))
import grounding  # noqa: E402  every handed job names its files (31 Dec 2026)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

REPO = os.environ.get("GITHUB_REPOSITORY", "Akhilkanigicharla/kalpa-labs")
API = "https://api.github.com/repos/" + REPO
BRANCH = "open-work"
ID_RX = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{1,60}$")
WORLDS = {"b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "hq", "marketing", "legal", "advisory"}
BAD = re.compile(r"(?i)(gh[pousr]_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{30,}|xox[bap]-[A-Za-z0-9-]{10,}"
                 r"|\b(api[_ -]?key|password|secret|token)\b\s*[:=]\s*\S{6,}"
                 r"|[\w.+-]+@[\w-]+\.[\w.-]+"
                 r"|\+\d[\d ()-]{8,}\d|(?<!\d)(?:91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d))")


def problems(item):
    bad = []
    if not ID_RX.match(item.get("id", "")):
        bad.append("the id may hold only letters, numbers and hyphens")
    if not str(item.get("title", "")).strip() or not [s for s in item.get("next", []) if str(s).strip()]:
        bad.append("say what the job is and what is left")
    text = json.dumps(item, ensure_ascii=False)
    if BAD.search(text) or private.found(text):
        kinds = private.found(text) or ["a key, an e-mail address or a phone number"]
        bad.append(f"{', '.join(kinds)} is in the text, and this repo is public: keep it on the brain's server only")
    if item.get("waits") == "team" and item.get("world") not in WORLDS:
        bad.append("a team job needs its team (b1 to b8, hq, marketing, legal or advisory)")
    return bad


def call(method, path, body=None, token=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None, method=method,
                                 headers={"Authorization": f"Bearer {token or os.environ['GH_TOKEN']}",
                                          "Accept": "application/vnd.github+json", "User-Agent": "kalpa-brain-intake"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, {}


def read(path, ref):
    """(parsed JSON or None, sha or None)."""
    st, meta = call("GET", f"/contents/{path}?ref={ref}")
    if st != 200:
        return None, None
    return json.loads(base64.b64decode(meta["content"]).decode("utf-8")), meta["sha"]


def change(path, ref, fn, message):
    """fn(old JSON or None) -> new JSON. Tried again when somebody else saved in between (HTTP 409/422)."""
    for wait in (0, 1, 2, 4, 8):
        time.sleep(wait)
        old, sha = read(path, ref)
        new = fn(old)
        body = {"message": message, "branch": ref, "content": base64.b64encode(
            (json.dumps(new, ensure_ascii=False, indent=1) + "\n").encode()).decode(),
            "committer": {"name": "kalpa-brain", "email": "kalpa-brain@localhost"}, **({"sha": sha} if sha else {})}
        st, _ = call("PUT", f"/contents/{path}", body)
        if st in (200, 201):
            return new
        if st not in (409, 422):
            raise SystemExit(f"GitHub refused the save (HTTP {st})")
    raise SystemExit("GitHub did not take the save after 5 tries")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


FIXED_ID = re.compile(r"^akhil-\d{4}-\d{6}$")


def add(a):
    """Only fields our code writes: Akhil's own words never reach this public run (kept on the brain's server)."""
    if not FIXED_ID.match(a.id):
        raise SystemExit("not saved: a job from the brain has an id like akhil-1225-184500")
    item = {"id": a.id, "title": f"Job from Akhil ({a.id}); his words stay on the brain's server",
            "next": ["Read the words on the brain's server (/task list there), then do it"], "waits": a.waits, "status": "open", "touched": now(),
            "from": "Akhil on Telegram, through the brain", **({"world": a.world} if a.world else {})}
    bad = problems(item)
    if bad:
        raise SystemExit("not saved: " + "; ".join(bad))
    return change(f"{a.id}.json", BRANCH, lambda old: {**item, "at": (old or {}).get("at") or item["touched"]}, f"open work: {a.id}")


def team(a):
    job, _ = read(f"{a.id}.json", BRANCH)
    if not job or job.get("status") != "open" or job.get("waits") != "team" or problems(job):
        raise SystemExit(f"{a.id} is not an open team job on the list")
    tid = "OW-" + a.id

    new = {"id": tid, "world": job["world"], "priority": "P1", "owner": job.get("owner") or "Kalpa", "title": job["title"],
           "details": "From the open-work list (the brain handed it out). Steps: " + "; ".join(job["next"])
           + (f". Proof: {job['proof']}" if job.get("proof") else ""), "status": "todo", "created": now(),
           **{k: job[k] for k in ("role", "checker", "proof", "read") if job.get(k)}}
    if not grounding.ground(new, ROOT):  # 31 Dec: never handed out without files; it stays on the list with the reason
        raise SystemExit(f"held: {a.id}: {new['held_reason']}")

    def put(tasks):
        tasks = tasks or []
        if any(t.get("id") == tid and t.get("status") in ("todo", "review", "done") for t in tasks):
            return tasks  # already there: nothing to add
        old = [t for t in tasks if t.get("id") == tid]  # a rejected try is replaced, and its judges' reason goes with it
        if old and old[-1].get("vigil_notes"):
            new["vigil_notes"] = "The last try was rejected. " + str(old[-1]["vigil_notes"])[:1200]
        return [t for t in tasks if t.get("id") != tid] + [new]
    change(f"00-hq/tasks/{job['world']}.json", "main", put, f"brain: hand {a.id} to team {job['world']}")
    return job


TEAM_ASK = re.compile(r"^team-update-([a-z]+)-\d{4}$")


def ask(a):
    """The brain's team check (team_check.py): a quiet department writes its update from named files. Fixed words only."""
    m = TEAM_ASK.match(a.id)
    roles = json.load(open(os.path.join(ROOT, "00-hq/agents/org/roles.json"), encoding="utf-8"))["roles"]
    dept = [r for r in roles if m and r["dept"] == m.group(1)]
    if not dept:
        raise SystemExit("not saved: an update ask has an id like team-update-eng-0101, for one of the 13 departments")
    maker = next(r for r in dept if not r.get("gate")) if any(not r.get("gate") for r in dept) else dept[0]
    gate = next((r["id"] for r in dept if r.get("gate")), maker["id"])
    new = {"id": "TU-" + a.id, "world": "hq", "priority": "P1", "owner": maker["id"], "role": maker["id"], "checker": gate,
           "title": f"Team update ({m.group(1)}): what changed since your last job, what is blocked, what is next",
           "details": "The brain's daily team check found no job from this department in two days. Steps: read your role "
                      "cards and last jobs in the files; list each job since your last update with its result and proof; "
                      "name what blocks you and who can unblock it; name your next job. Facts from the files only.",
           "status": "todo", "created": now(), "read": ["00-hq/status/company-map.json", "00-hq/agents/org/roles.json"]}
    if not grounding.ground(new, ROOT):
        raise SystemExit(f"held: {a.id}: {new['held_reason']}")
    change("00-hq/tasks/hq.json", "main", lambda t: t if any(x.get("id") == new["id"] for x in (t or [])) else (t or []) + [new],
           f"brain: team update ask {a.id}")
    return new


def done(a):
    if not a.proof or BAD.search(a.proof):
        raise SystemExit("done needs proof (a merged PR or a file), with no key, e-mail or phone in it")

    def mark(old):
        if not old:
            raise SystemExit(f"{a.id} is not on the list")
        return {**old, "status": "done", "proof": a.proof, "touched": now()}
    return change(f"{a.id}.json", BRANCH, mark, f"open work: {a.id} done ({a.proof[:60]})")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["add", "team", "done", "ask"])
    p.add_argument("id")
    p.add_argument("--waits", choices=["builder", "team", "akhil", "claude"], default="team")
    p.add_argument("--world", default="")
    p.add_argument("--proof", default="")
    a = p.parse_args(argv)
    out = {"add": add, "team": team, "done": done, "ask": ask}[a.cmd](a)
    print(f"{a.cmd} {a.id}: ok ({(out or {}).get('status', '')})")


if __name__ == "__main__":
    sys.exit(main())
