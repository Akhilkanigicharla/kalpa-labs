#!/usr/bin/env python3
"""Kalpa sales desk (23 Dec 2026): Sellbird's idea on free models, inside Kalpa's limits.

Akhil, 23 Dec 2026: "use this concept Sellbird and enhance our marketing team or sales team". Sellbird (AGPL, needs a
paid Claude or ChatGPT plan) finds businesses, reads their sites, writes and sends cold email. This desk keeps the useful
parts and none of its code: it takes the organisations Kalpa Leads already found on their own websites, keeps only those
we may write to (rules below), scores them, writes ONE personal email each with the free models from facts on their own
site, checks it in code, and puts it on a card in Akhil's private Telegram chat with the full text and address. Nothing
sends by itself: the card's "Open in Gmail" button opens his Gmail with the email filled in and he presses Send.
His taps (sent / skip / replied / stop) come back through the marketing autopilot (sd: buttons, taps.py) and drive one
follow-up after `follow_up_business_days`, then the deal closes. A daily count goes to Telegram and the job summary.

Who may get a first email (config.json "regions"): people who opted in and partners, anywhere; otherwise only a role
mailbox (info@, hello@ ...) on the organisation's own domain in India, or the US with a business postal address
(CAN-SPAM). Never personal or webmail addresses cold, never EU/UK cold (GDPR, PECR), never anyone on suppress.json.
Every email names the real sender and carries an opt-out line. No bought lists, no scraping beyond Kalpa Leads' rules,
no bulk: at most `per_day` new emails, one per domain, and a near-duplicate check against the last 30 days.
The pipeline is kept only encrypted (box.sh, secret SALES_KEY): this repo and its downloads are public. suppress.json and taps.json hold only keyed hashes.
Run: python3 desk.py run --leads 'leads/*.csv' --state state.json [--dry-run] [--now ISO] | report --state state.json
"""
import argparse, csv, glob, json, os, re, sys, urllib.request
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
PRODUCTS = os.path.join(ROOT, "00-hq", "marketing", "autopilot", "products.json")
IST = timezone(timedelta(hours=5, minutes=30))
TG = "https://api.telegram.org/bot{tok}/{method}"
sys.path.insert(0, HERE)
from rules import EMAIL, key_mark, ohash, stop_marks, host, region, mailbox, may_write, footer, lint  # noqa: E402,F401  (rules.py: no model)
from cards import card  # noqa: E402


def lid(email):  # short id on cards and taps: no address leaves the pipeline
    return ohash(email)[:16]


def offer_for(world, now, cfg=CFG, path=PRODUCTS):
    """The world's offer only while its product passes the production-grade check (pass not older than 30 days)."""
    off = cfg["offers"].get(world)
    if not off:
        return None
    p = json.load(open(path, encoding="utf-8"))["products"].get(off["product"]) or {}
    at = p.get("checked_at")
    if p.get("grade") != "pass" or not at or now - datetime.fromisoformat(at) > timedelta(days=30):
        return None
    return {**off, "name": p.get("name", ""), "link": p.get("link") or cfg["sender"]["site"]}


def score(lead, cfg=CFG):
    try:
        s = float(lead.get("score") or 0)
    except ValueError:
        s = 0.0
    email = (lead.get("email") or "").split(";")[0].strip()
    s += 2 if EMAIL.match(email) and mailbox(email, cfg) == "role" else 0
    s += 2 if (lead.get("ai_summary") or "").strip() else 0
    s += 3 if (lead.get("basis") or "").lower() in ("optin", "partner") else 0
    return s


def pick(leads, pipe, suppressed, postal, now, cfg=CFG):
    """Today's leads to write to, best first, plus why each other lead was left out."""
    rested = lambda r: r["stage"] == "skipped" and now - datetime.fromisoformat(r["at"]) > timedelta(days=cfg["skip_cooldown_days"])
    out, why, domains = [], {}, {r.get("domain") for r in pipe.values() if not rested(r)}
    for lead in sorted(leads, key=lambda x: -score(x, cfg)):
        ok, reason = may_write(lead, postal, suppressed, cfg)
        email = (lead.get("email") or "").split(";")[0].strip()
        rec = pipe.get(lid(email)) if ok else None
        if ok and rec and not rested(rec):
            ok, reason = False, "already in the pipeline"
        elif ok and (reason not in ("optin", "partner") and score(lead, cfg) < cfg["min_score"] or lead.get("status") == "skip"):
            ok, reason = False, "score too low (no fit signal on their site)"
        elif ok and not offer_for(lead.get("world", ""), now, cfg):
            ok, reason = False, "nothing for this world has passed the production-grade check"
        elif ok and (email.split("@")[1] in domains or len(out) >= cfg["per_day"]):
            ok, reason = False, "per-domain or daily limit"
        if ok:
            out.append({**lead, "email": email})
            domains.add(email.split("@")[1])
        else:
            why[reason] = why.get(reason, 0) + 1
    return out, why


def messages(lead, offer):
    facts = "; ".join(x for x in (lead.get("ai_summary"), lead.get("why"), lead.get("category")) if x)[:900]
    return [{"role": "system", "content": (
        "You write one short, polite first email from Akhil at Kalpa Labs to one organisation. Plain words, first person, "
        "no hype, no numbers, no prices, no claims about results, no links (one is added later). Mention one specific "
        "thing from the facts about them so it could only be sent to them. One clear question at the end. "
        "Reply exactly as:\nSubject: <at most 7 words>\n\n<body, at most 90 words, start with 'Hi <their name> team,'>")},
        {"role": "user", "content": f"Organisation: {lead.get('name')}\nFacts from their own website: {facts}\n"
                                    f"What we offer: {offer['name']}, {offer['link']}\nOur question: {offer['ask']}"}]


def draft(lead, offer, ask):
    """(subject, body, writer). Free models first; a plain template if none answers or the reply has no subject line."""
    try:
        text = ask(messages(lead, offer)) or ""
    except Exception:  # noqa: BLE001  a model outage never stops the desk; the template takes over
        text = ""
    m = re.match(r"\s*Subject:\s*(.+?)\n\s*\n(.+)", text, re.S)
    if m:
        return m.group(1).strip()[:80], m.group(2).strip(), "model"
    name = (lead.get("name") or "there").strip()
    return (f"A free study tracker for {name}"[:80],
            f"Hi {name} team,\n\nI'm writing from Kalpa Labs. "  # no "I saw that ...": no model read their site for this one
            f"We made {offer['name'].lower()} that students can use in Telugu, English or Hindi. {offer['ask'][0].upper()}"
            f"{offer['ask'][1:]}", "template")


def business_days(a, b):
    d, n = a.astimezone(IST).date(), 0
    while d < b.astimezone(IST).date():
        d += timedelta(days=1)
        n += d.weekday() < 5
    return n


STAGE_FOR = {"s": "sent", "k": "skipped", "f": "followed_up", "r": "replied", "o": "stopped"}


def apply_taps(pipe, taps, suppress, mark):
    """Akhil's taps since `mark` move each deal on. 'Stop' also adds the address to the opt-out list."""
    for t in sorted((t for t in taps if t["at"] > mark), key=lambda t: t["at"]):
        rec = pipe.get(t["id"])
        if rec and t["a"] in STAGE_FOR:
            rec["stage"], rec["at"] = STAGE_FOR[t["a"]], t["at"]
            if t["a"] in "sf":
                rec["touches"] = rec.get("touches", 0) + 1
                rec["sent_at"] = t["at"]
        if t["a"] == "o":  # always kept, even when the deal itself is gone from the pipeline
            suppress.extend(sorted(({t["id"]} | (stop_marks(rec["email"]) if rec else set())) - set(suppress)))
        mark = max(mark, t["at"])
    return mark


def follow_ups(pipe, now, sender, cfg=CFG, suppressed=()):
    """Deals that need a follow-up card now, and deals to close (no reply after the last touch)."""
    due = []
    for rec in pipe.values():
        if rec["stage"] in ("card", "sent", "follow_card") and stop_marks(rec["email"]) & set(suppressed):  # their organisation said stop elsewhere
            rec["stage"], rec["at"] = "stopped", now.isoformat()
        elif rec["stage"] == "sent" and rec.get("touches", 0) < cfg["max_touches"] and \
                business_days(datetime.fromisoformat(rec["sent_at"]), now) >= cfg["follow_up_business_days"]:
            rec["subject"] = ("Following up: " + rec["subject"])[:80]  # a new email, so never a fake "Re:"
            rec["body"] = (f"Hi {rec['name']} team,\n\nI wrote to you a few days ago and wanted to check "
                           f"that my email reached the right person. If someone else looks after this, I'd be glad to "
                           f"write to them instead.\n\n" + footer(sender, rec["region"], cfg))
            rec["stage"], rec["at"] = "follow_card", now.isoformat()
            due.append(rec)
        elif rec["stage"] in ("followed_up", "sent") and rec.get("touches", 0) >= cfg["max_touches"] and \
                now - datetime.fromisoformat(rec["sent_at"]) > timedelta(days=cfg["close_after_days"]):
            rec["stage"], rec["at"] = "closed_no_reply", now.isoformat()
        elif rec["stage"] in ("card", "follow_card") and now - datetime.fromisoformat(rec["at"]) > timedelta(days=7):
            rec["stage"], rec["at"] = ("skipped" if rec["stage"] == "card" else "closed_no_reply"), now.isoformat()
    return due


def counts(pipe):
    out = {}
    for rec in pipe.values():
        out[rec["stage"]] = out.get(rec["stage"], 0) + 1
    return out


def report_text(pipe, why=None):
    c = counts(pipe)
    order = ["card", "sent", "follow_card", "followed_up", "replied", "stopped", "skipped", "closed_no_reply"]
    line = " · ".join(f"{k.replace('_', ' ')} {c[k]}" for k in order if c.get(k)) or "empty"
    left = "; ".join(f"{v} {k}" for k, v in sorted((why or {}).items(), key=lambda x: -x[1])[:4])
    return f"Sales desk pipeline: {line}" + (f"\nLeft out today: {left}" if left else "")


def telegram(method, env, **params):
    tok = env.get("MARKETING_BOT_TOKEN") or env.get("TELEGRAM_BOT_TOKEN")
    req = urllib.request.Request(TG.format(tok=tok, method=method), data=json.dumps(params).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("result")


def deliver(send, env, **params):
    """Sends to Akhil's private chat. False when Telegram is down: the run goes on, so what it knows is still saved."""
    try:
        send("sendMessage", env, chat_id=env["CEO_CHAT_ID"], **params)
        return True
    except OSError as e:
        print(f"Telegram message not delivered: {type(e).__name__}")
        return False


def free_models(msgs):
    sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents"))
    import runner  # noqa: PLC0415  the agents' free model chain and daily caps (Groq, OpenRouter free, Gemini)
    return runner.call(runner.MODELS, msgs, os.environ, runner.http_post)[0]


def blocked(a, env, sup_doc):
    """Why the desk must not run today, or None. Each of these would write twice to someone, or to someone who said stop."""
    key = env.get("SALES_KEY", "")
    if not a.dry_run and not env.get("CEO_CHAT_ID"):
        return "no CEO_CHAT_ID, so nobody could see the cards"
    if len(key) < 24:
        return "no SALES_KEY secret (24 characters or more)"
    if sup_doc.get("key") and sup_doc["key"] != key_mark(key):
        return "the opt-out list was made with a different SALES_KEY, so it can't be read"
    last = json.load(open(a.counts, encoding="utf-8")) if os.path.exists(a.counts) else {}
    st = json.load(open(a.state, encoding="utf-8")) if os.path.exists(a.state) else {}
    if last.get("counts") and st.get("at") != last.get("at"):
        return "the pipeline is missing or older than the last count, so we can't tell who was already written to"
    return None


def run(a, env, ask=free_models, send=telegram):
    stop = blocked(a, env, json.load(open(a.suppress, encoding="utf-8")))
    if stop:
        summary = f"Sales desk stopped, nobody is written to: {stop}."
        print(summary)
        if env.get("CEO_CHAT_ID") and not a.dry_run:
            deliver(send, env, text=summary)
        return {"cards": 0, "why": {"stopped": 1}, "summary": summary}
    os.environ["SALES_KEY"] = env["SALES_KEY"]
    now = datetime.fromisoformat(a.now) if a.now else datetime.now(timezone.utc)
    st = json.load(open(a.state, encoding="utf-8")) if os.path.exists(a.state) else {"leads": {}, "tap_mark": ""}
    sup_doc = {**json.load(open(a.suppress, encoding="utf-8")), "key": key_mark(env["SALES_KEY"])}
    sup_doc["hashes"] = sorted({*sup_doc["hashes"], *st.get("stops", [])})  # a stop also lives in the pipeline, if the last push failed
    taps = json.load(open(a.taps, encoding="utf-8"))["taps"]
    st["tap_mark"] = apply_taps(st["leads"], taps, sup_doc["hashes"], st.get("tap_mark", ""))
    sender = {"name": env.get("SALES_FROM_NAME", ""), "email": env.get("SALES_FROM_EMAIL", ""),
              "postal": env.get("SALES_POSTAL", "")}
    if not (sender["name"] and sender["email"]):
        print("No real sender set (SALES_FROM_NAME, SALES_FROM_EMAIL): no new drafts, follow-ups wait.")
        picked, why, due = [], {"no sender set": 1}, []
    else:
        leads = [r for f in sorted(glob.glob(a.leads)) for r in csv.DictReader(open(f, encoding="utf-8-sig"))]
        picked, why = pick(leads, st["leads"], set(sup_doc["hashes"]), sender["postal"], now, CFG)
        due = follow_ups(st["leads"], now, sender, suppressed=sup_doc["hashes"])
    recent = [r.get("text", "") for r in st["leads"].values() if r.get("made_at", "") >= (now - timedelta(days=30)).isoformat()]
    cards = [(rec, True) for rec in due]
    for lead in picked:
        offer = offer_for(lead["world"], now)
        subject, text, writer = draft(lead, offer, ask)
        probs = lint(subject, text, recent)  # their words only: the link and footer are ours and fixed
        body = f"{text.rstrip()}\n\n{offer['link']}\n\n{footer(sender, region(lead), CFG)}"
        if probs:
            why["draft failed checks: " + probs[0]] = why.get("draft failed checks: " + probs[0], 0) + 1
            continue
        _, basis = may_write(lead, sender["postal"], set(sup_doc["hashes"]))
        rec = {"id": lid(lead["email"]), "email": lead["email"], "domain": lead["email"].split("@")[1], "name": lead.get("name", ""),
               "world": lead.get("world", ""), "region": region(lead), "basis": basis, "subject": subject, "body": body, "text": text,
               "writer": writer, "stage": "card", "touches": 0, "made_at": now.isoformat(), "at": now.isoformat()}
        st["leads"][rec["id"]], recent = rec, recent + [text]
        cards.append((rec, False))
    for rec, follow in cards:
        text, markup = card(rec, follow, env.get("SALES_GMAIL_ACCOUNT", ""))
        if a.dry_run:  # only ever on our own machine: the workflow's log is public
            print(text, "\n", markup["inline_keyboard"][1], "\n────────")
        else:
            if not deliver(send, env, text=text, reply_markup=markup):  # Akhil never saw it: undo, so it comes again on the next run
                if follow:
                    rec["stage"], rec["subject"] = "sent", rec["subject"].replace("Following up: ", "", 1)
                else:
                    del st["leads"][rec["id"]]
    summary = report_text(st["leads"], why)
    print(summary)
    if not a.dry_run:
        json.dump({**st, "at": now.isoformat(), "stops": sup_doc["hashes"]}, open(a.state, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(sup_doc, open(a.suppress, "w", encoding="utf-8"), indent=1)
        json.dump({"at": now.isoformat(), "counts": counts(st["leads"]), "left_out": why},
                  open(a.counts, "w", encoding="utf-8"), indent=1)
        if env.get("CEO_CHAT_ID") and (cards or a.tell):
            deliver(send, env, text=summary)
    return {"cards": len(cards), "why": why, "summary": summary}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kalpa sales desk: drafts for Akhil's tap, never sends by itself")
    ap.add_argument("cmd", choices=["run", "report"])
    ap.add_argument("--leads", default=os.path.join(HERE, "leads", "*.csv"))
    ap.add_argument("--state", default=os.path.join(HERE, "state.json"))
    ap.add_argument("--suppress", default=os.path.join(HERE, "suppress.json"))
    ap.add_argument("--taps", default=os.path.join(HERE, "taps.json"))
    ap.add_argument("--counts", default=os.path.join(ROOT, "00-hq", "status", "sales-desk.json"))
    ap.add_argument("--now", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tell", action="store_true", help="send the daily count even with no new cards")
    a = ap.parse_args(argv)
    if a.cmd == "report":
        st = json.load(open(a.state, encoding="utf-8")) if os.path.exists(a.state) else {"leads": {}}
        print(report_text(st["leads"]))
        return 0
    run(a, os.environ)
    return 0


if __name__ == "__main__":
    sys.exit(main())
