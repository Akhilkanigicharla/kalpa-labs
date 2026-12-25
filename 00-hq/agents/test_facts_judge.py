#!/usr/bin/env python3
"""Tests for facts_judge.py (cross-family fact-grounding judge). No network: the judge model is faked.
What matters is the code check - a quote must be a real line in the sheet, so the judge cannot hallucinate
support. Run: python3 00-hq/agents/test_facts_judge.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import facts_judge as fj  # noqa: E402

fails = 0


def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails += 1


SHEET = (
    "## Status & prices\n"
    "- Map Story skill: \u20b9299, one payment. Both skills \u20b9499.\n"
    "- The skill needs a paid Claude plan with code execution turned on.\n"
    "- Made-for-you: usually ready in a few hours, at most 24 hours; full refund if not delivered within 24 hours.\n"
)

# A judge reply that grounds every claim in a real sheet line.
GOOD = ("CLAIM: skill is \u20b9299 | QUOTE: Map Story skill: \u20b9299, one payment.\n"
        "CLAIM: needs a paid Claude plan | QUOTE: The skill needs a paid Claude plan with code execution turned on.\n"
        "VERDICT: PASS")
WRONG_PRICE = "CLAIM: skill is \u20b9199 | QUOTE: UNSUPPORTED\nVERDICT: FIX"
INVENTED = "CLAIM: turns your photos into a map | QUOTE: UNSUPPORTED\nVERDICT: FIX"
MISSING_PLAN = ("CLAIM: skill is \u20b9299 | QUOTE: Map Story skill: \u20b9299, one payment.\n"
                "MISSING: paid-Claude-plan line\nVERDICT: FIX")
# Adversarial 1: the judge LIES, claiming a quote that is not in the sheet. The code check must still fail it.
HALLUCINATED = "CLAIM: skill is \u20b9199 | QUOTE: Map Story skill: \u20b9199, one payment.\nVERDICT: PASS"
# Adversarial 2: the judge quotes a REAL but UNRELATED sheet line for a priced claim (number mismatch).
UNRELATED_NUM = "CLAIM: skill is \u20b9299 | QUOTE: The skill needs a paid Claude plan with code execution turned on.\nVERDICT: PASS"
# Adversarial 3: a real but unrelated line for a no-number claim (no shared content word).
UNRELATED_WORD = "CLAIM: ready in a few hours | QUOTE: Map Story skill: \u20b9299, one payment.\nVERDICT: PASS"
EMPTY = "Looks fine to me. PASS"

# verify(): the deterministic layer.
check("a grounded draft passes", fj.verify(GOOD, SHEET)[0] is True)
check("wrong price (unsupported) fails", fj.verify(WRONG_PRICE, SHEET)[0] is False)
check("invented feature (unsupported) fails", fj.verify(INVENTED, SHEET)[0] is False)
check("missing paid-plan line fails", fj.verify(MISSING_PLAN, SHEET)[0] is False)
check("a hallucinated quote not in the sheet fails", fj.verify(HALLUCINATED, SHEET)[0] is False)
check("a real but unrelated quote (number mismatch) fails", fj.verify(UNRELATED_NUM, SHEET)[0] is False)
check("a real but unrelated quote (no shared word) fails", fj.verify(UNRELATED_WORD, SHEET)[0] is False)
check("a judge that quotes nothing fails", fj.verify(EMPTY, SHEET)[0] is False)
check("the missing-line issue names the plan line", any("plan" in i.lower() for i in fj.verify(MISSING_PLAN, SHEET)[1]))
check("the hallucinated-quote issue says it's not in the sheet",
      any("not a line in the fact sheet" in i for i in fj.verify(HALLUCINATED, SHEET)[1]))
check("the unrelated-quote issue flags the missing number",
      any("wrong line" in i for i in fj.verify(UNRELATED_NUM, SHEET)[1]))

# judge(): end to end with an injected fake call.
by_text = {"good": GOOD, "wrong": WRONG_PRICE, "miss": MISSING_PLAN}


def fake_call(which):
    return lambda messages: by_text[which]


check("judge() PASS on a grounded draft", fj.judge("Map Story skill, \u20b9299.", SHEET, fake_call("good")) == ("PASS", []))
lbl, iss = fj.judge("Map Story skill, \u20b9199.", SHEET, fake_call("wrong"))
check("judge() FIX on a wrong price", lbl == "FIX" and iss)
lbl2, iss2 = fj.judge("Add the Map Story skill. \u20b9299.", SHEET, fake_call("miss"))
check("judge() FIX when the plan line is missing", lbl2 == "FIX" and any("plan" in i.lower() for i in iss2))
check("judge() UNCHECKED (not PASS) when no judge family answers", fj.judge("x", SHEET, lambda m: "") == ("UNCHECKED", []))

sys.exit(1 if fails else 0)
