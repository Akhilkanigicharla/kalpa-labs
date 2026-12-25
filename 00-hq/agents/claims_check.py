#!/usr/bin/env python3
"""Check finished marketing drafts against a product's fact sheet before they reach Akhil's approval card.

    python3 00-hq/agents/claims_check.py tab-lifeboat-facts.md 00-hq/knowledge/R-b4-faq-20261219.md [...]

The sheet is a file in 00-hq/marketing/launch. Each draft gets the 0-token gates of draft_checks (open questions such as
UNVERIFIED or NEEDS AKHIL, the sheet's "Never say" list, numbers that are not on the sheet, unproven trust claims, false
"free" claims). Exit 1 if any draft fails. Standard library only, no model, so it runs anywhere for free.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft_checks  # noqa: E402

LAUNCH = os.path.join(draft_checks.ROOT, "00-hq/marketing/launch")


def body_of(text):
    """Drop the agent header (title line and the '_Agent: ..._' line) so only the deliverable is checked."""
    lines = text.splitlines()
    while lines and (not lines[0].strip() or lines[0].startswith("#") or lines[0].startswith("_Agent:")):
        lines.pop(0)
    return "\n".join(lines)


def check_file(path, sheet_text):
    with open(path, encoding="utf-8") as f:
        return draft_checks.check(body_of(f.read()), sheet_text, kind="mkt_copy")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    sheet = open(os.path.join(LAUNCH, argv[0]), encoding="utf-8").read()
    bad = 0
    for path in argv[1:]:
        issues = check_file(path, sheet)
        print(f"{'FAIL' if issues else 'PASS'}  {os.path.basename(path)}")
        for i in issues:
            print(f"      - {i}")
        bad += bool(issues)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
