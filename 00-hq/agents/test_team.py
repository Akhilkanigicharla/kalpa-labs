"""A491 tests for the legal + advisory teams: python3 00-hq/agents/test_team.py (no network, no keys)."""
import datetime, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import runner, team_checks as T, team_watch as W

ROOT = runner.ROOT
PAGE = "<footer><p>Kalpa Labs, Hyderabad. Refunds at our <b>sole discretion</b>.</p><p>Only 3 seats left &mdash; hurry!</p></footer>"
GOOD = """Scope: page.html · sales page
Findings:
1. P0 · L4 · "Refunds at our sole discretion" · Rule: refund terms must be clear · Fix: "Full refund within 7 days if it does not work as described."
2. P0 · L7 · "Only 3 seats left - hurry!" · Rule: false urgency · Fix: remove it
3. P1 · L2 · MISSING: grievance officer name and contact · Rule: e-commerce rules · Fix: add the owner as grievance officer
Not legal advice: checked against Kalpa checks L1-L30 only.
Lawyer read: none needed for these findings"""


def t(name, ok):
    assert ok, name
    print("  ✓", name)


# ---- legal code checks
t("a correct legal review passes the code check", T.check("legal", GOOD, PAGE) == [])
bad = GOOD.replace('"Refunds at our sole discretion"', '"No refunds ever, under any condition"')
t("an invented quote is caught", any("not in the file" in i for i in T.check("legal", bad, PAGE)))
t("a finding without a quote or MISSING is caught", any("quote the exact words" in i for i in T.check("legal", GOOD.replace('"Only 3 seats left - hurry!"', "the urgency line"), PAGE)))
t("a finding without a checklist id is caught", any("L1-L30" in i for i in T.check("legal", GOOD.replace("P1 · L2 ·", "P1 ·"), PAGE)))
t("calling a page compliant is caught", any("never certify" in i for i in T.check("legal", GOOD + "\nThe page is fully compliant.", PAGE)))
t("missing disclaimer and lawyer line are caught", len(T.check("legal", "\n".join(GOOD.splitlines()[:4]), PAGE)) == 2)
t("a clean page may say no issues found", T.check("legal", "Scope: x\nNo issues found against checks L1-L30.\nNot legal advice: checked.\nLawyer read: none needed for these findings", PAGE) == [])
t("quotes with ... are checked part by part", T.quote_found("Kalpa Labs, Hyderabad ... sole discretion", T.plain(PAGE)) and not T.quote_found("Kalpa Labs ... full refund", T.plain(PAGE)))

# ---- advisory code checks
CTX = "rival A charges $15 (see https://example.org/rivals). Our kit is ₹199."
BRIEF = """Question: should the kit stay at ₹199?
Data: kit ₹199 (company-facts)
Maths: 199 × 10 = 1,990 and 1990 / 10 = 199
Verdict: RECOMMEND keep ₹199 - rivals cost more
Sources: `00-hq/agents/company-facts.md`, https://example.org/rivals"""
t("a sourced brief with right maths passes", T.check("advice", BRIEF, CTX, ROOT, {"199", "15", "10"}) == [])
t("wrong maths is caught", any(i.startswith("maths:") for i in T.check("advice", BRIEF.replace("= 1,990", "= 2,500"), CTX, ROOT, None)))
t("division and subtraction are checked", T.maths("500 / 4 = 125 and 300 - 120 = 180") == [] and T.maths("10 − 3 = 9") != [])
t("a missing verdict is caught", any("Verdict" in i for i in T.check("advice", BRIEF.replace("Verdict:", "Opinion:"), CTX, ROOT, None)))
t("a source file that does not exist is caught", any("does not exist" in i for i in T.check("advice", BRIEF.replace("company-facts.md", "made-up.md"), CTX, ROOT, None)))
t("an invented URL is caught", any("not in the files given" in i for i in T.check("advice", BRIEF.replace("example.org/rivals", "example.org/fake"), CTX, ROOT, None)))
t("an invented dollar price is caught", any("$49" in i for i in T.check("advice", BRIEF + "\nRival B: $49", CTX, ROOT, {"199", "15", "10"})))
t("INSUFFICIENT DATA without sources is a valid answer", T.check("advice", "Verdict: INSUFFICIENT DATA - no rival prices\nMissing data: rival prices", "", ROOT, None) == [])
t("other kinds are untouched", T.check("copy", "anything", "") == [])

t("a heading line like '**P0 (fix now)**' is not a finding", T.check("legal", "**P0 (fix now)**\n" + GOOD, PAGE) == [])
t("'not stated' / 'absent' count as a missing-item finding", T.check("legal", GOOD.replace("MISSING: grievance officer name and contact", "grievance officer is not stated"), PAGE) == [])
t("percent maths is checked", T.maths("2.36% of ₹999 = ₹23.58") == [] and T.maths("2.36% of 999 = 40") != [])
t("results of correct sums are allowed (not their inputs); a wrong sum gives nothing",
  T.derived("fee 2.36% of ₹999 = ₹23.58; 999 - 23.58 = ₹975.42; ₹999 × 2.36% = ₹23.58") == {"23", "975"} and T.derived("2 × 2 = 5") == set())
t("one wrong sum does not block the others", T.derived("2 × 2 = 5 and 10 × 3 = 30") == {"30"})
t("≈ counts as equals, and 'b × a%' is checked", T.maths("$6 × 83 ≈ ₹498") == [] and T.maths("₹999 × 2.36% = ₹40") != [])
t("a rival link in backticks counts as a link: fine when in the files, caught when invented",
  T.check("advice", BRIEF + ", `example.org/rivals`", CTX, ROOT, None) == [] and any("not in the files given" in i for i in T.check("advice", BRIEF + ", `rival.io/pricing`", CTX, ROOT, None)))

# ---- runner wiring: routes, judge notes, code check before the judge
for kind in ("legal", "advice"):
    r = runner.ROUTES[kind]
    t(f"{kind}: Gemini (long context) is tried before Groq (8k tokens/min free)", [m[0] for m in r].index(runner.GM) < [m[0] for m in r].index(runner.GQ))
    t(f"{kind}: OpenRouter first with a soft cap, Chinese open models (Qwen, GLM) and Google in the chain",
      r[0][0] == runner.OR and len(r[0]) == 4 and any("qwen" in m[2] for m in r) and any("glm" in m[2] for m in r) and any(m[0] == runner.GM for m in r))
    t(f"{kind}: judge rubric added", kind in runner.JUDGE_NOTES)
    t(f"{kind}: every judge differs in family from a Nemotron writer", all(runner.family(j[2]) != "nvidia" for j in runner.judges_for(r[0][2])))
t("legal and advisory are runner worlds", {"legal", "advisory"} <= set(runner.WORLDS))

root = tempfile.mkdtemp()
os.makedirs(os.path.join(root, "00-hq/agents"))
open(os.path.join(root, "x.html"), "w").write(PAGE)
open(os.path.join(root, "00-hq/agents/company-facts.md"), "w").write("Kit ₹999.")
calls = []


def post(url, hdr, pay):
    calls.append(pay["model"])
    return {"choices": [{"message": {"content": bad}, "finish_reason": "stop"}]}


task = {"id": "L-1", "world": "legal", "owner": "Vidhi", "kind": "legal", "title": "Legal check", "details": "", "read": ["x.html"]}
res = runner.work(task, {"OPENROUTER_API_KEY": "k", "GROQ_API_KEY": "k", "KL_RETRY_WAIT": "0"}, post, root)
n_legal = len(calls)
calls.clear()
sums = "Verdict: RECOMMEND keep\nMaths: fee 2.36% of ₹999 = ₹23.58; 999 - 23.58 = ₹975.42\nSources: `00-hq/agents/company-facts.md`"
res2 = runner.work({"id": "A-1", "world": "advisory", "owner": "Ganit", "kind": "advice", "title": "Unit economics", "details": "", "read": []},
                   {"GROQ_API_KEY": "k", "KL_RETRY_WAIT": "0"},
                   lambda u, h, p: (calls.append(p["model"]), {"choices": [{"message": {"content": sums if len(calls) == 1 else "SCORES accuracy=4 usefulness=4 complete=4 rules=5\nPASS"}, "finish_reason": "stop"}]})[1], root)
t("an advisory draft's own correct sums are not flagged as invented prices", res2["vmodel"] != "facts_check" and res2["verdict"].endswith("PASS"))
t("an invented legal quote goes back as FIX without spending a judge call",
  res["vmodel"] == "facts_check" and "not in the file" in res["verdict"] and n_legal == 1)

# ---- watchers
root = tempfile.mkdtemp()
os.makedirs(os.path.join(root, "00-hq/tasks")); os.makedirs(os.path.join(root, "00-hq/knowledge"))
for i in range(6):
    open(os.path.join(root, f"00-hq/knowledge/K{i}.md"), "w").write("draft")
q = [{"id": f"K{i}", "world": "b1", "status": "review", "output": f"00-hq/knowledge/K{i}.md", "kind": "copy", "title": f"Post {i}",
      "updated": f"2026-12-1{i}T00:00:00Z"} for i in range(6)]
q.append({"id": "C1", "world": "b1", "status": "review", "output": "00-hq/knowledge/K0.md", "kind": "code", "title": "Fix the post parser", "updated": "2026-12-19"})
q.append({"id": "T1", "world": "b1", "status": "todo", "kind": "copy", "title": "Post later"})
q.append({"id": "M-x-copy", "world": "b1", "status": "review", "output": "00-hq/knowledge/K0.md", "kind": "mkt_copy", "campaign": "M-x",
          "title": "Post copy for a campaign", "updated": "2026-12-19T00:00:00Z"})  # a swarm stage: legal reads it in the pack
json.dump(q, open(os.path.join(root, "00-hq/tasks/b1.json"), "w"))
open(os.path.join(root, "00-hq/ROADMAP.md"), "w").write(
    "## CEO queue\n- [ ] **C7** b4 · (2 min, decide) price for `x/a.md` pick one\n- [x] **C8** b4 · (decide) done already\n"
    "- [ ] **C9** hq · (10 min, laptop) add a secret\n- [ ] **C10** b7 · (0 min, do NOT do) Do not buy, decide nothing\n")
os.makedirs(os.path.join(root, "x")); open(os.path.join(root, "x/a.md"), "w").write("a")
day = datetime.date(2026, 12, 13)
os.environ.pop("KL_LEGAL_OLDEST", None)
lane_q, both, _ = W.watch("legal", day, root)  # 1 Jan 2027: 4 newest plus the 2 oldest, so an old draft is reached too
t("the oldest drafts have their own 2 slots a day on top of the 4 newest", both == ["L-K5", "L-K4", "L-K3", "L-K2", "L-K1", "L-K0"]
  and [x["id"] for x in lane_q if x.get("lane") == "oldest"] == ["L-K1", "L-K0"])
json.dump(lane_q[:1] + lane_q[-2:], open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))  # 1 newest and both oldest made today
t("the oldest lane does not use up the newest drafts' slots, and stays at 2 a day", W.watch("legal", day, root)[1] == ["L-K4", "L-K3", "L-K2"])
json.dump([{"id": f"X{i}", "status": "todo"} for i in range(W.MAX_OPEN)], open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))
t("a full legal queue takes nothing more, old or new", W.watch("legal", day, root)[1] == [])
os.remove(os.path.join(root, "00-hq/tasks/legal.json"))
t("bad or blank switch values mean the normal 2, and never more than 10", [W.oldest_cap({"KL_LEGAL_OLDEST": v}) for v in ("", "x", "-1", "0", "99")] == [2, 2, 2, 0, 10])
os.environ["KL_LEGAL_OLDEST"] = "0"  # the switch: off gives the old behaviour that the checks below describe
queue, added, _ = W.watch("legal", day, root)
t("legal watch takes newest public drafts first, up to 4 a day, never code, unfinished tasks or swarm stages",
  added == ["L-K5", "L-K4", "L-K3", "L-K2"] and all(x["kind"] == "legal" and x["read"][1] == W.CHECKLIST for x in queue))
json.dump(queue, open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))
_, again, _ = W.watch("legal", day, root)
t("legal watch respects the daily cap", again == [])
# A marketing pack that arrives after the 4 daily slots are used still goes to legal the same day, in its own lane (19 Dec 2026)
open(os.path.join(root, "00-hq/knowledge/P1.md"), "w").write("pack")
mq = [{"id": f"M-x-pack{i}", "world": "marketing", "status": "review", "output": "00-hq/knowledge/P1.md", "kind": "pack", "legal_gate": True,
       "title": "Marketing pack for legal review", "updated": "2026-12-13"} for i in range(3)]
json.dump(mq, open(os.path.join(root, "00-hq/tasks/marketing.json"), "w"))
lq, packs, _ = W.watch("legal", day, root)
t("a marketing pack skips the used-up daily slots, at most PACK_CAP a day", packs == ["L-M-x-pack0", "L-M-x-pack1"][:W.PACK_CAP]
  and all(x.get("pack") for x in lq if x["id"] in packs))
json.dump(lq, open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))
t("packs do not use up the other drafts' slots either", W.watch("legal", day, root)[1] == [])
os.remove(os.path.join(root, "00-hq/tasks/marketing.json"))
json.dump(queue, open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))
_, nextday, _ = W.watch("legal", day + datetime.timedelta(days=1), root)
t("next day it continues with the rest, never twice", nextday == ["L-K1", "L-K0"])
queue, added, _ = W.watch("advisory", day, root)
t("advisory watch briefs only open decide items (not done, not laptop chores, not do-not-do)", added == ["D-C7"])
t("the brief reads the CEO line and the files it names", queue[0]["read"][:2] == ["00-hq/ROADMAP.md#L2-L2", "x/a.md"] and queue[0]["kind"] == "advice")

# ---- digests
os.makedirs(os.path.join(root, "out"))
open(os.path.join(root, "out/l.md"), "w").write(GOOD + "\nLawyer read: NEEDS LAWYER - refund law for subscriptions")
open(os.path.join(root, "out/a.md"), "w").write(BRIEF)
json.dump([{"id": "L-K5", "status": "review", "output": "out/l.md", "title": "Legal check", "updated": "2"}],
          open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))
json.dump([{"id": "D-C7", "status": "review", "output": "out/a.md", "title": "Decision brief", "updated": "2"}],
          open(os.path.join(root, "00-hq/tasks/advisory.json"), "w"))
p, n = W.digest("legal", root)
reg = open(p).read()
t("legal register lists P0/P1 and NEEDS LAWYER, not P2", n == 1 and "L4" in reg and "NEEDS LAWYER - refund" in reg and "P2" not in reg)
p, n = W.digest("advisory", root)
t("advisory board shows each verdict", "RECOMMEND keep ₹199" in open(p).read())

# ---- real repo files the teams depend on
cl = open(os.path.join(ROOT, W.CHECKLIST), encoding="utf-8").read()
t("checklist has all 30 checks", all(f"| L{i} |" in cl for i in range(1, 31)))
for f in ("legal-reviewer", "legal-pages-keeper", "claims-checker", "sebi-data-guard", "decision-brief", "pricing-analyst",
          "competitor-analyst", "unit-economics", "growth-analyst",
          "first-visitor", "statistician", "store-listing", "tool-evaluator", "chart-checker", "ai-cost-advisor"):
    body = runner.playbook(f, ROOT)
    t(f"SOP {f} loads and fits the 2,500-character playbook window", 300 < len(body) < 2500 and "Fails if" in body)
recipes = json.load(open(os.path.join(ROOT, "00-hq/agents/recurring.json"), encoding="utf-8"))["recipes"]
for team in ("legal", "advisory"):
    mine = [r for r in recipes if r["world"] == team]
    days = set()
    for r in mine:
        days |= set(range(7)) if r.get("days") == "daily" else set(r.get("days", []))
    t(f"{team}: recipes use the team's model route and cover {len(days)} of 7 days (watcher covers every day)",
      mine and all(r["kind"] == ("legal" if team == "legal" else "advice") for r in mine) and len(days) >= 5)
print("team: all tests passed")
