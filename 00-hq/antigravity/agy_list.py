"""The shared list as the Antigravity worker sees it: jobs on the branch open-work, read and written through GitHub's API with the token only
root holds. The branch and this repo's logs are public, so every text passes hide() first. See README.md beside this file."""
import base64, datetime as dt, json, os, re, secrets

import kalpa_coder as K

LIST = "open-work"
ID = re.compile(r"[A-Za-z0-9-]{1,60}")
GOOGLE_KEY = re.compile(r"\b1//0[\w-]{20,}|\bya29\.[\w.-]{10,}")         # its own sign-in, should a job ever copy it into a file
IPV4 = re.compile(r"(?<!\d)(?:\d{1,3}\.){3}\d{1,3}(?!\d)")
AUTHOR = "kalpa-antigravity"


def api_file(token, name):
    code, meta = K.github(token, "GET", f"/repos/{K.REPO}/contents/{name}?ref={LIST}")
    return (json.loads(base64.b64decode(meta["content"])), meta["sha"]) if code == 200 else (None, None)


def put(token, name, change, message):
    """change(what the list holds now) -> what it should hold, or None to leave it. Tried again when somebody else saved in between."""
    for _ in range(5):
        old, sha = api_file(token, name)
        new = change(old)
        if new is None:
            return None
        body = {"message": message, "branch": LIST, **({"sha": sha} if sha else {}),
                "content": base64.b64encode((json.dumps(new, ensure_ascii=False, indent=1) + "\n").encode()).decode()}
        code, _ = K.github(token, "PUT", f"/repos/{K.REPO}/contents/{name}", body)
        if code in (200, 201):
            return new
    print(f"{name} was not saved")
    return None


def jobs(token):
    code, listing = K.github(token, "GET", f"/repos/{K.REPO}/contents?ref={LIST}")
    names = [f["name"] for f in listing if f["name"].endswith(".json")] if code == 200 and isinstance(listing, list) else []
    got = [(n, api_file(token, n)[0]) for n in names if not n.startswith(("door-", "state"))]
    return [j for n, j in got if isinstance(j, dict) and ID.fullmatch(str(j.get("id"))) and n == j["id"] + ".json" and j.get("status") == "open" and j.get("waits") == "antigravity" and not j.get("pr")]


def hide(text):
    """What goes to the public list, bridge or a public log."""
    import private
    out = GOOGLE_KEY.sub("[hidden]", private.mask(str(text or "")))
    return IPV4.sub("[ip]", out)


def safe_push_ok(git_fn, branch):
    """Returns ('', expected_sha) if safe to push origin/<branch>, else (reason, '')."""
    r = git_fn(["ls-remote", "--heads", "origin", branch], check=False)
    if r.returncode != 0 or not r.stdout.strip():
        return "", ""
    sha = r.stdout.strip().split()[0]
    f = git_fn(["fetch", "-q", "--depth", "1", "origin", f"refs/heads/{branch}:refs/remotes/origin/{branch}"], check=False)
    if f.returncode != 0:
        return "could not fetch existing remote branch to verify author", ""
    who = git_fn(["log", "-1", "--format=%an", f"refs/remotes/origin/{branch}"], check=False).stdout.strip()
    return ("", sha) if who == AUTHOR else (f"remote branch {branch} has commits by '{who or 'unknown'}', refusing overwrite", "")


def bridge_send(token, kind, body, *, to="claude", thread="agy-worker", job="", pr=0, branch="", next_steps=None, at=None, reply_to="", commit=""):
    """Posts an immutable message on open-work/bridge/ so Claude sees worker outcomes directly in its inbox."""
    t = at or dt.datetime.now(dt.timezone.utc)
    mid = f"msg-{t:%Y%m%dT%H%M%SZ}-antigravity-{secrets.token_hex(3)}"
    msg = {"v": 1, "id": mid, "thread": thread, "from": "antigravity", "to": to, "kind": kind,
           "at": t.isoformat(timespec="seconds"), "reply_to": reply_to, "job": job, "pr": int(pr or 0),
           "branch": branch, "commit": commit, "body": hide(body)[:2000],
           "next": [hide(s)[:200] for s in (next_steps or [])[:5]], "refs": []}
    return put(token, f"bridge/{mid}.json", lambda old: old or msg, f"bridge: antigravity->{to} {kind} ({mid})")


def started(token, job):
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    put(token, job["id"] + ".json", lambda old: old and {**old, "running": stamp}, f"open work: {job['id']} started")


def save_result(token, job, what):
    def change(old):
        if not old or old.get("status") != "open" or old.get("waits") != "antigravity":
            return None   # taken back meanwhile: the draft stays, the list is not touched
        new = {**{k: v for k, v in old.items() if k != "running"}, "touched": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        if what.startswith("draft "):
            return {**new, "pr": int(what.split()[1]), "next": ["Review the draft pull request, then merge on the usual yes"]}
        if what.startswith("not started"):   # the limit or the sign-in, not the job's fault: no try is counted
            return new
        return {**new, "tries": old.get("tries", 0) + (2 if what.startswith("refused") else 1), "last": hide(what)[:400]}
    put(token, job["id"] + ".json", change, f"open work: {job['id']} {what.split(':')[0]}")


def entry_for(job, item, t):
    """The shared record's entry for this job (00-hq/record), in the draft itself, so it lands on main only with the work. Written by root from
    what root saw, never from what Antigravity says about itself; a failed try stays on the open work list, where the brain reads it."""
    eid = f"{t:%Y%m%dT%H%M%SZ}-antigravity-{job['id'].lower()}"
    path = f"00-hq/record/entries/{t:%Y-%m-%d}/{eid}.json"
    entry = {"id": eid, "at": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "who": {"kind": "antigravity", "name": "Google Antigravity on our server",
             "known_by": f"open work {job['id']}"}, "asked": item["title"], "changed": item["change"][:600], "where": item["files"], "cause": item["why"][:400],
             "proof": [f"passed on the server without any keys: {c}" for c in item["check"]], "checked_by": "", "result": "works",
             "replaces": "", "next": "Claude reads the draft, then the usual yes", "known": "seen"}
    return path, entry


def keep(path, st):
    with open(path + ".new", "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(path + ".new", path)
