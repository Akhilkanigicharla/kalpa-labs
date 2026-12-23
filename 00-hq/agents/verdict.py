#!/usr/bin/env python3
"""Reading the judge's (Vigil's) answer. Moved out of runner.py on 23 Dec 2026 (split by job, file-size rule) and made
stricter about what counts as an answer, after DeepSeek Harness's auto-review design (github.com/deepseek-ai/deepseek-harness,
MIT; packages/experimental/auto-review and its note "auto-review user approval fallback"):

- A closed answer shape: the verdict is a line that starts with PASS or FIX, allowing only markdown dressing in front
  ("**PASS**", "## FIX:", "> PASS", "- PASS", "`PASS`") or a "Verdict:" label. Free prose such as "this would not PASS"
  is not a verdict.
- "A failure says nothing about the action's risk": a judge answer with no verdict line and no scores is a judge failure,
  not a rejection. parse_verdict returns an empty verdict for it, and runner.apply retries the task without using up a try
  (at most JUDGE_MISSES times; then the answer is treated as a FIX, as before).
Standard library only.
"""
import re

SCORE_KEYS = ("accuracy", "usefulness", "complete", "rules")
MIN_SCORE = 3
JUDGE_MISSES = 2  # unreadable judge answers a task may get before one counts as a FIX
VERDICT_LINE = re.compile(r"^[ \t]*(?:[#*>`_\-][ \t#*>`_\-]*)?(?:(?:final[ \t]+)?verdict[ \t*_]*[:\-][ \t*_`]*)?(PASS\b|FIX\b)",
                          re.I | re.M)


def parse_verdict(text):
    """Vigil answers 'SCORES accuracy=4 usefulness=3 complete=5 rules=5' then 'PASS' or 'FIX: ...' (G-Eval style rubric,
    Liu et al. 2023). Returns (verdict starting at PASS/FIX, {score: n}). Old one-word answers still work (no scores).
    No verdict line and no scores: ("", {}) = the judge failed, which is not a rejection."""
    text = text or ""
    scores = {k: int(v) for k, v in re.findall(r"\b(" + "|".join(SCORE_KEYS) + r")\s*[=:]\s*([1-5])\b", text, re.I)}
    scores = {k.lower(): v for k, v in scores.items()}
    m = VERDICT_LINE.search(text)
    verdict = text[m.start(1):].strip() if m else ("" if not scores else text.strip())
    low = [k for k in SCORE_KEYS if k in scores and scores[k] < MIN_SCORE]
    if low and re.match(r"PASS\b", verdict, re.I):  # a PASS with a weak score is not a pass
        verdict = "FIX:\n" + "\n".join(f"- raise {k} (scored {scores[k]} of 5)" for k in low)
    return verdict, scores


def vigil_ok(verdict):
    return bool(re.match(r"\s*PASS\b", parse_verdict(verdict)[0], re.I))


def draft_rank(result, scores):
    """A failed draft's rank: code-check failures rank below any judged draft (fewer flags = better); judged drafts by the sum
    of their four judge scores."""
    if result.get("vmodel") in ("facts_check", "runner", "gate"):
        return -len(result.get("lint") or [1])
    return sum(scores.values()) if scores else 0


def same_fix(old, new):
    """The first fix bullet, normalised. Same bullet twice = the brief or the repo facts are missing, not the writing (MAST,
    Cemri et al. 2025: a third retry on an unchanged gap wastes calls)."""
    first = lambda t: re.sub(r"[^a-z0-9 ]", "", (re.findall(r"^\s*[-*]\s*(.+)$", t or "", re.M) or [""])[0].lower()).strip()
    return bool(old) and bool(first(old)) and first(old) == first(new)
