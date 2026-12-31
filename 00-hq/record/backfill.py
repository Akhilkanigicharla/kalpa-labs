#!/usr/bin/env python3
"""One-time back-fill of the work record for 25-31 Dec 2026 from merged pull requests and hand-made commits on main.
Every entry it writes is marked inferred: nobody checked it, the writer is read from the PR's own text, and the cause
is left empty (a "why" about it answers "no root cause recorded"). Usage: backfill.py SINCE UNTIL"""
import json
import re
import subprocess
import sys

import work as W

REPO = "Akhilkanigicharla/kalpa-labs"
AUTO = re.compile(r"^(agents\(|money scout|marketing autopilot|smoke: |ceo-autopilot|autoship: queue|brain: hand|b\d: |deals|paper|"
                  r"Merge (pull request|branch)|.*\[skip ci\])", re.I)


def gh(*args):
    return json.loads(subprocess.run(["gh", "api", *args], capture_output=True, text=True, check=True).stdout)


def writer(title, body, login):
    if title.lower().startswith("autoship"):
        return "agent", "free builder"
    if re.search(r"claude\.com/claude-code|claude\.ai/code|Generated (with|by) \[Claude Code\]", body or ""):
        return "claude", "a Claude session"
    if re.search(r"antigravity", (title or "") + (body or ""), re.I):
        return "antigravity", "Antigravity (named in the PR)"
    return "unknown", login or "unknown"


def prs(since, until):
    out, page = [], 1
    while True:
        r = gh("-X", "GET", "search/issues", "-f", f"q=repo:{REPO} is:pr is:merged merged:{since}..{until}", "-f", "per_page=100", "-f", f"page={page}")
        out += r["items"]
        if len(out) >= r["total_count"] or not r["items"]:
            return out
        page += 1


def main(since, until):
    n = 0
    for it in prs(since, until):
        p = gh(f"repos/{REPO}/pulls/{it['number']}")
        kind, name = writer(p["title"], p.get("body"), p["user"]["login"])
        e = {"at": p["merged_at"].replace(".000", ""), "who": {"kind": kind, "name": name, "known_by": "inferred"},
             "asked": "not recorded (back-filled from the pull request)", "changed": f"PR {p['number']}: {p['title']}"[:240],
             "where": [f"PR {p['number']}"], "proof": [f"merge commit {(p.get('merge_commit_sha') or '')[:9]}"],
             "result": "unknown", "known": "inferred", "next": None}
        e["id"] = W.new_id(W.datetime.strptime(e["at"], "%Y-%m-%dT%H:%M:%SZ"), e["who"]) + f"-pr{p['number']}"
        try:
            W.add(e)
            n += 1
        except ValueError as x:
            print(f"PR {p['number']}: {x}")
    log = subprocess.run(["git", "log", "origin/main", f"--since={since}T00:00Z", f"--until={until}T23:59Z", "--first-parent",
                          "--no-merges", "--format=%H%x09%aI%x09%an%x09%s"], capture_output=True, text=True).stdout
    for line in log.splitlines():
        sha, at, author, subj = line.split("\t", 3)
        if AUTO.search(subj) or re.search(r"\(#\d+\)$", subj) or author.startswith(("kalpa-", "github-actions")):
            continue
        when = W.datetime.fromisoformat(at).astimezone(W.timezone.utc)
        e = {"at": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "who": {"kind": "unknown", "name": f"commit author {author}", "known_by": "inferred"},
             "asked": "not recorded (back-filled from a commit made straight to main)", "changed": subj[:240],
             "where": [f"commit {sha[:9]}"], "proof": [f"commit {sha[:9]}"], "result": "unknown", "known": "inferred"}
        e["id"] = W.new_id(when, e["who"]) + f"-{sha[:7]}"
        try:
            W.add(e)
            n += 1
        except ValueError as x:
            print(f"{sha[:9]}: {x}")
    print(f"back-filled {n} entries")


if __name__ == "__main__":
    main(*sys.argv[1:3])
