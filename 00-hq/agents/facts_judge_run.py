#!/usr/bin/env python3
"""Run the fact gate + the cross-family grounding judge over the launch drafts (A622, 24 Dec 2026).

Reads 00-hq/marketing/launch/drafts.md (each "## title [sheet: X]" block is one draft), checks every
draft with facts_check (the 0-token regex gate) and, when OPENROUTER_API_KEY is set, with facts_judge
(a judge model from another family than the writer must quote the sheet line behind each claim, verified
in code). Prints a table; exits 1 only on a real FIX, so a missing key or an unreachable judge never
fails CI on its own. Runs on a free GitHub runner (facts-judge.yml), not on Claude tokens. Stdlib only.

    python3 00-hq/agents/facts_judge_run.py            # gate only, or gate + judge if a key is set
"""
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts_check  # noqa: E402
import facts_judge  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAUNCH = os.path.join(ROOT, "00-hq/marketing/launch")
# Free, non-Anthropic models (the drafts are written by an Anthropic-family model, so these are cross-family).
# Override with KL_JUDGE_MODELS="a,b,c". Tried best-first; the first that answers in format wins.
MODELS = os.environ.get("KL_JUDGE_MODELS", "deepseek/deepseek-chat-v3:free,qwen/qwen-2.5-72b-instruct:free,google/gemini-2.0-flash-exp:free").split(",")


def drafts(path):
    text = open(path, encoding="utf-8").read()
    for block in re.split(r"\n##\s+", text)[1:]:
        head, body = block.split("\n", 1)
        m = re.search(r"\[sheet:\s*([\w.-]+)\]", head)
        yield head.split("[")[0].strip(), (m.group(1) if m else ""), body.strip()


def or_call(messages):
    """One OpenRouter chat call across the free model list; returns text or '' (no key / all failed)."""
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        return ""
    for model in [m.strip() for m in MODELS if m.strip()]:
        try:
            req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 900}).encode(),
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=120) as r:
                out = json.loads(r.read())["choices"][0]["message"]["content"]
            if out and "CLAIM:" in out.upper():
                return out
        except Exception as e:  # try the next free model; never print the key
            print(f"  judge model {model} unavailable: {type(e).__name__}", file=sys.stderr)
    return ""


def main():
    rows, ready, fix, unchecked = [], 0, 0, 0
    sheets = {}
    for title, sheet_name, body in drafts(os.path.join(LAUNCH, "drafts.md")):
        sheet = sheets.get(sheet_name) or (open(os.path.join(LAUNCH, sheet_name), encoding="utf-8").read() if sheet_name else "")
        sheets[sheet_name] = sheet
        gate = facts_check.check(body, sheet, kind="mkt_copy")
        label, issues = facts_judge.judge(body, sheet, or_call)
        # Fail closed: a draft is READY only when the gate is clean AND the judge grounded every claim.
        state = "FIX" if (gate or label == "FIX") else ("UNCHECKED" if label == "UNCHECKED" else "READY")
        ready += state == "READY"
        fix += state == "FIX"
        unchecked += state == "UNCHECKED"
        rows.append((title, state, (gate + issues)[:4]))
    print("| draft | state | issues |\n|---|---|---|")
    for title, state, iss in rows:
        print(f"| {title} | {state} | {'; '.join(iss) if iss else '-'} |")
    print(f"\n{len(rows)} drafts: {ready} ready, {fix} need a fix, {unchecked} not checked yet (held out of the approval "
          f"queue, re-checked next run)" + ("" if os.environ.get("OPENROUTER_API_KEY") else "  [no judge key: gate ran, judge pending]"))
    return 1 if (fix or unchecked) else 0   # green only when every draft is grounded-checked and clean


if __name__ == "__main__":
    sys.exit(main())
