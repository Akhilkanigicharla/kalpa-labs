#!/usr/bin/env python3
"""A625: weekly check for newer versions of every vendored/third-party skill, so the agents' skills stay current on their own.

Reads the pinned commit for each source in .claude/skills/THIRD_PARTY.md, asks GitHub for the source repo's latest commit on
its default branch, and reports which packs have a newer upstream (with the compare link). It NEVER edits or bumps a pin:
a newer version is only ever applied after a human safety-reads the diff and tests it (that is what the tracking change it
opens is for). New tools Akhil sends join THIRD_PARTY.md and are picked up automatically. Runs in CI (uses `gh`), where the
Actions token can read public repos; from this repo's cloud box the external reads may be out of scope and are skipped.

Usage: python3 00-hq/tools/skills_refresh.py   -> writes 00-hq/tools/skills-refresh-report.md and prints behind packs."""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TP = os.path.join(ROOT, ".claude/skills/THIRD_PARTY.md")
OUT = os.path.join(ROOT, "00-hq/tools/skills-refresh-report.md")
# owner/repo -> pinned commit, parsed from the THIRD_PARTY table (github.com/owner/repo ... commit `abc1234`)
LINE = re.compile(r"github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)[^\n|]*?commit[s]?[ `]+([0-9a-f]{6,40})")


def pins(text):
    seen = {}
    for owner, repo, sha in LINE.findall(text):
        repo = repo.rstrip(".")
        seen.setdefault(f"{owner}/{repo}", sha[:12])  # first (newest-dated) pin wins
    return seen


def latest(full):
    """Latest commit sha on the default branch via gh; None if gh can't read it (out of scope / offline)."""
    try:
        br = subprocess.run(["gh", "api", f"repos/{full}", "--jq", ".default_branch"],
                            capture_output=True, text=True, timeout=30)
        if br.returncode != 0:
            return None
        branch = br.stdout.strip() or "main"
        c = subprocess.run(["gh", "api", f"repos/{full}/commits/{branch}", "--jq", ".sha"],
                           capture_output=True, text=True, timeout=30)
        return c.stdout.strip()[:12] if c.returncode == 0 and c.stdout.strip() else None
    except Exception:
        return None


def main():
    if not os.path.exists(TP):
        print("no THIRD_PARTY.md"); return 0
    pinned = pins(open(TP, encoding="utf-8").read())
    rows, behind, unknown = [], [], []
    for full, pin in sorted(pinned.items()):
        up = latest(full)
        if up is None:
            unknown.append(full); state = "unknown (gh could not read it here)"
        elif up.startswith(pin) or pin.startswith(up):
            state = "current"
        else:
            behind.append(full); state = f"NEWER upstream — review https://github.com/{full}/compare/{pin}...{up}"
        rows.append((full, pin, up or "?", state))
    lines = ["# Vendored skills — upstream version check", "",
             f"{len(pinned)} pinned sources. Newer-than-pin packs need a human safety-read of the diff + a test before any bump.",
             "", "| Source | Pinned | Upstream | State |", "|---|---|---|---|"]
    for full, pin, up, state in rows:
        lines.append(f"| {full} | `{pin}` | `{up}` | {state} |")
    open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    if behind:
        print("\nBEHIND:", ", ".join(behind))
    # exit 0 always: this is a report, not a gate
    return 0


if __name__ == "__main__":
    sys.exit(main())
