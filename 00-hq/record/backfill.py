#!/usr/bin/env python3
"""One-time back-fill of the work record for 25-31 Dec 2026 from merged pull requests and hand-made commits on main.
Every entry it writes is marked inferred: nobody checked it and the writer is read from the PR's own text. A PR's
"Before:" paragraph is kept as its purpose (what the change was for), never as the cause of a problem. A commit made
straight to main by the owner's GitHub name while Claude was at its weekly limit (25 Dec 10 PM to 31 Dec 2:30 PM IST)
is marked "likely Antigravity", not proven: those commits carry one GitHub name. Usage: backfill.py SINCE UNTIL"""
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
        before = re.search(r"Before:\s*(.+?)(?:\n\s*\n|After:)", p.get("body") or "", re.S)
        if before:
            e["purpose"] = "From the PR's own text (before the change): " + " ".join(before.group(1).split())[:300]
        e["id"] = W.new_id(W.datetime.strptime(e["at"], "%Y-%m-%dT%H:%M:%SZ"), e["who"]) + f"-pr{p['number']}"
        try:
            W.add(e, past=True)
            n += 1
        except ValueError as x:
            print(f"PR {p['number']}: {x}")
    log = subprocess.run(["git", "log", "origin/main", f"--since={since}T00:00Z", f"--until={until}T23:59:59Z", "--first-parent",
                          "--no-merges", "--format=%H%x09%aI%x09%an%x09%s"], capture_output=True, text=True).stdout
    for line in log.splitlines():
        sha, at, author, subj = line.split("\t", 3)
        if AUTO.search(subj) or re.search(r"\(#\d+\)$", subj) or author.startswith(("kalpa-", "github-actions")):
            continue
        when = W.datetime.fromisoformat(at).astimezone(W.timezone.utc)
        limit = W.datetime(2026, 12, 25, 16, 30, tzinfo=W.timezone.utc) <= when <= W.datetime(2026, 12, 31, 9, 0, tzinfo=W.timezone.utc)
        name = "likely Antigravity: made straight to main while Claude was at its weekly limit (25 Dec 10 PM to 31 Dec 2:30 PM IST)" if limit and author.lower().startswith("akhil") else f"commit author {author}"
        e = {"at": when.strftime("%Y-%m-%dT%H:%M:%SZ"), "who": {"kind": "unknown", "name": name, "known_by": "inferred"},
             "asked": "not recorded (back-filled from a commit made straight to main)", "changed": subj[:240],
             "where": [f"commit {sha[:9]}"], "proof": [f"commit {sha[:9]}"], "result": "unknown", "known": "inferred"}
        e["id"] = W.new_id(when, e["who"]) + f"-{sha[:7]}"
        try:
            W.add(e, past=True)
            n += 1
        except ValueError as x:
            print(f"{sha[:9]}: {x}")
    print(f"back-filled {n} entries")


if __name__ == "__main__":
    main(*sys.argv[1:3])
