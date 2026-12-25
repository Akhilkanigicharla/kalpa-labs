#!/usr/bin/env python3
"""Check one Instagram/Facebook reel or post draft before it reaches the approve-or-skip queue (A622).

Runs three checkers from the vendored instagram-agent-skill (MIT, 00-hq/vendor/instagram-agent-skill): the caption
lint (what shows before "... more"), the hook score (first line) and the machine-written look panel. All three are
local and offline. The result is advice for the writer; it never posts and never rewrites.

Use: python3 00-hq/marketing/ig_lint.py draft.txt [--hook "first spoken line"] [--json]
Exit 0 = nothing to fix, 1 = something to fix, 2 = could not run.
"""
import argparse
import json
import pathlib
import subprocess
import sys

SKILLS = pathlib.Path(__file__).resolve().parents[1] / "vendor" / "instagram-agent-skill" / "skills"
TOOLS = {"caption": "ig-caption/caption.py", "human": "ig-human/detect.py", "hook": "ig-reel/hookscore.py"}
MAX_CHARS = 20000  # a caption is 2,200 characters at most; anything far longer is not a caption
HOOK_OK = 50.0


def _run(tool: str, text: str) -> dict:
    """One checker, fed on stdin, isolated mode, 20 s limit. Its exit code 1 only means 'not ready'."""
    p = subprocess.run([sys.executable, "-I", str(SKILLS / TOOLS[tool]), "-", "--json"], input=text,
                       capture_output=True, text=True, timeout=20, check=False)
    try:
        return json.loads(p.stdout)
    except json.JSONDecodeError:
        return {"error": (p.stderr or "no output").strip()[:200]}


def lint(caption: str, hook: str | None = None) -> dict:
    caption = (caption or "").strip()[:MAX_CHARS]
    if not caption:
        return {"ok": False, "fix": ["empty draft"], "caption": None, "human": None, "hook": None}
    first = (hook or caption.splitlines()[0]).strip()
    cap, hum, hk = _run("caption", caption), _run("human", caption), _run("hook", first)
    fix = []
    if "error" in cap or "error" in hum or "error" in hk:
        return {"ok": False, "fix": ["checker failed to run"], "caption": cap, "human": hum, "hook": hk}
    for c in cap.get("checks", []):
        if isinstance(c, dict) and str(c.get("status", "")).upper() == "FAIL":
            fix.append(f"caption: {c.get('check', '')}: {c.get('detail', '')}".strip())
    if hum.get("verdict") == "FLAGGED":
        fix.append(f"reads machine-written (human score {hum.get('human_score')}): rewrite in plain, specific words")
    if float(hk.get("score", 0)) < HOOK_OK:
        fix.append(f"hook is weak ({hk.get('score')}/100, weakest: {hk.get('weakest')}): start on the reader's problem, with a number")
    return {"ok": not fix, "fix": fix, "caption": cap.get("verdict"), "human": hum.get("verdict"),
            "human_score": hum.get("human_score"), "hook": hk.get("score")}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("draft", help="text file with the caption, or - for stdin")
    ap.add_argument("--hook", help="the first spoken line, if it differs from the caption's first line")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        text = sys.stdin.read() if a.draft == "-" else pathlib.Path(a.draft).read_text(encoding="utf-8")
    except OSError as e:
        print(f"cannot read the draft: {e}", file=sys.stderr)
        return 2
    r = lint(text, a.hook)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(f"caption {r['caption']} · human {r['human']} · hook {r['hook']}")
        for f in r["fix"]:
            print(" fix:", f)
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
