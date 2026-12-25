#!/usr/bin/env python3
"""Money autopilot: Kalpa's daily CEO job on free models (19 Dec 2026).

Akhil, 19 Dec 2026: "I want you to develop in such a way company run its self with all the agents even your tokens are out
like a company in autopilot which only goal to earn money". No Claude session is involved: this runs on a GitHub runner,
started by the Oracle timer (oracle-backup.yml starts it if Oracle misses), with free models (runner.py routes).

Every day it:
  1 READS   real sales (sales_ledger.mjs: the checkout's own records in Netlify Blobs), whether each buy page takes money
            today (00-hq/status/money-loop.json), the agent queues, the marketing swarm, deals posted, red workflows.
  2 DECIDES up to 3 tasks for the agent teams that most raise the chance of the next sale. A free reasoning model picks
            from a fixed menu of agents (recurring.json); code checks every pick; if no model answers, simple rules pick.
  3 ASSIGNS them into the world queues (agents.yml works them within the hour). Drafts only: nothing is published, sent,
            priced, paid or merged by an agent; Akhil's gates (money-loop.json "human_gates") stay as they are.
  4 REPORTS one money note to Akhil's private Telegram chat, and writes 00-hq/log/ceo/<date>.md + 00-hq/status/money.json.

Usage: python3 00-hq/tools/ceo_autopilot.py --sales sales.json [--date 2026-12-19] [--dry-run] [--offline]
  --dry-run  prints the note, writes nothing to queues, sends nothing.  --offline  no HTTP (buy pages, GitHub, models).
Standard library only. Never prints a key, an email or a payment ID.
"""
import argparse, datetime as dt, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "00-hq/agents"))
import runner  # noqa: E402  (free-model routes + call(); same quotas the agents use)

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
REPO = "Akhilkanigicharla/kalpa-labs"
SELL_WORLDS = ["b1", "b2", "b3", "b4", "b5", "b6", "b8", "hq", "advisory"]  # b7 is never sold (SEBI); marketing has its own pipeline
MAX_NEW = 3        # CEO tasks a day
MAX_OPEN = 6       # same as feeder.py: a world with this many open tasks gets nothing new
USD_INR = 85       # only for the one "total" line; per-currency totals are shown too
BLOCKED = re.compile(r"\b(publish|go live|deploy|merge|place (?:an |the )?order|make (?:a |the )?purchase|place (?:a )?trade|real[- ]money|"
                     r"transfer money|issue (?:a )?refund|send (?:it |them )?to (?:customers|buyers|shops|owners)|change (?:the )?price|"
                     r"discount code|delete|password|api key|secret)\b", re.I)  # actions that stay Akhil's; words like "buy" in copy are fine


# ---------- 1 READ ----------

def load(path, default):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def money_summary(sales, now):
    """{today, d7, d30} per currency (smallest unit) + counts, refunds, per world; only state 'paid' counts as money."""
    out = {"today": {}, "d7": {}, "d30": {}, "n7": 0, "n30": 0, "refunds30": 0, "by_world30": {}, "unknown_amount": 0}
    for s in sales:
        try:
            at = dt.datetime.fromisoformat(str(s.get("at", "")).replace("Z", "+00:00"))
        except ValueError:
            continue
        age = (now - at).total_seconds() / 86400
        if age > 30 or age < -1:
            continue
        if s.get("state") != "paid":
            out["refunds30"] += 1
            continue
        cur, amt = s.get("currency") or "INR", s.get("amount")
        if not isinstance(amt, int):
            out["unknown_amount"] += 1
            amt = 0
        out["n30"] += 1
        out["by_world30"][s.get("world", "?")] = out["by_world30"].get(s.get("world", "?"), 0) + 1
        out["d30"][cur] = out["d30"].get(cur, 0) + amt
        if age <= 7:
            out["n7"] += 1
            out["d7"][cur] = out["d7"].get(cur, 0) + amt
        if at.astimezone(IST).date() == now.astimezone(IST).date():
            out["today"][cur] = out["today"].get(cur, 0) + amt
    return out


def fmt_money(per_cur):
    if not per_cur:
        return "₹0"
    parts = [f"₹{v / 100:,.0f}" if c == "INR" else f"${v / 100:,.2f}" if c == "USD" else f"{v / 100:,.2f} {c}" for c, v in sorted(per_cur.items())]
    return " + ".join(parts)


def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={"User-Agent": "kalpa-ceo-autopilot"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read(400_000).decode("utf-8", "replace")


def page_state(stream, get=http_get):
    """'open' (the buy page takes money), 'closed' (it shows the closed line), 'none' (no buy page), 'unknown' (could not tell)."""
    url = stream.get("buy_url") or ""
    if not url:
        return "none"
    try:
        code, body = get(url)
    except Exception as e:  # noqa: BLE001  (page down = unknown, never a crash)
        return f"unknown ({type(e).__name__})"
    if code != 200:
        return f"unknown (HTTP {code})"
    marker = stream.get("closed_marker") or ""  # the pay page's own notice (id="off") also covers "This is not on sale yet."
    return "closed" if (marker and marker in body) or 'id="off"' in body else "open"


def queue_stats(root):
    out = {}
    for w in SELL_WORLDS + ["legal", "marketing"]:
        q = load(os.path.join(root, "00-hq/tasks", w + ".json"), [])
        out[w] = {s: sum(1 for t in q if t.get("status") == s) for s in ("todo", "review", "rejected", "done")}
    return out


def marketing_state(root):
    q = load(os.path.join(root, "00-hq/tasks/marketing.json"), [])
    camps = {}
    for t in q:
        cid = t.get("campaign")
        if not cid or cid.endswith("-old"):
            continue
        c = camps.setdefault(cid, {"stages": 0, "packs_waiting_legal": 0, "stopped": False, "last": ""})
        c["stages"] += 1
        if t.get("stage") == "pack" and t.get("status") == "review":
            c["packs_waiting_legal"] += 1
        if t.get("stage") == "stopped" or t.get("status") == "rejected":
            c["stopped"] = True
        c["last"] = max(c["last"], t.get("updated", ""))
    box = load(os.path.join(root, "00-hq/knowledge/marketing/outbox.json"), {})
    posts = box.get("posts", []) if isinstance(box, dict) else []
    return {"campaigns": camps, "outbox_posts": len(posts)}


def deals_posted(root, now, days=7):
    st = load(os.path.join(root, "05-deals/site/src/bot/state.json"), {})
    n = 0
    for p in st.get("posted", []):
        try:
            if (now - dt.datetime.fromisoformat(p["at"])).days < days:
                n += 1
        except (KeyError, ValueError, TypeError):
            pass
    return n


def red_workflows(token, now, call=None):
    """Workflows whose latest run on main in the last 24 h failed (a later green run clears it)."""
    if not token:
        return None
    since = (now - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
    url = f"https://api.github.com/repos/{REPO}/actions/runs?branch=main&per_page=100&created=%3E%3D{since}"
    try:
        if call:
            data = call(url)
        else:
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                                                       "User-Agent": "kalpa-ceo-autopilot"})
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.load(r)
    except Exception as e:  # noqa: BLE001
        print(f"github runs not read: {type(e).__name__}", file=sys.stderr)
        return None
    latest = {}
    for r in sorted(data.get("workflow_runs", []), key=lambda r: r.get("created_at", "")):
        if r.get("status") == "completed":
            latest[r.get("name", "?")] = r.get("conclusion")
    return sorted(n for n, c in latest.items() if c == "failure")


# ---------- 2 DECIDE ----------

def menu(root):
    """The agents the CEO may give work to: every (world, owner, playbook, kind) that a recurring recipe already uses."""
    rec = load(os.path.join(root, "00-hq/agents/recurring.json"), {}).get("recipes", [])
    seen, out = set(), []
    for r in rec:
        if r.get("world") not in SELL_WORLDS or not r.get("playbook"):
            continue
        key = (r["world"], r["owner"], r["playbook"], r.get("kind"))
        if key in seen:
            continue
        seen.add(key)
        out.append({"n": len(out) + 1, "world": r["world"], "owner": r["owner"], "playbook": r["playbook"], "kind": r.get("kind"),
                    "example": r.get("title", "")[:90]})
    return out


def facts_text(f):
    lines = [f"Date: {f['date']} (IST). Goal: the next real sale, then more sales. Drafts only; Akhil approves anything public or paid."]
    m = f["money"]
    lines.append(f"Money in the last 30 days: {fmt_money(m['d30'])} from {m['n30']} sales (7 days: {fmt_money(m['d7'])}, {m['n7']} sales); "
                 f"refunds 30 days: {m['refunds30']}.")
    for s in f["streams"]:
        lines.append(f"Stream {s['id']} ({s['world']}, {s['name']}): buy page {s['page']}; gates: {'; '.join(s['gates']) or 'none'}.")
    mk = f["marketing"]
    for cid, c in mk["campaigns"].items():
        lines.append(f"Marketing campaign {cid}: {c['stages']} stages done, packs waiting for legal {c['packs_waiting_legal']}"
                     f"{', STOPPED' if c['stopped'] else ''}.")
    lines.append(f"Posts cleared for Akhil's Post/Skip card: {mk['outbox_posts']}. Deals posted to the channel in 7 days: {f['deals7']}.")
    lines.append("Open agent work: " + ", ".join(f"{w} {q['todo']} todo/{q['review']} review" for w, q in f["queues"].items()) + ".")
    if f.get("red"):
        lines.append("Red workflows on main (24 h): " + ", ".join(f["red"]) + ".")
    return "\n".join(lines)


PROMPT = """You are the CEO of Kalpa Labs, a tiny Indian company run by AI agents on free models. The only goal is real revenue.
Below are today's facts and a numbered MENU of agents you may give work to. Pick at most {n} tasks for today that most raise
the chance of the next real sale (for example: fix what stops a visitor buying on a buy page that is open, write a sharper
offer or FAQ for a product that can be bought, prepare outreach drafts for a stream that sells through people).
Rules: each task is one draft an agent can write from the repository files alone in one sitting (no web, no live data);
nothing is published, sent, priced, paid, deployed or merged by the agent; Akhil approves public or paid things. Do not pick
work for a stream whose buy page is closed unless the task removes the reason it is closed. Never invent sales or numbers.

FACTS
{facts}

MENU (n: world / owner / playbook / example of a past task)
{menu}

FILES that exist (use only these, or other real paths you are sure of, in "read")
{files}

Answer with JSON only: {{"why": "<one sentence on today's priority>", "tasks": [{{"menu": <n>, "title": "<short title>",
"details": "<2-4 sentences: what to write and how to check it>", "read": ["<up to 4 repo file paths the agent must read>"]}}]}}"""


def parse_pick(text):
    m = re.search(r"\{[\s\S]*\}", text or "")
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except ValueError:
        return None


def valid_tasks(pick, menu_rows, root, queues):
    """Code checks on the model's picks: menu row exists, world has room, no blocked actions, files exist."""
    by_n = {r["n"]: r for r in menu_rows}
    out, used = [], set()
    if not isinstance(pick, dict) or not isinstance(pick.get("tasks"), list):
        print("  CEO pick rejected: the answer had no JSON task list", file=sys.stderr)
        return out
    for t in pick["tasks"][:MAX_NEW]:
        if not isinstance(t, dict):
            continue
        try:
            row = by_n.get(int(t.get("menu")))   # models often answer "3" instead of 3
        except (TypeError, ValueError):
            row = None
        title, details = str(t.get("title", "")).strip()[:120], str(t.get("details", "")).strip()[:900]
        why_not = ("not a menu number" if not row else "no title or details" if not title or not details
                   else "asks for an action that stays Akhil's" if BLOCKED.search(title + " " + details)
                   else "that world's queue is full" if queues.get(row["world"], {}).get("todo", 0) >= MAX_OPEN
                   else "same agent twice" if (row["world"], row["owner"]) in used else "")
        reads = [p.strip().strip("`") for p in t.get("read", []) if isinstance(p, str)]
        reads = [p for p in reads if ".." not in p and not p.startswith("/") and os.path.isfile(os.path.join(root, p.split("#L")[0]))][:4]
        if not why_not and not reads:
            why_not = "none of its files exist in the repo"
        if why_not:
            print(f"  CEO pick rejected ({why_not}): {title[:60]}", file=sys.stderr)
            continue
        used.add((row["world"], row["owner"]))
        out.append({**row, "title": title, "details": details, "read": reads})
    return out


PREFER = ["sales-offer-lead-gen-strategist", "marketing-growth-hacker", "marketing-content-creator"]


def rule_tasks(facts, menu_rows, root, queues):
    """No model answered: each stream that can earn today (open buy page, or a free channel like the deals posts) and has no
    sale in 30 days gets one 'why no sale yet' review by that world's best sales agent."""
    out = []
    for s in facts["streams"]:
        earns = s["page"] == "open" or (s["page"] == "none" and s.get("convert") == "free")
        if not earns or facts["money"]["by_world30"].get(s["world"], 0):
            continue
        rows = [r for r in menu_rows if r["world"] == s["world"] and r["playbook"] in PREFER]
        row = min(rows, key=lambda r: PREFER.index(r["playbook"]), default=None)
        if not row or queues.get(row["world"], {}).get("todo", 0) >= MAX_OPEN:
            continue
        reads = [p for p in (f"{s['folder']}/README.md", "00-hq/MONEY-LOOP.md") if os.path.isfile(os.path.join(root, p))]
        if not reads:
            continue
        out.append({**row, "title": f"Why no sale yet: {s['name']}",
                    "details": "List the 5 most likely reasons a visitor sees this offer and does not buy, each with the exact words to "
                               "change and why, grounded only in the files. Mark anything you cannot see in the files as UNVERIFIED.",
                    "read": reads})
    return out[:MAX_NEW]


def known_files(root, per_world=6):
    """Docs the agents can read for money work: up to 6 per sellable world (README, PLAN, then docs/), plus the money map."""
    import glob
    out = ["00-hq/MONEY-LOOP.md", "00-hq/status/money-loop.json"]
    for d in WORLD_DIRS.values():
        if d == "00-hq":
            continue
        cands = [f"{d}/README.md", f"{d}/PLAN.md"] + sorted(os.path.relpath(p, root) for p in glob.glob(os.path.join(root, d, "docs", "*.md")))
        out += [p for p in cands if os.path.isfile(os.path.join(root, p))][:per_world]
    return out


def decide(facts, menu_rows, root, queues, env, post=runner.http_post):
    msgs = [{"role": "user", "content": PROMPT.format(n=MAX_NEW, facts=facts_text(facts), files="\n".join(known_files(root)),
                                                       menu="\n".join(f"{r['n']}: {r['world']} / {r['owner']} / {r['playbook']} / {r['example']}"
                                                                      for r in menu_rows))}]
    text, model = runner.call(runner.ROUTES["reasoning"], msgs, env, post) if any(env.get(k) for k in (runner.OR, runner.GQ, runner.GM)) else (None, None)
    pick = parse_pick(text)
    print(f"  CEO model: {model or 'none answered'}; {len((pick or {}).get('tasks') or []) if isinstance(pick, dict) else 0} picks", file=sys.stderr)
    tasks = valid_tasks(pick, menu_rows, root, queues)
    if tasks:
        return tasks, model, (pick or {}).get("why", "")[:240]
    return rule_tasks(facts, menu_rows, root, queues), None, "rules (no model answer passed the checks)"


# ---------- 3 ASSIGN ----------

def assign(tasks, root, day):
    added = []
    for i, t in enumerate(tasks, 1):
        path = os.path.join(root, "00-hq/tasks", t["world"] + ".json")
        q = load(path, [])
        tid = f"CEO-{t['world']}-{day:%Y%m%d}-{i}"
        if any(x.get("id") == tid for x in q):
            continue
        task = {"id": tid, "world": t["world"], "priority": "P1", "owner": t["owner"], "playbook": t["playbook"],
                "title": t["title"], "details": t["details"] + " (Assigned by the daily CEO job; a draft for review, nothing is published.)",
                "status": "todo", "read": t["read"], "created": f"{day:%Y-%m-%d}T00:00:00Z", "from": "ceo-autopilot"}
        if t.get("kind"):
            task["kind"] = t["kind"]
        q.append(task)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(q, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        added.append(tid)
    return added


# ---------- 4 REPORT ----------

def note(f, tasks, why, model):
    m = f["money"]
    d = dt.date.fromisoformat(f["date"])
    lines = [f"💰 Kalpa money · {d:%a %d %b}",
             f"Sales: today {fmt_money(m['today'])} · 7 days {fmt_money(m['d7'])} ({m['n7']}) · 30 days {fmt_money(m['d30'])} ({m['n30']})"
             + (f" · {m['refunds30']} refunded" if m["refunds30"] else "")]
    if not f["sales_ok"]:
        lines.append("⚠️ Sales records could not be read today, so the numbers above may be low.")
    open_s = [s["name"] for s in f["streams"] if s["page"] == "open" or (s["page"] == "none" and s.get("convert") == "free")]
    shut = [s for s in f["streams"] if s["page"] == "closed"]
    lines.append("🟢 Taking money: " + (", ".join(open_s) if open_s else "none") + f" · deals channel: {f['deals7']} posts in 7 days")
    for s in shut:
        lines.append(f"🔴 {s['name']}: closed · {s['gates'][0] if s['gates'] else 'reason unknown'}")
    unk = [s["name"] for s in f["streams"] if s["page"].startswith("unknown")]
    if unk:
        lines.append("⚪ Buy page not checked: " + ", ".join(unk))
    mk = f["marketing"]
    waiting = sum(c["packs_waiting_legal"] for c in mk["campaigns"].values())
    lines.append(f"📣 Marketing: {len(mk['campaigns'])} campaigns · {waiting} packs at legal · {mk['outbox_posts']} posts ready for your Post/Skip")
    if f.get("red"):
        lines.append("🛠 Red jobs: " + ", ".join(f["red"][:5]))
    if tasks:
        lines.append(f"🧭 Today's CEO picks ({model or 'rules'}): " + "; ".join(f"{t['world']} {t['owner']}: {t['title']}" for t in tasks))
        if why:
            lines.append(f"Why: {why}")
    else:
        lines.append("🧭 No new tasks today: the queues are full or nothing passed the checks.")
    if mk["outbox_posts"]:
        lines.append(f"👉 Your part: tap Post or Skip on {mk['outbox_posts']} post{'s' if mk['outbox_posts'] != 1 else ''} in the marketing bot.")
    lines.append("Runs on free tools; no Claude needed.")
    return "\n".join(lines)


def send(text, env, dry):
    tok, chat = env.get("TELEGRAM_BOT_TOKEN", ""), env.get("CEO_CHAT_ID", "1905524851")
    if dry or not tok:
        print(text + ("\n(dry run)" if dry else "\n(not sent: TELEGRAM_BOT_TOKEN not set)"))
        return True
    if not chat or chat.startswith("-"):  # never a group or the public deals channel
        print("refusing to send: CEO_CHAT_ID is not a private chat", file=sys.stderr)
        return False
    data = json.dumps({"chat_id": chat, "text": text, "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status == 200
    except Exception as e:  # noqa: BLE001
        print(f"telegram send failed: {type(e).__name__}", file=sys.stderr)  # never print the token
        return False


def write_logs(root, f, tasks, added, why, model, text):
    os.makedirs(os.path.join(root, "00-hq/log/ceo"), exist_ok=True)
    with open(os.path.join(root, f"00-hq/log/ceo/{f['date']}.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# CEO autopilot · {f['date']}\n\n```\n{text}\n```\n\n## Facts the CEO read\n\n{facts_text(f)}\n\n## Assigned\n\n")
        fh.write("\n".join(f"- `{a}` {t['world']} · {t['owner']} ({t['playbook']}): {t['title']}" for a, t in zip(added, tasks)) or "- nothing")
        fh.write(f"\n\nModel: {model or 'rules'}. Why: {why}\n")
    status = {"date": f["date"], "money": f["money"], "sales_ok": f["sales_ok"],
              "streams": [{k: s[k] for k in ("id", "world", "name", "page")} for s in f["streams"]],
              "deals_posted_7d": f["deals7"], "assigned": added, "model": model}
    with open(os.path.join(root, "00-hq/status/money.json"), "w", encoding="utf-8") as fh:
        json.dump(status, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


WORLD_DIRS = {"b1": "01-botbhai", "b2": "02-jobcard", "b3": "03-kits", "b4": "04-extensions", "b5": "05-deals", "b6": "06-finops",
              "b8": "08-microapps", "hq": "00-hq"}


def gather(root, sales_doc, now, env, offline=False, get=http_get, gh_call=None):
    loop = load(os.path.join(root, "00-hq/status/money-loop.json"), {"streams": []})
    streams = [{"id": s["id"], "world": s["world"], "name": s["name"], "gates": s.get("gates", []),
                "folder": WORLD_DIRS.get(s["world"], "00-hq"), "convert": s.get("steps", {}).get("convert", {}).get("auto", ""),
                "page": "unknown (offline)" if offline and s.get("buy_url") else page_state(s, get)} for s in loop["streams"]]
    return {"date": f"{now.astimezone(IST):%Y-%m-%d}", "money": money_summary(sales_doc.get("sales", []), now),
            "sales_ok": bool(sales_doc.get("ok")), "streams": streams, "queues": queue_stats(root),
            "marketing": marketing_state(root), "deals7": deals_posted(root, now),
            "red": None if offline else red_workflows(env.get("GITHUB_TOKEN", ""), now, gh_call)}


def apply(picks, root=ROOT):
    """Write a saved decision into the queues and logs. Safe to repeat (task ids are per day), so the workflow can reset to the
    newest main and apply again when another job pushed first."""
    f, tasks = picks["facts"], picks["tasks"]
    added = assign(tasks, root, dt.date.fromisoformat(f["date"]))
    write_logs(root, f, tasks, added, picks["why"], picks["model"], picks["text"])
    return added


def main(argv=None, env=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--sales", default="")
    ap.add_argument("--date", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--decide-to", default="", help="decide and send the note; save the picks here instead of writing queues")
    ap.add_argument("--apply", default="", help="write saved picks into the queues and logs (no model, nothing sent)")
    a = ap.parse_args(argv)
    env = dict(os.environ if env is None else env)
    if a.apply:
        added = apply(json.load(open(a.apply, encoding="utf-8")))
        print(f"ceo-autopilot: {len(added)} assigned ({', '.join(added) or 'none new'})")
        return 0
    now = dt.datetime.now(dt.timezone.utc)
    if a.date:
        now = dt.datetime.combine(dt.date.fromisoformat(a.date), dt.time(4, 0), dt.timezone.utc)
    sales_doc = load(a.sales, {"ok": False, "sales": []}) if a.sales else {"ok": False, "sales": []}
    f = gather(ROOT, sales_doc, now, env, offline=a.offline)
    rows = menu(ROOT)
    runner.load_usage("ceo")  # counts what every world's agents used today, so the CEO never takes a capped model
    tasks, model, why = decide(f, rows, ROOT, f["queues"], {} if a.offline else env)
    text = note(f, tasks, why, model)
    picks = {"facts": f, "tasks": tasks, "model": model, "why": why, "text": text}
    if a.decide_to:
        with open(a.decide_to, "w", encoding="utf-8") as fh:
            json.dump(picks, fh, ensure_ascii=False)
    elif not a.dry_run:
        apply(picks)
    ok = send(text, env, a.dry_run)
    print(f"ceo-autopilot: {len(tasks)} picked by {model or 'rules'}, sales read {'ok' if f['sales_ok'] else 'NOT ok'}, "
          f"note {'sent' if ok else 'NOT sent'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
