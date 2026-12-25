#!/usr/bin/env python3
"""Turns the jobs in ../n8n-selfhost/workflows and the GitHub secrets into the two files `n8n import:*` reads (A626).
Runs on the GitHub runner: python3 load_jobs.py OUTDIR  -> OUTDIR/workflows.json, credentials.json, ids. The keys go to the
server over SSH into memory only (/run) and are wiped right after the import. Prints names, never a value. Standard library only.
Fixed ids make a second import update the same job instead of adding a copy."""
import glob, hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SELF = os.path.join(HERE, "..", "n8n-selfhost")
sys.path.insert(0, SELF)
import sync  # noqa: E402  the same key list as the Render copy

SKIP = {"Kalpa Keep Awake"}  # only Render falls asleep

# 25 Dec 2026: one of the four addresses behind raw.githubusercontent.com (185.199.109.133) never answers this Oracle server
# (6 of 6 connections hung, the other three took 3 ms), so a job hung whenever it drew that one. api.github.com always answered,
# and gives the same file. Without a key it allows 60 reads an hour; both daily jobs together make about 24 a day.
RAW = "https://raw.githubusercontent.com/Akhilkanigicharla/kalpa-labs/main/"
API = "https://api.github.com/repos/Akhilkanigicharla/kalpa-labs/contents/"


def steady_route(wf):
    if RAW not in json.dumps(wf):
        return wf
    wf = json.loads(json.dumps(wf).replace(RAW, API))
    for n in wf["nodes"]:
        if n["type"] == "n8n-nodes-base.httpRequest" and n["parameters"].get("url") == "={{ $json.url }}":
            n["parameters"].update(sendHeaders=True, headerParameters={"parameters": [{"name": "Accept", "value": "application/vnd.github.raw+json"}]})
    return wf


def fixed_id(name):
    return "k" + hashlib.sha256(name.encode()).hexdigest()[:15]


def build(env):
    creds = [{"id": fixed_id("cred " + n), "name": n, "type": t, "data": make(env[e])} for n, t, make, e in sync.CREDS if env.get(e)]
    have = {c["name"]: c["id"] for c in creds}
    jobs, waiting = [], []
    for path in sorted(glob.glob(os.path.join(SELF, "workflows", "*.json"))):
        wf = steady_route(json.load(open(path, encoding="utf-8")))
        if wf["name"] in SKIP or not wf.get("active", True):
            continue
        refs = [r for n in wf["nodes"] for r in (n.get("credentials") or {}).values()]
        missing = sorted({r["name"] for r in refs} - set(have))
        if missing:
            waiting.append(f"{wf['name']}: no key for {', '.join(missing)}")
            continue
        for r in refs:
            r["id"] = have[r["name"]]
        jobs.append({"id": fixed_id(wf["name"]), "active": False, **{k: wf[k] for k in ("name", "nodes", "connections", "settings")}})
    used = {r["id"] for j in jobs for n in j["nodes"] for r in (n.get("credentials") or {}).values()}
    return jobs, [c for c in creds if c["id"] in used], waiting


def by_hand(job):
    """The same job with a start button in place of its clock, for one real test run. It is never switched on."""
    j = json.loads(json.dumps(job))
    j["name"] = "By hand: " + job["name"]
    j["id"] = fixed_id(j["name"])
    old, j["nodes"][0] = j["nodes"][0]["name"], {"id": "by-hand", "name": "Start by hand", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1,
                                                 "position": j["nodes"][0].get("position", [0, 0]), "parameters": {}}
    j["connections"]["Start by hand"] = j["connections"].pop(old)
    return j


def main(out):
    jobs, creds, waiting = build(os.environ)
    ids, once = "\n".join(j["id"] for j in jobs) + "\n", ""
    want = os.environ.get("RUN_ONCE", "")
    if want:
        test = by_hand(next(j for j in jobs if want.lower() in j["name"].lower()))
        jobs, once = jobs + [test], test["id"]
    os.makedirs(out, mode=0o700, exist_ok=True)
    for name, data in (("workflows.json", json.dumps(jobs)), ("credentials.json", json.dumps(creds)), ("ids", ids), ("run_once", once)):
        fd = os.open(os.path.join(out, name), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(data)
    print("jobs:", ", ".join(j["name"] for j in jobs) or "none")
    print("keys:", ", ".join(c["name"] for c in creds) or "none")
    for w in waiting:
        print("::warning::left out,", w)
    return 0 if jobs else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
