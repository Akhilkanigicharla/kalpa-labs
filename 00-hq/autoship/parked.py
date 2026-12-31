#!/usr/bin/env python3
"""Finished work that was still waiting for its checks or its reviewer when a builder run ended is kept, not written again.

25 Dec 2026: a task passed every check 4 minutes after its run had stopped waiting; its branch was already deleted, and the next
run built the same task from nothing. Now such a branch autoship/T-<id> stays. The next run looks at every branch that is left
(one builder run at a time, so a branch that exists at the start is always left-over work):
  checks passed        -> the run goes straight to the rules, the review and the merge
  checks failed        -> the task goes back on the list with the reason (a try is used unless the check is red everywhere)
  checks still running -> the task waits and the run builds another one
  older than a day, never checked, or task gone -> the branch goes and the task is built again

  python3 00-hq/autoship/parked.py resume      exit 0 = a finished task was taken up (its id, model and sha are step outputs), 1 = none
  python3 00-hq/autoship/parked.py kept ID     exit 0 = the gates parked this task, so its branch must stay
"""
from __future__ import annotations

import os, sys, urllib.error, urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402
import build_tasks as B  # noqa: E402

MAX_HOURS = 24
MODEL = "Autoship-Model:"


def look(runs, gates, sha):
    """'passed', 'running', 'none' or the list of failed runs, from every workflow run of this exact commit."""
    best = A.gate_runs(runs, sha, A.parse_ts("2000-01-01T00:00:00Z"))
    if any(wf not in best or best[wf].get("conclusion") == "cancelled" for wf in gates):  # stopped by someone: no answer
        return "none"
    bad = [r for wf, r in best.items() if wf in gates and r["status"] == "completed" and r.get("conclusion") != "success"]
    if bad:
        return bad
    return "passed" if all(best[wf]["status"] == "completed" for wf in gates) else "running"


def resume(env, q, pol, get=A.gh_get, req=A.gh_req):
    """Sort every left-over branch; return (item, sha, model) of the first one whose checks have passed, else None."""
    token, repo, pick = env["GITHUB_TOKEN"], f"/repos/{A.REPO}", None
    day = A.now().astimezone(A.IST).strftime("%Y-%m-%d")
    tasks = {i["id"]: i for i in q["items"] if i.get("kind") == B.KIND}
    for i in tasks.values():
        i.pop("parked", None)

    def drop(branch):
        try:
            req("DELETE", f"{repo}/git/refs/heads/{urllib.parse.quote(branch)}", token)
        except urllib.error.HTTPError:
            pass

    for ref in get(f"{repo}/git/matching-refs/heads/autoship/T-", token):
        branch, sha = ref["ref"][len("refs/heads/"):], ref["object"]["sha"]
        it = tasks.get(branch.split("/", 1)[1])
        if not it or it["status"] != "ready":
            drop(branch)
            continue
        c = get(f"{repo}/git/commits/{sha}", token)
        runs = get(f"{repo}/actions/runs?head_sha={sha}&per_page=50", token).get("workflow_runs", [])
        state = look(runs, pol["gates"]["workflows"], sha)
        old = (A.now() - A.parse_ts(c["committer"]["date"])).total_seconds() > MAX_HOURS * 3600
        model = next((ln.split(":", 1)[1].strip() for ln in c["message"].splitlines() if ln.startswith(MODEL)), it.get("coder_model") or "")
        print(f"{it['id']}: left over at {sha[:12]}, checks {state if isinstance(state, str) else 'failed'}")
        if isinstance(state, list):
            jobs = [j["name"] for r in state for j in get(f"{repo}/actions/runs/{r['id']}/jobs?per_page=100", token).get("jobs", [])
                    if j.get("conclusion") not in ("success", "skipped", None)]
            it["tries"] = it.get("tries", 0) + (not B.shared_failure(jobs, A.red_elsewhere(branch, token)))
            it.update(why_status="these checks failed: " + ", ".join(jobs[:6]), status="failed" if it["tries"] >= 2 else "ready")
            drop(branch)
        elif state == "none" or (old and state == "running"):
            drop(branch)
        elif state == "running" or pick or A.merges_on(q, day, B.KIND) >= pol["limits"]["merges_per_day"]:
            it["parked"] = sha
        else:
            pick = (it, sha, model)
    if pick:  # one more go through the gates, counted like a fresh build
        pick[0].update(status="coded", tries=pick[0].get("tries", 0) + 1, coder_model=pick[2])
    return pick


def main(argv, env):
    q = A.load(A.QUEUE, {"items": []})
    if argv[:1] == ["kept"]:
        return 0 if any(i["id"] == argv[1] and i.get("parked") for i in q["items"]) else 1
    if env.get("GITHUB_EVENT_NAME") == "pull_request" or A.control(env).get("paused"):
        return 1  # a rehearsal never touches the real builder's branches
    got = resume(env, q, B.profile(A.load(A.POLICY), {"kind": B.KIND}))
    A.save(A.QUEUE, q)
    if not got:
        return 1
    print(f"{got[0]['id']}: checks passed after its run had ended; straight to the review")
    if env.get("GITHUB_OUTPUT"):
        with open(env["GITHUB_OUTPUT"], "a") as f:
            f.write(f"id={got[0]['id']}\nmodel={got[2]}\nsha={got[1]}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], dict(os.environ)))
