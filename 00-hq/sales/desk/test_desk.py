#!/usr/bin/env python3
"""Offline tests for the sales desk (no network, no model). Run: python3 00-hq/sales/desk/test_desk.py"""
import csv, json, os, shutil, sys, tempfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk as D  # noqa: E402
import rules as R  # noqa: E402
import taps as T  # noqa: E402

n = 0
def check(c, name):
    global n
    assert c, name
    n += 1

NOW = datetime(2026, 12, 23, 9, 0, tzinfo=timezone.utc)
lead = lambda **k: {"world": "b3", "name": "Sri Academy", "website": "https://sriacademy.in", "email": "info@sriacademy.in",
                    "score": "61", "address": "Hyderabad, India", "ai_summary": "GATE and TGPSC coaching with weekend batches", **k}

# who may get a first email
check(R.may_write(lead(), "", set())[0], "India role mailbox on own domain: ok")
check(not R.may_write(lead(email="ravi@sriacademy.in"), "", set())[0], "a person's address cold: no")
check(not R.may_write(lead(email="sriacademy@gmail.com"), "", set())[0], "webmail cold: no")
check(R.may_write(lead(email="sriacademy@gmail.com", basis="optin"), "", set())[0], "webmail who opted in: ok")
check(not R.may_write(lead(email="info@other.in"), "", set())[0], "address on another domain: no")
check(not R.may_write(lead(website="https://acad.de", email="info@acad.de", address="Berlin"), "", set())[0], "EU cold: no")
check(not R.may_write(lead(website="https://acad.co.uk", email="info@acad.co.uk", address="London"), "", set())[0], "UK cold: no")
check(R.may_write(lead(website="https://acad.de", email="info@acad.de", basis="partner"), "", set())[0], "EU partner: ok")
us = lead(website="https://prep.us", email="hello@prep.us", address="Austin, USA")
check(not R.may_write(us, "", set())[0] and "CAN-SPAM" in R.may_write(us, "", set())[1], "US without postal: no, says why")
check(R.may_write(us, "PO Box 1, Austin TX", set())[0], "US with a business postal address: ok")
check(not R.may_write(lead(website="https://acad.com", email="info@acad.com", address=""), "", set())[0], "unknown country: no")
osm = lead(website="https://sriacademy.com", email="info@sriacademy.com", address="Ameerpet", source="OpenStreetMap node/1 (ODbL)")
check(not R.may_write(osm, "", set())[0] and R.may_write(osm, "", set(), R.CFG, "IN")[0], "map lead takes the searched city's country")
check(not R.may_write({**osm, "source": "seed list (b4.txt)"}, "", set(), R.CFG, "IN")[0], "a seed-list .com stays unknown")
check(not R.may_write({**osm, "website": "https://acad.de", "email": "info@acad.de"}, "", set(), R.CFG, "IN")[0], "EU site never IN")
check(not R.may_write(lead(), "", {R.ohash("INFO@sriacademy.in")})[0], "opted out (any case): never again")

# offers only for products that passed the production-grade check
tmp = tempfile.mkdtemp()
prod = os.path.join(tmp, "products.json")
json.dump({"products": {"b3-tracker": {"grade": "pass", "checked_at": "2026-12-18T15:30:00+00:00", "name": "Free exam study tracker",
                                       "link": "https://kalpalabs.dpdns.org/kits/app/"}}}, open(prod, "w"))
check(D.offer_for("b3", NOW, path=prod)["link"].endswith("/kits/app/"), "passed product is offered")
check(D.offer_for("b3", NOW + timedelta(days=40), path=prod) is None, "a pass older than 30 days stops counting")
check(D.offer_for("b1", NOW, path=prod) is None, "a world with no offer gets nothing")
real = json.load(open(D.PRODUCTS))["products"]
check(all(real.get(o["product"]) for k, o in D.CFG["offers"].items() if not k.startswith("_")), "every offer names a real product")

# lint: no model involved
ok_body = "Hi Sri Academy team,\n\nI saw you run weekend GATE batches. Would your students find a free study tracker useful?"
check(R.lint("A study tracker for your GATE students", ok_body, []) == [], "a plain personal email passes")
check(any("banned" in p for p in R.lint("Act now", ok_body + " Guaranteed results!", [])), "spam words caught")
check(any("numbers" in p for p in R.lint("Tracker", ok_body + " Join 5000 students.", [])), "invented numbers caught")
check(not any("numbers" in p for p in R.lint("GATE 2027 tracker", ok_body, [])), "allowed years pass")
check(any("reply" in p for p in R.lint("Re: tracker", ok_body, [])), "fake Re: subject caught")
check(any("placeholder" in p for p in R.lint("Hi", "Hi {{name}} team", [])), "merge tag left in caught")
check(any("shouting" in p for p in R.lint("FREE TRACKER", ok_body, [])), "capitals caught")
check(not any("shouting" in p for p in R.lint("GATE and TGPSC", ok_body, [])), "exam acronyms are fine")
check(any("too close" in p for p in R.lint("x", ok_body, [ok_body.replace("Sri Academy", "Ravi Institute")])), "look-alike caught")
check(any("too long" in p for p in R.lint("x", "word " * 130, [])), "long email caught")

# drafts: model first, template when no model answers
offer = {"name": "Free exam study tracker", "link": "https://kalpalabs.dpdns.org/kits/app/", "ask": "would your students find it useful?"}
s, b, w = D.draft(lead(), offer, lambda m: "Subject: Tracker for weekend GATE batches\n\nHi Sri Academy team,\n\nI noticed...")
check(w == "model" and s.startswith("Tracker") and b.startswith("Hi Sri"), "model draft parsed")
check("GATE and TGPSC coaching" in D.messages(lead(), offer)[1]["content"] and "@" not in D.messages(lead(), offer)[1]["content"],
      "prompt uses their own site's facts and never the email address")
s, b, w = D.draft(lead(), offer, lambda m: (_ for _ in ()).throw(RuntimeError("quota")))
check(w == "template" and "Sri Academy" in b and R.lint(s, b, []) == [], "template fallback passes the checks")
sender = {"name": "Akhil", "email": "sales@example.test", "postal": "PO Box 1"}
f = R.footer(sender, "IN")
check("Akhil, Kalpa Labs" in f and "no thanks" in f and "PO Box" not in f, "real sender + opt-out, postal only for US")
check("PO Box 1" in R.footer(sender, "US") and "marketing email" in R.footer(sender, "US"), "US footer: postal address + ad notice")

# card: full text and address, Gmail compose link, only hashed id in buttons
rec = {"id": D.lid("info@sriacademy.in"), "email": "info@sriacademy.in", "name": "Sri Academy", "world": "b3", "region": "IN",
       "basis": "business role mailbox", "subject": "Hello", "body": "Hi team,\n\nTest & more"}
text, mk = D.card(rec)
url = mk["inline_keyboard"][0][0]["url"]
check("To: info@sriacademy.in" in text and "Hi team" in text and "Nothing is sent" in text, "card shows address and full text")
check(url.startswith("https://mail.google.com/mail/?view=cm") and "su=Hello" in url and "Test%20%26%20more" in url, "compose link")
check(all("@" not in b.get("callback_data", "") for b in mk["inline_keyboard"][1]), "no address in button data")
check(len(mk["inline_keyboard"][1][0]["callback_data"].encode()) <= 64, "Telegram callback_data limit")

# taps -> follow-up -> close; stop adds to the opt-out list
tp = os.path.join(tmp, "taps.json")
json.dump({"taps": []}, open(tp, "w"))
check(T.record("s", rec["id"], tp, NOW).startswith("Marked sent") and T.record("x", rec["id"], tp) == "Not a sales desk button"
      and T.record("s", "not-hex", tp) == "Not a sales desk button", "taps: only known actions and hashed ids")
pipe = {rec["id"]: {**rec, "stage": "card", "touches": 0, "at": NOW.isoformat(), "domain": "sriacademy.in"}}
sup = []
mark = D.apply_taps(pipe, json.load(open(tp))["taps"], sup, "")
check(pipe[rec["id"]]["stage"] == "sent" and pipe[rec["id"]]["touches"] == 1 and mark, "sent tap applied")
check(D.follow_ups(pipe, NOW + timedelta(days=3), sender) == [], "no follow-up before 4 business days")
due = D.follow_ups(pipe, NOW + timedelta(days=6), sender)  # Wed + 6 days = Tue: 4 business days
check(len(due) == 1 and due[0]["subject"].startswith("Following up") and "no thanks" in due[0]["body"], "one follow-up card")
D.apply_taps(pipe, [{"id": rec["id"], "a": "f", "at": (NOW + timedelta(days=6)).isoformat()}], sup, mark)
check(D.follow_ups(pipe, NOW + timedelta(days=10), sender) == [] and pipe[rec["id"]]["touches"] == 2, "never a third email")
D.follow_ups(pipe, NOW + timedelta(days=14), sender)
check(pipe[rec["id"]]["stage"] == "closed_no_reply", "closed after the last touch with no reply")
D.apply_taps(pipe, [{"id": rec["id"], "a": "o", "at": (NOW + timedelta(days=15)).isoformat()}], sup, "")
check(sup == [R.ohash("info@sriacademy.in")], "stop puts the hash on the opt-out list")
check(D.business_days(datetime(2026, 12, 25, 6, tzinfo=timezone.utc), datetime(2026, 12, 28, 6, tzinfo=timezone.utc)) == 1,
      "weekend days don't count")

# pick: limits, one per domain, cooldown
leads = [lead(name=f"A{i}", email=f"info@a{i}.in", website=f"https://a{i}.in") for i in range(8)] + [lead()] + \
        [lead(name="Dup", email="hello@sriacademy.in")]
picked, why = D.pick(leads, {}, set(), "", NOW)
check(len(picked) == D.CFG["per_day"] and len({p["email"].split("@")[1] for p in picked}) == len(picked), "daily cap, one per domain")
check(why.get("per-domain or daily limit"), "the rest are counted with a reason")
_, why = D.pick([lead(score="45"), lead(email="info@b.in", website="https://b.in", status="skip")], {}, set(), "", NOW)
check(why.get("score too low (no fit signal on their site)") == 2, "no fit signal or a skipped lead: left out")

# whole run, offline: leads CSV -> cards printed, state + counts saved, nothing sent without the chat id
d = tempfile.mkdtemp()
with open(os.path.join(d, "b3.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(lead().keys()))
    w.writeheader()
    w.writerows([lead(), lead(name="Ravi", email="ravi@ravi.in", website="https://ravi.in")])
shutil.copy(os.path.join(D.HERE, "suppress.json"), os.path.join(d, "suppress.json"))
json.dump({"taps": []}, open(os.path.join(d, "taps.json"), "w"))
args = SimpleNamespace(leads=os.path.join(d, "*.csv"), state=os.path.join(d, "state.json"), suppress=os.path.join(d, "suppress.json"),
                       taps=os.path.join(d, "taps.json"), counts=os.path.join(d, "counts.json"), now=NOW.isoformat(), dry_run=False, tell=False,
                       map_country="IN")
sent = []
env = {"SALES_FROM_NAME": "Akhil", "SALES_FROM_EMAIL": "sales@example.test"}
out = D.run(args, env, ask=lambda m: None, send=lambda *a, **k: sent.append(k))
st = json.load(open(args.state))
check(out["cards"] == 1 and len(st["leads"]) == 1 and not sent, "one card (the person's address is left out), nothing sent")
check(json.load(open(args.counts))["counts"] == {"card": 1} and "@" not in open(args.counts).read(), "counts file has no address")
out = D.run(args, {}, ask=lambda m: None, send=lambda *a, **k: sent.append(k))
check(out["cards"] == 0 and "no sender set" in out["why"], "no real sender: no drafts")
env["CEO_CHAT_ID"] = "1"
args.state = os.path.join(d, "state2.json")
D.run(args, env, ask=lambda m: None, send=lambda method, e, **k: sent.append(k))
check(len(sent) == 2 and sent[0]["reply_markup"]["inline_keyboard"][0][0]["url"].startswith("https://mail.google.com/"),
      "with the chat id: one card plus the daily count, to Akhil's chat only")
print(f"sales desk: {n} checks passed")
