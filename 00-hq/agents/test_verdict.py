#!/usr/bin/env python3
"""Checks for verdict.py, with a before/after count on the answer shapes free judge models give.
Run: python3 00-hq/agents/test_verdict.py"""
import os, re, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import verdict as V
import runner as R

fails = 0
def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name); fails += 0 if cond else 1

S = "SCORES accuracy=5 usefulness=4 complete=4 rules=5\n"
# (judge answer, what it means: pass | fix | none = no usable answer). The last case is a real one from the legal queue
# (M-tips-b8-2026w52-pack-r2): the reviewer wrote a report with no verdict line, and the old parser counted it as a FIX.
SHAPES = [
    (S + "PASS", "pass"), (S + "**PASS**", "pass"), ("**SCORES** accuracy=5 usefulness=5 complete=5 rules=5\n**PASS**", "pass"),
    (S + "Verdict: PASS", "pass"), (S + "**Verdict:** PASS", "pass"), (S + "## Verdict\nPASS", "pass"), (S + "- PASS", "pass"),
    (S + "> PASS", "pass"), (S + "`PASS`", "pass"), (S + "Final verdict: PASS.", "pass"), ("<think>ok</think>\n" + S + "PASS", "pass"),
    (S + "FIX:\n- add the source", "fix"), (S + "Verdict: FIX:\n- add the source", "fix"),
    ("SCORES accuracy=2 usefulness=4 complete=4 rules=5\nPASS", "fix"), (S + "This draft would not PASS review.", "fix"),
    ("**Legal Review of M-tips-b8-2026w52-pack-r2**\n\n**Findings - none**\nAll content complies with the Kalpa legal checklist.", "none"),
]


def old_parse(text):  # runner.parse_verdict as it was before 23 Dec 2026, for the before/after count
    scores = {k.lower(): int(v) for k, v in re.findall(r"\b(" + "|".join(V.SCORE_KEYS) + r")\s*[=:]\s*([1-5])\b", text, re.I)}
    m = re.search(r"^\s*\**\s*(PASS\b|FIX\b)", text, re.I | re.M)
    v = text[m.start(1):].strip() if m else text.strip()
    return "FIX" if any(n < V.MIN_SCORE for n in scores.values()) and re.match(r"PASS\b", v, re.I) else v


def meaning(v):
    return "pass" if re.match(r"PASS\b", v, re.I) else "none" if not v else "fix"


before = sum(meaning(old_parse(t)) == want for t, want in SHAPES)
after = sum(meaning(V.parse_verdict(t)[0]) == want for t, want in SHAPES)
print(f"judge answer shapes read right: before {before} of {len(SHAPES)}, after {after} of {len(SHAPES)}")
check("every shape is read right now", after == len(SHAPES))
for t, want in SHAPES:
    check(f"{want}: {t.splitlines()[-1][:40]!r}", meaning(V.parse_verdict(t)[0]) == want)

check("prose PASS mid-line is not a verdict", meaning(V.parse_verdict("I think it can PASS.")[0]) == "none")
check("runner uses the same parser", R.parse_verdict is V.parse_verdict and R.vigil_ok is V.vigil_ok)

TMP = tempfile.mkdtemp()
# apply(): an unreadable answer costs no try, twice at most; the third counts as a FIX
task = {"id": "T1", "title": "t", "status": "todo", "tries": 0}
res = {"draft": "d", "model": "m", "kind": "copy", "verdict": SHAPES[-1][0], "vmodel": "j"}
check("1st unreadable answer: no try used", R.apply(task, dict(res), root=TMP) == "todo" and task["tries"] == 0
      and task["last_error"] == "vigil answer unreadable")
R.apply(task, dict(res), root=TMP)
check("2nd unreadable answer: still no try", task["tries"] == 0 and task["judge_misses"] == 2)
check("3rd unreadable answer counts as a FIX", R.apply(task, dict(res), root=TMP) == "todo" and task["tries"] == 1
      and task["vigil_notes"].startswith("FIX:"))
task = {"id": "T2", "title": "t", "status": "todo", "tries": 0}
check("no answer at all: no try, no miss counted", R.apply(task, dict(res, verdict=""), root=TMP) == "todo"
      and task["tries"] == 0 and task.get("judge_misses", 0) == 0 and task["last_error"] == "vigil unavailable")
sys.exit(1 if fails else 0)
