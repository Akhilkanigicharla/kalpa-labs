#!/usr/bin/env python3
"""The brain's work-record answer (record_ask.py), after Antigravity's review of PR 423 (31 Dec 2026): the checker is
always of another family (finding 1); the cache, the day's budget and /council come first, no two models race, the
footer names the real models, and an unreadable record is never called "not in the record" (finding 3)."""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import testkit as K  # noqa: E402
import record_ask as R  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "record"))
from testfakes import prove  # noqa: E402

IDX = {"entries": [{"id": "20261231T100000Z-claude-c65a", "at": "2026-12-31T10:00:00Z",
                    "who": {"kind": "claude", "name": "C65a", "known_by": "session:x"}, "asked": "why empty",
                    "changed": "jobs name their files", "where": ["PR 417"], "proof": ["run 1"], "result": "works",
                    "known": "seen", "cause": "jobs went out with no files"}],
       "facts": [{"key": "gold.demo.win_rate_real", "kind": "real", "unit": "%", "period": "30 Nov-31 Dec", "label": "Gold bot, real demo win rate",
                  "history": [{"value": "27", "unit": "%", "period": "30 Nov-31 Dec", "as_of": "2026-12-31", "source": "audit",
                               "checked_by": "coordinator", "note": "", "status": "current"}]}],
       "lists": {}}


def models(answers, seen):
    """A fake model API: answers[model] -> text; records (model, kind of call) in seen."""
    def call(method, url, headers=None, body=None, timeout=30, tries=3, raw=False):
        if method != "POST":
            return 404, {}
        kind = "check" if "exactly what a question" in json.dumps(body["messages"]) else "pick"
        seen.append((body["model"], kind))
        text = answers.get((body["model"], kind))
        if kind == "check" and text == "yes":  # the exact check must copy proof words from the answer (confirm.py)
            text = prove()(body["messages"])[0]
        return (200, {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {}}) if text else (503, {"error": "busy"})
    return call


def brain(answers, seen, env, index=IDX):
    table = [("GET", r"contents/00-hq/record/index\.json", (200, json.dumps(index)) if index else (500, "GitHub down"))]
    b, gh, tg = K.make(table, env=env, models_call=models(answers, seen))
    return b, gh


pick = '{"ids": ["#1"]}'
# 1. only Google is configured: the picker's own family is never its checker, and the answer says "not confirmed"
seen = []
b, _ = brain({("gemini-3.8-flash", "pick"): pick, ("gemini-3.8-flash", "check"): "yes"}, seen, {"GEMINI_API_KEY": "k"})
out, why = R.answer(b, "what is the real demo win rate")
assert out and "Not confirmed" in out and ("gemini-3.8-flash", "check") not in seen, (out, seen)
# with a second family, it confirms; the footer names both real models
seen = []
b, _ = brain({("gemini-3.8-flash", "pick"): pick, ("glm-4.7-flash", "check"): "yes"}, seen, {"GEMINI_API_KEY": "k", "ZAI_API_KEY": "z"})
out, why = R.answer(b, "what is the real demo win rate")
assert "27 %" in out and "picked by google:gemini-3.8-flash, exact check by zhipu:glm-4.7-flash" in out, out
assert ("gemini-3.8-flash", "check") not in seen and seen[0] == ("gemini-3.8-flash", "pick")
# 3a. no race: one pick call per question, in the route's order (the second model is only asked if the first fails)
assert [s for s in seen if s[1] == "pick"] == [("gemini-3.8-flash", "pick")], seen
# 3b. the index is read once and kept
_, gh = brain({}, [], {"GEMINI_API_KEY": "k"})
b2, gh2 = brain({("gemini-3.8-flash", "pick"): pick, ("glm-4.7-flash", "check"): "yes"}, [], {"GEMINI_API_KEY": "k", "ZAI_API_KEY": "z"})
R.answer(b2, "what is the real demo win rate"); R.answer(b2, "what is the real demo win rate")
assert sum(1 for c in gh2.calls if "index.json" in c[1]) == 1
# 3c. an unreadable record is said so, never "not in the record"
b, _ = brain({}, [], {"GEMINI_API_KEY": "k"}, index=None)
assert R.answer(b, "why is gold losing") == (None, "I couldn't read the work record just now")
# 3c2. every model out: a list question is still answered by code, an exact match too
b, _ = brain({}, [], {"GEMINI_API_KEY": "k"}, index=dict(IDX, lists={"sale": "On sale: Map Story Rs 299"}))
out, why = R.answer(b, "what can people buy now")
assert out and out.startswith("On sale") and "listed by code" in out, (out, why)
# 3d. no model answers: said so
b, _ = brain({}, [], {"GEMINI_API_KEY": "k"})
assert R.answer(b, "why is gold losing")[1] == "No free model could search the work record just now"
# 3e. in the brain's answer: the day's budget comes first (no model call, no record read), and /council skips the record
seen = []
b, gh = brain({("gemini-3.8-flash", "pick"): pick, ("glm-4.7-flash", "check"): "yes"}, seen, {"GEMINI_API_KEY": "k", "ZAI_API_KEY": "z"})
b.st.d.setdefault("day", {})["asks"] = 10 ** 6
b.st.today = lambda k: 10 ** 6 if k == "asks" else 0
assert b.answer("what is the real demo win rate") is None and not seen and not any("index.json" in c[1] for c in gh.calls)
b, gh = brain({("gemini-3.8-flash", "pick"): pick, ("glm-4.7-flash", "check"): "yes"}, [], {"GEMINI_API_KEY": "k", "ZAI_API_KEY": "z"})
first = b.answer("what is the real demo win rate")
assert first and "From the work record" in first and "(same question" in (b.answer("what is the real demo win rate") or "")
b, gh = brain({}, [], {"GEMINI_API_KEY": "k"}, index=None)
b.answer("anything new", council=True)
assert not any("index.json" in c[1] for c in gh.calls)
b, gh = brain({}, [], {"GEMINI_API_KEY": "k"}, index=None)
said = b.answer("why is gold losing") or ""
assert said.startswith("I couldn't read the work record just now; from the brain's search:"), said[:80]
assert not re.search(r"by code; no model", said)
print("record answers: all checks passed")
