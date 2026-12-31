"""What a failed model call means, and what to do next (23 Dec 2026). Ported from DeepSeek Harness's retry policy
(github.com/deepseek-ai/deepseek-harness, MIT: packages/llm/llm/src/retry-policy.ts and packages/llm/llm-retry): retry only
what is worth retrying (server errors, timeouts, broken connections, empty answers, a per-minute rate limit), back off with
jitter, and never retry a refused key. Before this, every failed call cooled the model for an hour, so one passing 503 sent
the brain's plan to its second-choice model for the rest of the hour.

Actions:
  retry  - try the same model once more after `wait()` seconds (counts as a call against its daily cap)
  day    - the model's daily quota or credit is used up: cool it for 24 h
  key    - the key was refused or the model id is gone: cool it for 24 h and say so (retrying cannot help)
  skip   - this request was wrong for this model (too long, bad field): try the next model, no cool-down
  cool   - anything else: cool it for an hour (the old behaviour)
"""
import json, random, re, sys

# Not "quota" or "billing": Gemini's per-MINUTE 429 says "You exceeded your current quota, please check your plan and
# billing details" too, and cooling a model for a day on that emptied the brain's whole model list (23 Dec 2026 eval).
DAILY = re.compile(r"per[- ]?day|daily|tokens per day|\btpd\b|\brpd\b|credits?|insufficient", re.I)


def classify(status, error_text=""):
    err = (error_text or "").lower()
    if status == 429:
        return "day" if DAILY.search(err) else "retry"
    if status == 402:
        return "day"
    if status in (401, 403, 404):
        return "key"
    if status in (400, 413, 422):
        return "skip"
    if status in (0, 408, 500, 502, 503, 504, 529):
        return "retry"
    return "cool"


def empty_answer(choice, text):
    """An empty completion is a failure, not an answer (dsh LLM_EMPTY_RESPONSE). A cut-off answer is not retried: the same
    prompt would be cut off again."""
    return not text and choice.get("finish_reason") != "length"


def wait(attempt, status, base=0.5, cap=10.0, rate_limit_wait=20.0, jitter=0.1, rand=random.random):
    """Seconds to wait before retry number `attempt` (1 = first retry): 0.5 s doubling to a 10 s cap, +/-10% jitter. A
    per-minute rate limit gets `rate_limit_wait` instead, since free per-minute windows reset in under a minute."""
    delay = rate_limit_wait if status == 429 else min(cap, base * 2 ** (attempt - 1))
    return round(delay * (1 + jitter * (2 * rand() - 1)), 2)


def plan_parts(raw, text):
    """The plan object, or its parts. A small model can break the outer JSON (a stray quote in "note"); first_json then finds the
    first inner {"id": ...} and the picks looked empty. Each whole inner object still counts; the caller checks every id."""
    if not text or (isinstance(raw, dict) and ("top" in raw or "run" in raw)):
        return raw
    parts = []
    for chunk in re.findall(r"\{[^{}]*\}", text):
        try:
            parts.append(json.loads(chunk))
        except ValueError:
            pass
    top, run = [p for p in parts if p.get("id")], [p for p in parts if p.get("workflow")]
    return {"top": top, "run": run} if top or run else raw


def unused_plan(text, raw, model):
    """"rules", after saying why a real answer was not used: three times on 1 Jan 2027 the local model's was dropped without a word."""
    if text:
        got = [t.get("id") if isinstance(t, dict) else t for t in (raw or {}).get("top") or []]
        print(f"plan from {model} not used: " + (f"no id on the list in {str(got)[:160]}" if raw else "no JSON")
              + f"; {len(text)} characters, starts {text[:160]!r}, ends {text[-60:]!r}", file=sys.stderr)
    return "rules"
