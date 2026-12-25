#!/usr/bin/env python3
"""Offline tests for the sales desk (no network, no model). Run: python3 00-hq/sales/desk/test_desk.py"""
import contextlib, csv, io, json, os, shutil, sys, tempfile, urllib.request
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
check(not R.may_write(osm, "", set())[0] and R.may_write({**osm, "country": "IN"}, "", set())[0], "a .com needs a stated country")
check(not R.may_write({**osm, "country": "IN", "website": "https://acad.de", "email": "info@acad.de"}, "", set())[0], "EU site never IN")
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
check([b["callback_data"][:5] for b in T.left("sd:s:" + rec["id"])[0]] == ["sd:r:", "sd:o:"] and T.left("sd:k:" + rec["id"]) == []
      and T.left("ap:y:1") == [], "a sent card keeps They replied and Stop, so a no-thanks waits for nothing")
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
check(set(sup) == R.stop_marks("info@sriacademy.in"), "stop puts the address and the organisation on the opt-out list, as hashes")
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
                       taps=os.path.join(d, "taps.json"), counts=os.path.join(d, "counts.json"), now=NOW.isoformat(), dry_run=False, tell=False)
sent = []
env = {"CEO_CHAT_ID": "1", "SALES_FROM_NAME": "Akhil", "SALES_FROM_EMAIL": "sales@example.test", "SALES_KEY": "k" * 32}
out = D.run(args, env, ask=lambda m: None, send=lambda *a, **k: sent.append(k))
st = json.load(open(args.state))
check(out["cards"] == 1 and len(st["leads"]) == 1 and len(sent) == 2, "one card (the person's address is left out) and the count")
check(json.load(open(args.counts))["counts"] == {"card": 1} and "@" not in open(args.counts).read(), "counts file has no address")
out = D.run(args, {"SALES_KEY": "k" * 32, "CEO_CHAT_ID": "1"}, ask=lambda m: None, send=lambda *a, **k: sent.append(k))
check(out["cards"] == 0 and "no sender set" in out["why"], "no real sender: no drafts")
sent.clear()
args.state, args.counts = os.path.join(d, "state2.json"), os.path.join(d, "counts2.json")
D.run(args, env, ask=lambda m: None, send=lambda method, e, **k: sent.append(k))
check(len(sent) == 2 and sent[0]["reply_markup"]["inline_keyboard"][0][0]["url"].startswith("https://mail.google.com/"),
      "with the chat id: one card plus the daily count, to Akhil's chat only")
# A621, 24 Dec 2026: problems found by the review loop. Every check here failed on the version of 23 Dec.
check(R.region(lead(website="https://prep.com", address="Bloomington, Indiana, USA")) == "US", "Indiana is not India: US rules apply")
check(R.region(lead(website="https://x.in", country="GB")) == "UK" and R.region(lead(country="de")) == "EU"
      and R.region(lead(country="Brazil")) == "OTHER", "a country column is never ignored: GB is UK, DE is EU, unknown is OTHER")
check(not R.may_write(lead(email="hello@sriacademy.in"), "", R.stop_marks("info@sriacademy.in"))[0], "a stop covers the whole organisation")
check(R.may_write(lead(email="b@gmail.com", basis="optin"), "", R.stop_marks("a@gmail.com"))[0], "a webmail stop covers one person only")
check(R.region(lead(country="IN", website="https://acad.de")) == "EU" and R.region(lead(address="Austin, USA")) == "US", "signs that disagree: the strictest wins")
check(not R.may_write(lead(website="http://in", email="info@anyone.in"), "", set())[0], "a website that is only an ending matches nobody")
check(not R.may_write({**us, "basis": "optin"}, "", set())[0], "US mail needs the postal address even when they opted in")
rested = {rec["id"]: {**rec, "stage": "skipped", "domain": "sriacademy.in", "at": (NOW - timedelta(days=91)).isoformat()}}
check(len(D.pick([lead()], rested, set(), "", NOW)[0]) == 1, "a skipped organisation comes back after 90 days")
rested[rec["id"]]["at"] = (NOW - timedelta(days=80)).isoformat()
check(D.pick([lead()], rested, set(), "", NOW)[0] == [], "and not before")
check("I saw" not in D.draft(lead(ai_summary=""), offer, lambda m: None)[1], "the template claims nothing about their site")
lost = []
D.apply_taps({}, [{"id": D.lid("info@sriacademy.in"), "a": "o", "at": NOW.isoformat()}], lost, "")
check(not R.may_write(lead(), "", set(lost))[0], "a stop counts even when the deal is no longer in the pipeline")
os.environ["SALES_KEY"] = "k" * 32
keyed = R.ohash("info@sriacademy.in")
check(D.lid("info@sriacademy.in") == keyed[:16], "one id everywhere, made with the secret")
os.environ["SALES_KEY"] = "z" * 32
check(R.ohash("info@sriacademy.in") != keyed, "without the secret nobody can guess who is on the list")
del os.environ["SALES_KEY"]
check(any("link" in p for p in R.lint("x", "Hi team, see https://evil.example/a", [])) and
      any("link" in p for p in R.lint("x", "Hi team, see www.evil.example now", [])), "a link the model wrote stops the draft")
old = {"x": {**rec, "stage": "sent", "touches": 1, "sent_at": NOW.isoformat(), "at": NOW.isoformat()}}
check("last week" not in D.follow_ups(old, NOW + timedelta(days=6), sender)[0]["body"], "the follow-up makes no false claim about when")
two = {"x": {**rec, "id": "x", "email": "hello@sriacademy.in", "stage": "sent", "touches": 1, "sent_at": NOW.isoformat(), "at": NOW.isoformat()}}
check(D.follow_ups(two, NOW + timedelta(days=6), sender, suppressed=R.stop_marks("info@sriacademy.in")) == [] and two["x"]["stage"] == "stopped",
      "no follow-up to an organisation that said stop through another address")
a2 = SimpleNamespace(**{**vars(args), "suppress": os.path.join(d, "fresh.json")})
json.dump({"hashes": []}, open(a2.suppress, "w"))
json.dump({**json.load(open(a2.state)), "stops": ["f" * 64]}, open(a2.state, "w"))
D.run(a2, env, ask=lambda m: None, send=lambda *a, **k: None)
check("f" * 64 in json.load(open(a2.suppress))["hashes"], "a stop survives a failed push: the pipeline remembers it too")
for bad_env, bad_state, word in (({}, None, "SALES_KEY"), ({"SALES_KEY": "k" * 32}, "lost", "pipeline is missing"),
                               ({"SALES_KEY": "k" * 32}, "old", "older than the last count"), ({"SALES_KEY": "n" * 32}, None, "different SALES_KEY")):
    e = {"SALES_FROM_NAME": "Akhil", "SALES_FROM_EMAIL": "s@example.test", "CEO_CHAT_ID": "1", **bad_env}
    dd = tempfile.mkdtemp()
    a2 = SimpleNamespace(**{**vars(args), "state": os.path.join(dd, "s.json"), "counts": os.path.join(dd, "c.json"), "suppress": os.path.join(dd, "p.json")})
    json.dump({"hashes": [], "key": R.key_mark("k" * 32)}, open(a2.suppress, "w"))
    json.dump({"at": NOW.isoformat(), "counts": {"sent": 3} if bad_state else {}}, open(a2.counts, "w"))
    if bad_state == "old":
        json.dump({"leads": {}, "at": (NOW - timedelta(days=1)).isoformat()}, open(a2.state, "w"))
    got, before = [], open(a2.suppress).read()
    out = D.run(a2, e, ask=lambda m: None, send=lambda m, e_, **k: got.append(k["text"]))
    check(out["cards"] == 0 and word in out["summary"] and len(got) == 1 and open(a2.suppress).read() == before, "stops and says why: " + word)
check("no CEO_CHAT_ID" in D.run(args, {k: v for k, v in env.items() if k != "CEO_CHAT_ID"}, ask=None)["summary"], "no chat to show cards in: stops, so no address reaches the public log")
dd = tempfile.mkdtemp()
with open(os.path.join(dd, "b3.csv"), "w", newline="", encoding="utf-8-sig") as fh:  # exactly how Kalpa Leads writes its lists
    w = csv.DictWriter(fh, fieldnames=list(lead().keys()))
    w.writeheader()
    w.writerow(lead())
a2 = SimpleNamespace(**{**vars(args), "leads": os.path.join(dd, "*.csv"), "state": os.path.join(dd, "s.json"), "counts": os.path.join(dd, "c.json")})
check(D.run(a2, env, ask=lambda m: None, send=lambda *a, **k: None)["cards"] == 1, "a real Kalpa Leads list is understood")
a2 = SimpleNamespace(**{**vars(args), "state": os.path.join(dd, "s2.json"), "counts": os.path.join(dd, "c2.json")})
def broken(method, e_, **k):
    raise OSError("telegram down")
check(D.run(a2, {**env, "SALES_KEY": "k" * 32}, ask=lambda m: None, send=broken)["lost"] == 1, "a card that never reached Akhil turns the run red")
check(json.load(open(a2.state))["leads"] == {}, "a card that never reached Akhil is not in the pipeline; it comes again tomorrow")
# Round 2, 25 Dec 2026: found by Qwen4 35B on GitHub's own machine.
for want, k in (("EU", {"country": "in", "address": "Torstrasse 1, Berlin, Germany"}), ("EU", {"country": "Germany"}), ("EU", {"country": "US", "website": "https://a.de"}),
                ("UK", {"country": "US", "website": "https://a.co.uk"}), ("UK", {"country": "US", "address": "1 High St, Leeds, England"}),
                ("OTHER", {"country": "US", "website": "https://a.co.jp"}), ("US", {"country": "US", "website": "https://a.io", "address": ""}),
                ("IN", {"country": "", "website": "https://a.com"})):
    check(R.region(lead(**k)) == want, f"region {want}: {k}")
check(len(D.pick([lead(basis="optin", score="0", ai_summary="")], {}, set(), "", NOW)[0]) == 1, "someone who opted in needs no fit score")
check(all(R.lint("x", t, []) for t in ("Hi team, it is cheaper than the rest", "Hi team, it saves you twenty percent")), "a price or result claim in words stops the draft")
check("Look for a reply" in D.card(rec, True)[0] and "Look for a reply" not in D.card(rec)[0], "a follow-up card says to look for their answer first")
check("@" not in open(tp).read() and rec["id"] in open(tp).read(), "taps.json holds the hashed id and no address")
check(not R.may_write({**us, "basis": "partner"}, "", set())[0], "US partners need the postal address too")
check(D.CFG["per_day"] <= 5, "at most 5 a day")
log = io.StringIO()
with contextlib.redirect_stdout(log):
    D.run(SimpleNamespace(**{**vars(a2), "state": os.path.join(dd, "s3.json"), "leads": os.path.join(dd, "*.csv")}), env, ask=lambda m: None, send=lambda *a, **k: None)
check("@" not in log.getvalue() and "Sri Academy" not in log.getvalue(), "the public log shows no address and no name")
# Round 3
a3 = SimpleNamespace(**{**vars(a2), "state": os.path.join(dd, "s4.json"), "counts": os.path.join(dd, "c4.json"), "leads": os.path.join(dd, "*.csv")})
shout = lambda m: "Subject: Hello\n\nHi team, act now, the price is low"
check(D.run(a3, env, ask=shout, send=lambda *a, **k: None)["cards"] == 1 and list(json.load(open(a3.state))["leads"].values())[0]["writer"] == "template",
      "a model's draft that fails the checks is replaced by the template")
check(set(json.load(open(a3.suppress))["hashes"]) <= set(json.load(open(a3.state))["stops"]), "every stop is kept in the pipeline as well")
os.remove(a3.state), os.remove(a3.counts)
with open(os.path.join(dd, "b3.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(lead().keys()))
    w.writeheader()
    w.writerow(lead(name="WINNER ACADEMY"))
check(D.run(a3, env, ask=shout, send=lambda *a, **k: None)["cards"] == 0 and D.counts(json.load(open(a3.state))["leads"]) == {"skipped": 1},
      "a lead no draft can pass for rests 90 days and doesn't block the others")
check("too close" not in str(R.lint("x", "Hi team, short note", [])), "a first note is never a look-alike")
json.dump({**json.load(open(a3.state)), "at": "2099-01-01T00:00:00+00:00"}, open(a3.state, "w"))
check(D.blocked(a3, env, json.load(open(a3.suppress))) is None, "a pipeline newer than the last count is fine: only the push of the count failed")
os.remove(a3.state), os.remove(a3.counts)
check(D.run(a3, env, ask=lambda m: None, send=broken)["lost"] == 0, "nothing to deliver, nothing lost")
real, urllib.request.urlopen = urllib.request.urlopen, lambda *a, **k: contextlib.closing(io.BytesIO(b'{"ok": false}'))
check(D.deliver(D.telegram, {"CEO_CHAT_ID": "1", "TELEGRAM_BOT_TOKEN": "t"}, text="x") is False, "ok: false from Telegram is not a delivery")
urllib.request.urlopen = lambda *a, **k: contextlib.closing(io.BytesIO(b"<html>Bad Gateway</html>"))
check(D.deliver(D.telegram, {"CEO_CHAT_ID": "1", "TELEGRAM_BOT_TOKEN": "t"}, text="x") is False, "a reply that isn't JSON doesn't stop the run")
urllib.request.urlopen = real
print(f"sales desk: {n} checks passed")
