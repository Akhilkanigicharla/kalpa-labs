#!/usr/bin/env python3
"""Checks for draft_checks.py. Every probe is tried on one known-bad line and one clean line (the rule in DeepSeek
Harness's dsh-trim-cot-leakage skill). Run: python3 00-hq/agents/test_draft_checks.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft_checks as d
import facts_check

fails = 0
def check(name, cond):
    global fails
    print(("ok   " if cond else "FAIL ") + name); fails += 0 if cond else 1

BAD_CLEAN = [  # (label, known-bad line from a real or typical draft, clean line that must pass)
    ("thinking tags", "<think>the post needs a hook</think>", "Think about your next booking."),
    ("thinking tags", "<thought>Slide 1 is the hook</thought>", "A thoughtful plan for revision."),
    ("talks as an AI", "As an AI, I cannot promise results.", "Our AI replies in Telugu and English."),
    ("talks about the prompt", "Wait, the prompt says the product card is data.", "The salon owner asks for a price list."),
    ("thinking out loud", "Wait, looking at the Rules section again.", "Wait times drop when bookings are online."),
    ("thinking out loud", "Let me draft:", "Let me know if you need help setting it up."),
    ("chat filler", "Sure! Here's the revised draft:", "Here is your booking link for Friday."),
    ("our prompt's labels", "No prices included as per COMPANY FACTS.", "No prices yet: the pilot is free for 14 days."),
    ("our prompt's labels", "**Vigil Compliance Check:**", "Vigilant staff keep the gym safe."),
]
for label, bad, clean in BAD_CLEAN:
    hits = d.leaks(bad, "mkt_copy")
    check(f"{label}: catches {bad[:30]!r}", any(label in h for h in hits))
    check(f"{label}: passes {clean[:30]!r}", d.leaks(clean, "mkt_copy") == [])

check("internal notes may cite COMPANY FACTS", d.leaks("Source: COMPANY FACTS (nothing on sale).", "reasoning") == [])
check("internal notes may say what the task asks", d.leaks("The task asks for 8 points; rules cap lists at 5.", "review") == [])
check("thinking out loud is caught in internal notes too", d.leaks("Okay, so first I will list the risks.", "reasoning") != [])
check("code is never checked for leaks", d.leaks("print('>>> Vigil')", "code") == [])
check("fenced blocks are skipped", d.leaks("Post:\n```\nLet me draft: sample\n```\nDone.", "mkt_copy") == [])
check("a 'don't write' example is not a leak", d.leaks("Don't write 'As an AI' in posts.", "mkt_copy") == [])

claim = "All backups stay in your own Drive, we never see them."
check("trust claim without proof is flagged", d.claims(claim, "") != [])
check("trust claim backed by the repo files passes", d.claims(claim, "README: we never see them, backups stay local.") == [])
check("trust claim marked UNVERIFIED passes", d.claims("UNVERIFIED: end-to-end encrypted", "") == [])
check("partner claim is flagged", d.claims("Kalpa is an official partner of the store.", "") != [])
check("plain privacy promise without absolutes passes", d.claims("Your CV goes to your own Drive.", "") == [])
check("trust claims only for customer-facing kinds", d.check(claim, "", "reasoning") == [] and d.check(claim, "", "mkt_copy") != [])
check("at most 4 issues, one per kind of problem", len(d.check("Let me draft:\nLet me check:\n" + "COMPANY FACTS\n" * 9, "", "copy")) == 2)

lint = facts_check.check("Sure! Here's the revised draft:\nBook a free 14-day pilot.", "", kind="mkt_copy")
check("facts_check runs the new checks", any("chat filler" in i for i in lint))
check("facts_check leaves clean copy alone", facts_check.check("Book a free 14-day pilot.", "", kind="mkt_copy") == [])
cut_in = "Plan your exam days.\nNo prices included as per COMPANY FACTS.\n1. Open the tracker.\nThe prompt says to add a link."
check("cut_leaks cuts prompt-label and prompt-talk lines from a post", d.cut_leaks(cut_in, "mkt_copy") == ("Plan your exam days.\n1. Open the tracker.", 2))
check("cut_leaks leaves internal notes alone", d.cut_leaks(cut_in, "advice") == (cut_in, 0))
check("cut_leaks never cuts a draft to nothing", d.cut_leaks("Vigil says hi", "copy") == ("Vigil says hi", 0))

# A622: false "free" claim about a paid product (the two fabricated Map Story captions must both fail)
MS = "Map Story skill needs a paid Claude plan. ₹299 in India. One free change on a made-for-you video."
cap_with = "Map Story turns your photos into a map. It is free to use and lets you trace your route."
cap_without = "Map Story is a free tool that turns your trip photos into an animated map of your journey."
check("A/B caption 1 (free to use) fails against the fact sheet", d.free_claims(cap_with, MS) != [])
check("A/B caption 2 (free tool) fails against the fact sheet", d.free_claims(cap_without, MS) != [])
check("both captions fail through the public check", d.check(cap_with, MS, "mkt_copy") != [] and d.check(cap_without, MS, "mkt_copy") != [])
check("a real free offer (free 14-day pilot) still passes", d.free_claims("Book a free 14-day pilot.", "Free today: BotBhai 14-day pilot, exam tracker.") == [])
check("'one free change' is not flagged", d.free_claims("Includes one free change.", MS) == [])
check("a free product named in the fact sheet passes", d.free_claims("The exam tracker is free.", "Free today: exam tracker, Tab Lifeboat free plan.") == [])
check("free check is customer-facing only", d.check(cap_without, MS, "reasoning") == [])

# A622 round 2: wrong price, invented feature, missing paid-plan line; a correct draft passes.
SHEET = ("## Status & prices\n- Map Story skill: ₹299. Both skills ₹499. Made-for-you ₹499.\n"
         "- The skill needs a paid Claude plan with code execution turned on.\n"
         "## Never say (false)\n- trip photos into a map\n- free tool\n")
good = "The Map Story skill makes animated atlas videos for reels; it needs a paid Claude plan with code execution turned on. ₹299 in India."
wrong_price = "The Map Story skill is ₹199 in India. It needs a paid Claude plan with code execution turned on."
invented = "Map Story turns your trip photos into a map, in Telugu or Hindi."
no_plan = "Add the Map Story skill to Claude and make animated atlas videos. ₹299 in India."
check("wrong price (₹199) fails", d.numbers(wrong_price, SHEET) != [] and d.check(wrong_price, SHEET, "mkt_copy") != [])
check("invented feature fails", d.never_say(invented, SHEET) != [] and d.check(invented, SHEET, "mkt_copy") != [])
check("missing paid-plan line fails", d.skill_plan(no_plan) != [] and d.check(no_plan, SHEET, "mkt_copy") != [])
check("a correct draft passes all checks", d.check(good, SHEET, "mkt_copy") == [])
check("made-for-you needs no plan line", d.skill_plan("We make the video for you from your brief; no Claude plan needed. ₹499.") == [])
check("a right price in the sheet passes", d.numbers("Both skills ₹499 in India.", SHEET) == [])

# Chart Story has NO made-for-you offer (map videos only). A draft that invents one must fail.
CHART_SHEET = ("## Status & prices\n- Chart Story is sold ONLY as the skill: ₹299. Both skills ₹499.\n"
               "- The skill needs a paid Claude plan with code execution turned on.\n"
               "## Never say (false)\n- we make the video for you\n- send us a brief and we make\n- made-for-you chart video\n")
false_chart = "Chart Story: send us a brief and we make the video for you. ₹499."
good_chart = "Turn numbers into a chart video with the Chart Story skill for Claude; it needs a paid Claude plan with code execution turned on. ₹299 in India."
check("false made-for-you Chart Story offer fails", d.never_say(false_chart, CHART_SHEET) != [] and d.check(false_chart, CHART_SHEET, "mkt_copy") != [])
check("a correct Chart Story skill draft passes", d.check(good_chart, CHART_SHEET, "mkt_copy") == [])

# The paid-plan line may be in Telugu: a Telugu skill post with it passes, without it fails.
te_with = ("Map Story skill \u0c12\u0c15\u0c38\u0c3e\u0c30\u0c3f add \u0c1a\u0c47\u0c38\u0c41\u0c15\u0c4b\u0c02\u0c21\u0c3f. "
           "\u0c26\u0c40\u0c28\u0c4d\u0c28\u0c3f \u0c35\u0c3e\u0c21\u0c3e\u0c32\u0c02\u0c1f\u0c47 code execution \u0c06\u0c28\u0c4d \u0c1a\u0c47\u0c38\u0c3f\u0c28, "
           "\u0c1a\u0c46\u0c32\u0c4d\u0c32\u0c3f\u0c02\u0c2a\u0c41 Claude \u0c2a\u0c4d\u0c32\u0c3e\u0c28\u0c4d \u0c09\u0c02\u0c21\u0c3e\u0c32\u0c3f.")
te_without = "Map Story skill \u0c12\u0c15\u0c38\u0c3e\u0c30\u0c3f add \u0c1a\u0c47\u0c38\u0c41\u0c15\u0c4b\u0c02\u0c21\u0c3f, \u20b9299."
check("Telugu skill post with the Telugu plan line passes", d.skill_plan(te_with) == [])
check("Telugu skill post without the plan line fails", d.skill_plan(te_without) != [])
sys.exit(1 if fails else 0)
