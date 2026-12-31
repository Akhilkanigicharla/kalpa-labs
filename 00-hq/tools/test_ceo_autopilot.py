#!/usr/bin/env python3
"""Tests for the daily CEO job (ceo_autopilot.py). Standard library only; no network, no model, nothing sent."""
import datetime as dt, json, os, shutil, sys, tempfile, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ceo_autopilot as C  # noqa: E402

ok = fail = 0


def t(name, cond):
    global ok, fail
    print(("  ✓ " if cond else "  ✗ ") + name)
    ok, fail = ok + bool(cond), fail + (not cond)


NOW = dt.datetime(2026, 12, 19, 4, 0, tzinfo=dt.timezone.utc)   # 09:30 IST

# ---- money
sales = [
    {"at": "2026-12-19T02:00:00Z", "world": "b3", "item": "ssc-cgl", "amount": 19900, "currency": "INR", "state": "paid"},
    {"at": "2026-12-15T10:00:00Z", "world": "b2", "item": "photo-intl", "amount": 499, "currency": "USD", "state": "paid"},
    {"at": "2026-12-01T10:00:00Z", "world": "b3", "item": "gate", "amount": 19900, "currency": "INR", "state": "paid"},
    {"at": "2026-12-10T10:00:00Z", "world": "b2", "item": "photo-in", "amount": 9900, "currency": "INR", "state": "refunded"},
    {"at": "2026-10-01T10:00:00Z", "world": "b3", "item": "old", "amount": 19900, "currency": "INR", "state": "paid"},
    {"at": "not a date", "world": "b3", "amount": 1, "currency": "INR", "state": "paid"},
]
m = C.money_summary(sales, NOW)
t("today counts only today's IST sales", m["today"] == {"INR": 19900})
t("7 days keeps rupees and dollars apart", m["d7"] == {"INR": 19900, "USD": 499} and m["n7"] == 2)
t("30 days leaves out older sales, bad dates and refunds", m["d30"] == {"INR": 39800, "USD": 499} and m["n30"] == 3 and m["refunds30"] == 1)
t("money is written the way Akhil reads it", C.fmt_money({"INR": 39800, "USD": 499}) == "₹398 + $4.99" and C.fmt_money({}) == "₹0")

# ---- buy pages
t("a page showing the closed line is closed", C.page_state({"buy_url": "u", "closed_marker": "Payments open soon"},
                                                           lambda u: (200, "<b>Payments open soon.</b>")) == "closed")
t("a page without it takes money", C.page_state({"buy_url": "u", "closed_marker": "Payments open soon"}, lambda u: (200, "Pay ₹199")) == "open")
t("no buy page is 'none'", C.page_state({"buy_url": ""}) == "none")
t("a pay page's own off notice is closed (Photo Studio, 25 Dec)", C.page_state({"buy_url": "u", "closed_marker": "Payments open soon"},
  lambda u: (200, '<p id="off"><b>This is not on sale yet.</b></p>')) == "closed")


def boom(u):
    raise urllib.error.URLError("down")


t("a page that does not answer is unknown, never a crash", C.page_state({"buy_url": "u"}, boom).startswith("unknown"))
t("a 404 is unknown", C.page_state({"buy_url": "u"}, lambda u: (404, "")).startswith("unknown"))

# ---- a small repo to decide in
root = tempfile.mkdtemp()
for d in ("00-hq/tasks", "00-hq/agents", "00-hq/status", "03-kits", "01-botbhai", "05-deals/site/src/bot", "00-hq/knowledge/marketing"):
    os.makedirs(os.path.join(root, d))
open(os.path.join(root, "03-kits/README.md"), "w").write("kits")
open(os.path.join(root, "01-botbhai/README.md"), "w").write("bot")
json.dump({"streams": []}, open(os.path.join(root, "00-hq/status/money-loop.json"), "w"))
json.dump({"recipes": [
    {"world": "b3", "owner": "Doot", "playbook": "sales-offer-lead-gen-strategist", "title": "Offer"},
    {"world": "b3", "owner": "Doot", "playbook": "sales-offer-lead-gen-strategist", "title": "Offer again"},
    {"world": "b1", "owner": "Kavi", "playbook": "marketing-content-creator", "title": "Post"},
    {"world": "b7", "owner": "Trading", "playbook": "x", "title": "never sold"},
    {"world": "b3", "owner": "Pixel", "playbook": None, "title": "no playbook"},
]}, open(os.path.join(root, "00-hq/agents/recurring.json"), "w"))
json.dump([{"id": f"X{i}", "status": "todo"} for i in range(6)], open(os.path.join(root, "00-hq/tasks/b1.json"), "w"))
json.dump({"posted": [{"at": "2026-12-18T22:39:00+05:30"}, {"at": "2026-12-01T09:00:00+05:30"}]},
          open(os.path.join(root, "05-deals/site/src/bot/state.json"), "w"))
json.dump([{"campaign": "M-1", "stage": "pack", "status": "review", "updated": "2026-12-19"},
           {"campaign": "M-2", "stage": "audience", "status": "rejected", "updated": "2026-12-18"},
           {"campaign": "M-0-v1-old", "stage": "brief", "status": "review"}], open(os.path.join(root, "00-hq/tasks/marketing.json"), "w"))

rows = C.menu(root)
t("the menu has each sellable agent once, never b7 or an agent without a playbook",
  [(r["world"], r["owner"]) for r in rows] == [("b3", "Doot"), ("b1", "Kavi")] and rows[0]["n"] == 1)
q = C.queue_stats(root)
t("queue counts per world", q["b1"]["todo"] == 6 and q["b3"]["todo"] == 0)
mk = C.marketing_state(root)
t("marketing: packs at legal and stopped campaigns, old campaigns left out",
  mk["campaigns"]["M-1"]["packs_waiting_legal"] == 1 and mk["campaigns"]["M-2"]["stopped"] and "M-0-v1-old" not in mk["campaigns"])
t("deals posted in the last 7 days", C.deals_posted(root, NOW) == 1)

pick = {"why": "kits can sell", "tasks": [
    {"menu": 1, "title": "Kit FAQ that answers why buy", "details": "Write 5 FAQ answers.", "read": ["03-kits/README.md", "../etc/passwd", "nope.md"]},
    {"menu": 1, "title": "Second task for the same agent", "details": "x", "read": ["03-kits/README.md"]},
    {"menu": 2, "title": "Post for BotBhai", "details": "y", "read": ["01-botbhai/README.md"]},
    {"menu": 9, "title": "Unknown agent", "details": "z", "read": ["03-kits/README.md"]},
]}
v = C.valid_tasks(pick, rows, root, q)
t("only real menu rows with room and real files pass; one task per agent", [x["title"] for x in v] == ["Kit FAQ that answers why buy"]
  and v[0]["read"] == ["03-kits/README.md"])
bad = {"tasks": [{"menu": 1, "title": "Deploy the new kit page", "details": "then publish", "read": ["03-kits/README.md"]},
                 {"menu": 1, "title": "Change the price to 99", "details": "x", "read": ["03-kits/README.md"]},
                 {"menu": 1, "title": "Offer", "details": "x", "read": []}]}
t("tasks that deploy, publish, change prices or read nothing are refused", C.valid_tasks(bad, rows, root, q) == [])
t("a menu number given as text still counts; backticks around a path are dropped",
  len(C.valid_tasks({"tasks": [{"menu": "1", "title": "FAQ", "details": "x", "read": ["`03-kits/README.md`"]}]}, rows, root, q)) == 1)
t("an answer that is not a task list is refused, never a crash", C.valid_tasks({"tasks": "none"}, rows, root, q) == [] and C.valid_tasks(None, rows, root, q) == [])
t("a model answer wrapped in prose still parses", C.parse_pick('Sure!\n{"tasks": []}\nDone') == {"tasks": []} and C.parse_pick("no json") is None)

facts = {"date": "2026-12-19", "money": C.money_summary([], NOW), "sales_ok": True, "queues": q, "marketing": mk, "deals7": 1, "red": ["agents"],
         "streams": [{"id": "kits", "world": "b3", "name": "Exam kits", "gates": [], "folder": "03-kits", "page": "open"},
                     {"id": "bot", "world": "b1", "name": "BotBhai", "gates": ["his tap"], "folder": "01-botbhai", "page": "closed"}]}
r = C.rule_tasks(facts, rows, root, q)
t("with no model, an open buy page with no sale gets a 'why no sale' review", len(r) == 1 and r[0]["world"] == "b3" and "Why no sale" in r[0]["title"])
f2 = {**facts, "streams": [{"id": "deals", "world": "b1", "name": "Deals", "gates": [], "folder": "01-botbhai", "page": "none", "convert": "free"},
                           {"id": "x", "world": "b1", "name": "Closed", "gates": [], "folder": "01-botbhai", "page": "none", "convert": "gate"}]}
q2 = {**q, "b1": {"todo": 0}}
r2 = C.rule_tasks(f2, rows, root, q2)
t("a free channel with no buy page (deals) also gets a review; a gated one does not", [x["title"] for x in r2] == ["Why no sale yet: Deals"]
  and r2[0]["owner"] == "Kavi")

calls = []


def fake_post(url, hdr, pay):
    calls.append(pay["model"])
    return {"choices": [{"message": {"content": json.dumps(pick)}, "finish_reason": "stop"}]}


C.runner.USAGE.clear()
tasks, model, why = C.decide(facts, rows, root, q, {"OPENROUTER_API_KEY": "k", "KL_RETRY_WAIT": "0"}, fake_post)
t("the free reasoning model decides, and its picks pass the code checks", len(tasks) == 1 and model and why == "kits can sell" and len(calls) == 1)
tasks2, model2, why2 = C.decide(facts, rows, root, q, {}, fake_post)
t("no model key: the rules decide", model2 is None and tasks2 and "rules" in why2)

day = dt.date(2026, 12, 19)
added = C.assign(tasks, root, day)
again = C.assign(tasks, root, day)
b3 = json.load(open(os.path.join(root, "00-hq/tasks/b3.json")))
t("assigned into the world's queue as a todo draft, once a day", added == ["CEO-b3-20261219-1"] and again == []
  and b3[0]["status"] == "todo" and b3[0]["owner"] == "Doot" and "nothing is published" in b3[0]["details"])

txt = C.note(facts, tasks, why, model)
t("the note gives sales, what takes money, what is closed and why, and the picks",
  "Sales: today ₹0" in txt and "Taking money: Exam kits" in txt and "BotBhai: closed · his tap" in txt and "CEO picks" in txt
  and "Red jobs: agents" in txt)
t("the note asks for Post/Skip taps only when posts are ready", "Your part" not in txt)
C.write_logs(root, facts, tasks, added, why, model, txt)
st = json.load(open(os.path.join(root, "00-hq/status/money.json")))
t("money.json and the day's CEO log are written", st["assigned"] == added and os.path.isfile(os.path.join(root, "00-hq/log/ceo/2026-12-19.md")))

t("a group or channel chat is refused", C.send("x", {"TELEGRAM_BOT_TOKEN": "t", "CEO_CHAT_ID": "-100123"}, False) is False)
t("dry run sends nothing", C.send("x", {"TELEGRAM_BOT_TOKEN": "t"}, True) is True)

runs = {"workflow_runs": [
    {"name": "agents", "status": "completed", "conclusion": "failure", "created_at": "2026-12-19T01:00:00Z"},
    {"name": "agents", "status": "completed", "conclusion": "success", "created_at": "2026-12-19T02:00:00Z"},
    {"name": "daily-brief", "status": "completed", "conclusion": "failure", "created_at": "2026-12-19T02:00:00Z"},
    {"name": "smoke", "status": "in_progress", "conclusion": None, "created_at": "2026-12-19T03:00:00Z"}]}
t("red jobs = latest run failed (a later green run clears it)", C.red_workflows("tok", NOW, lambda u: runs) == ["daily-brief"])
t("no GitHub token: red jobs unknown", C.red_workflows("", NOW) is None)

real = C.load(os.path.join(C.ROOT, "00-hq/status/money-loop.json"), {})
t("the real money-loop map lists every stream with its 6 steps and the human gates",
  real.get("streams") and all(set(s["steps"]) == {"find", "convert", "deliver", "support", "improve", "report"} for s in real["streams"])
  and all(st["auto"] in ("free", "gate", "manual") for s in real["streams"] for st in s["steps"].values()) and len(real.get("human_gates", [])) >= 5)
t("the real menu is not empty", len(C.menu(C.ROOT)) >= 5)

picks = {"facts": facts, "tasks": r, "model": None, "why": "rules", "text": "note"}
os.remove(os.path.join(root, "00-hq/status/money.json"))
C.apply(picks, root)
t("a saved decision writes the queue, the log and money.json", os.path.isfile(os.path.join(root, "00-hq/status/money.json")))
b3n = len(json.load(open(os.path.join(root, "00-hq/tasks/b3.json"))))
C.apply(picks, root)
t("applying the same picks twice adds nothing", len(json.load(open(os.path.join(root, "00-hq/tasks/b3.json")))) == b3n)

shutil.rmtree(root)
print(f"ceo_autopilot: {ok} checks passed" if not fail else f"ceo_autopilot: {fail} FAILED")
sys.exit(1 if fail else 0)
