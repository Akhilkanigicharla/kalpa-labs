#!/usr/bin/env python3
"""Tests for closer.py: free models and code checks close agent drafts; nothing waits for Claude. No network."""
import json, os, shutil, sys, tempfile
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import closer as C  # noqa: E402

ok = fail = 0


def t(name, cond):
    global ok, fail
    print(("  ✓ " if cond else "  ✗ ") + name)
    ok, fail = ok + bool(cond), fail + (not cond)


AT = datetime(2026, 12, 22, 8, 0, tzinfo=timezone.utc)
root = tempfile.mkdtemp()
for d in ("00-hq/tasks", "00-hq/knowledge", "00-hq/agents/memory", "01-botbhai", "00-hq/prices"):
    os.makedirs(os.path.join(root, d), exist_ok=True)
open(os.path.join(root, "01-botbhai/README.md"), "w").write("BotBhai answers salon customers on WhatsApp.")


def draft(i, text):
    open(os.path.join(root, f"00-hq/knowledge/{i}.md"), "w").write(f"# {i}\n\n_header_\n{text}\n")
    return f"00-hq/knowledge/{i}.md"


q = [
    {"id": "A1", "world": "b1", "status": "review", "title": "Research: salon booking habits", "details": "notes", "read": ["01-botbhai/README.md"],
     "output": draft("A1", "Salons book mostly by phone; UNVERIFIED: share of WhatsApp bookings."), "model": "openai/gpt-oss-120b",
     "updated": "2026-12-20T00:00:00Z", "created": "2026-12-20T00:00:00Z"},
    {"id": "A2", "world": "b1", "status": "review", "title": "Research: something off-task", "details": "", "read": [],
     "output": draft("A2", "Weather in Paris."), "model": "qwen/qwen3.8-27b", "updated": "2026-12-20T00:00:00Z", "created": "2026-12-20T00:00:00Z"},
    {"id": "A3", "world": "b1", "status": "review", "title": "Research: missing file", "output": "00-hq/knowledge/nope.md", "updated": "2026-12-19T00:00:00Z"},
    {"id": "A4", "world": "b1", "status": "review", "title": "Plan: price ladder", "details": "", "read": [], "priority": "P1",
     "output": draft("A4", "Charge ₹7,777 a month, guaranteed results."), "updated": "2026-12-19T00:00:00Z", "created": "2026-12-19T00:00:00Z"},
    {"id": "A5", "world": "b1", "status": "review", "title": "Plan: another price idea", "details": "", "read": [], "recurring": "plan",
     "output": draft("A5", "Charge ₹8,888 a month."), "updated": "2026-12-19T00:00:00Z", "created": "2026-12-19T00:00:00Z"},
    {"id": "R-b1-post-1", "world": "b1", "status": "review", "title": "One social post draft", "recurring": "post", "read": [],
     "output": draft("R-b1-post-1", "Old post"), "created": "2026-12-10T00:00:00Z", "updated": "2026-12-10T00:00:00Z"},
    {"id": "R-b1-post-2", "world": "b1", "status": "review", "title": "One social post draft", "recurring": "post", "read": [],
     "output": draft("R-b1-post-2", "Newer post"), "created": "2026-12-21T00:00:00Z", "updated": "2026-12-21T00:00:00Z"},
    {"id": "P1", "world": "b1", "status": "review", "title": "Landing page copy for salons", "read": [],
     "output": draft("P1", "Your front desk on WhatsApp."), "updated": "2026-12-21T00:00:00Z", "created": "2026-12-21T00:00:00Z"},
    {"id": "P2", "world": "b1", "status": "review", "title": "Offer email for gyms", "read": [],
     "output": draft("P2", "Your gym's front desk."), "updated": "2026-12-21T00:00:00Z", "created": "2026-12-21T00:00:00Z"},
    {"id": "P3", "world": "b1", "status": "review", "title": "Caption for today", "read": [], "recurring": "cap",
     "output": draft("P3", "Hello."), "updated": "2026-12-15T00:00:00Z", "created": "2026-12-15T00:00:00Z"},
    {"id": "P4", "world": "b1", "status": "review", "title": "Store listing description", "read": [],
     "output": draft("P4", "Saves tabs."), "updated": "2026-12-21T00:00:00Z", "created": "2026-12-21T00:00:00Z"},
    {"id": "D1", "world": "b1", "status": "done", "title": "old accepted", "output": draft("D1", "x")},
]
json.dump(q, open(os.path.join(root, "00-hq/tasks/b1.json"), "w"))
os.makedirs(os.path.join(root, "out"))
open(os.path.join(root, "out/p1.md"), "w").write("Findings: none. Lawyer read: none needed")
open(os.path.join(root, "out/p2.md"), "w").write("1. P0 · L1 · MISSING: refund line")
json.dump([{"id": "L-P1", "status": "review", "output": "out/p1.md", "source_task": "P1"},
           {"id": "L-P2", "status": "review", "output": "out/p2.md", "source_task": "P2"},
           {"id": "L-D1", "status": "review", "output": "out/p1.md", "source_task": "D1"},
           {"id": "L-M-x-pack", "status": "review", "output": "out/p1.md", "source_task": "M-x-pack", "pack": True}],
          open(os.path.join(root, "00-hq/tasks/legal.json"), "w"))

answers = {"Research: salon booking habits": "VERDICT: ACCEPT\nREASON: grounded notes.", "Research: something off-task": "VERDICT: DROP\nREASON: off task."}
calls = []


def post(url, hdr, pay):
    calls.append(pay["model"])
    user = pay["messages"][-1]["content"]
    title = user.split("TASK: ", 1)[1].split("\n", 1)[0]
    return {"choices": [{"message": {"content": answers.get(title, "VERDICT: ACCEPT\nREASON: ok")}, "finish_reason": "stop"}]}


C.runner.USAGE.clear()
tally = C.run(root, {"GROQ_API_KEY": "k", "OPENROUTER_API_KEY": "k", "KL_RETRY_WAIT": "0"}, post, max_judge=8, at=AT)
got = {x["id"]: x for x in json.load(open(os.path.join(root, "00-hq/tasks/b1.json")))}
t("a grounded internal draft is accepted by a free judge", got["A1"]["status"] == "done" and "free editor accepted" in got["A1"]["review_note"])
t("the judge is from another model family than the writer", calls and "gpt-oss" not in calls[0])
t("an off-task draft is dropped", got["A2"]["status"] == "rejected" and "dropped" in got["A2"]["review_note"])
t("a missing draft file is rejected", got["A3"]["status"] == "rejected" and "missing" in got["A3"]["review_note"])
t("a one-off P1 draft with invented claims goes back to its writer once, with the FIX list",
  got["A4"]["status"] == "todo" and got["A4"]["editor_fix"] == 1 and "EDITOR FIX" in got["A4"]["details"])
t("a recurring draft with invented claims is rejected, no judge call spent",
  got["A5"]["status"] == "rejected" and "claim problems" in got["A5"]["review_note"])
t("an older recurring draft is rejected when a newer one exists", got["R-b1-post-1"]["status"] == "rejected" and "newer" in got["R-b1-post-1"]["review_note"])
t("legal clear public copy is done, never posted here", got["P1"]["status"] == "done" and "nothing posted" in got["P1"]["review_note"])
t("public copy legal blocked is rejected with legal's note", got["P2"]["status"] == "rejected" and "P0" in got["P2"]["review_note"])
t("a 7-day-old daily public draft that legal never reached is rejected", got["P3"]["status"] == "rejected" and "stale" in got["P3"]["review_note"])
t("fresh public copy with no legal check yet waits for the legal team", got["P4"]["status"] == "review")
t("the newest recurring public draft waits for legal", got["R-b1-post-2"]["status"] == "review")
t("every closed row says a free closer did it", all(got[i].get("closed_by") == "closer (free models)" for i in ("A1", "A2", "P1", "P2")))
legal = {x["id"]: x for x in json.load(open(os.path.join(root, "00-hq/tasks/legal.json")))}
t("legal checks of closed drafts are closed; marketing packs are left to the swarm",
  legal["L-P1"]["status"] == "done" and legal["L-D1"]["status"] == "done" and legal["L-M-x-pack"]["status"] == "review")
t("only internal drafts spend judge calls", tally["judge_calls"] == 2 and len(calls) == 2)
mem = open(os.path.join(root, "00-hq/agents/memory/b1.jsonl")).read() if os.path.exists(os.path.join(root, "00-hq/agents/memory/b1.jsonl")) else ""
t("a rejection is saved as a lesson for the writers", "Editor rejected" in mem)

# budget and no-model cases
q2 = [dict(x, status="review") for x in q if x["id"] in ("A1", "A2")]
json.dump(q2, open(os.path.join(root, "00-hq/tasks/b1.json"), "w"))
calls.clear()
t2 = C.run(root, {"GROQ_API_KEY": "k", "KL_RETRY_WAIT": "0"}, post, max_judge=1, at=AT)
t("the judge budget caps model calls per run; the rest wait", t2["judge_calls"] == 1 and t2["waiting"] >= 1)
json.dump(q2, open(os.path.join(root, "00-hq/tasks/b1.json"), "w"))
t3 = C.run(root, {}, post, max_judge=8, at=AT, dry=True)
t("no model key: drafts wait, nothing is guessed", t3["done"] == 0 and t3["waiting"] == 2)
t("judge answers parse", C.parse_judge("**VERDICT:** accept\nREASON: fine") == (None, "fine") or C.parse_judge("VERDICT: accept\nREASON: fine") == ("ACCEPT", "fine"))

# 22 Dec 2026: backup judges with their own free quotas; never the writer's family; one all-refused draft ends the run's judging
jm = [m[2] for m in C.judge_models("gemini-3.8-flash")]
t("backup judges added, none from the writer's family", "qwen/qwen3.8-27b" in jm and not any("gemma" in m or "gemini" in m for m in jm))
t("old drafts with no writer get the review route plus the backups", [m[2] for m in C.judge_models("")][:4] == [m[2] for m in C.runner.ROUTES["review"]][:4]
  and "gemma-4-26b-a4b-it" in [m[2] for m in C.judge_models("")])
for i in ("Z1", "Z2", "Z3"):
    q4 = [{"id": i, "world": "b2", "status": "review", "title": "Research notes", "output": draft(i, "Notes from the files."), "created": "2026-12-20"}]
    json.dump(json.load(open(os.path.join(root, "00-hq/tasks/b2.json"))) + q4 if os.path.exists(os.path.join(root, "00-hq/tasks/b2.json")) else q4,
              open(os.path.join(root, "00-hq/tasks/b2.json"), "w"))
refused = []
def post429(url, hdr, pay):
    refused.append(pay["model"])
    raise C.runner.urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
t5 = C.run(root, {"GROQ_API_KEY": "k", "KL_RETRY_WAIT": "0"}, post429, max_judge=8, at=AT, dry=True)
t("when every free model refuses, the run stops judging after that draft", t5["judge_calls"] == 1 and t5["waiting"] >= 3)

shutil.rmtree(root)
print(f"closer: {ok} checks passed" if not fail else f"closer: {fail} FAILED")
sys.exit(1 if fail else 0)
