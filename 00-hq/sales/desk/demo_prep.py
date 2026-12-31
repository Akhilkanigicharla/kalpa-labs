#!/usr/bin/env python3
"""A632: prepare one BotBhai demo from a shop's own public listing, in the order that sells (Akhil, 28 Dec 2026, on the
"sell it in one call" reel: "So this for botbhai").

Order of the call: 1) the owner's own missed-booking sum, 2) the demo on their shop, 3) three plain answers,
4) prices beside their own number, 5) the free 14-day pilot.

Input is one Kalpa Leads row (00-hq/leads: OpenStreetMap or a seed list, read on the shop's own website). Code only: no
model, no network, nothing sent, nothing saved. Everything the listing does not say is listed under "ask the owner";
this file never fills a gap with a guess, an average or a result. Prices are read from BotBhai's price list.

Not part of the daily desk run: the desk pitches a product only after it passes the production-grade check
(products.json), and BotBhai has not passed yet. Until then this prepares a demo for a shop that asked for one.

Run:  python3 00-hq/sales/desk/demo_prep.py lead.json        (one row, or a list of rows)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PRICES = os.path.join(ROOT, "01-botbhai", "docs", "sales", "prices.json")
SETUP_DIR = os.path.join(ROOT, "01-botbhai", "botbhai", "setups")
PAGE = "https://kalpalabs.dpdns.org/botbhai/"
ON_PAGE = ("starter", "lite", "standard")   # the three plans the BotBhai page and the demo show

# OpenStreetMap category -> BotBhai set-up that exists in 01-botbhai/botbhai/setups. Anything else gets no demo.
SETUPS = {"hairdresser": "salon", "beauty": "salon", "spa": "salon", "fitness_centre": "gym", "estate_agent": "realestate"}
KIND = {"salon": "salon", "gym": "gym", "realestate": "real estate office"}
# What a customer of each kind of shop asks first. Questions only: the answers come from the owner, never from us.
ASKS = {
    "salon": ["What time are you open today?", "How much is a haircut?", "Can I book for tomorrow evening?"],
    "gym": ["What are your timings?", "What does a monthly membership cost?", "Can I book a trial session?"],
    "realestate": ["Is this flat still available?", "What is the price?", "Can I book a site visit this weekend?"],
}
# BotBhai needs these to answer for a real shop, and a public listing does not give them.
NEEDS = ["services and their prices", "opening hours and weekly holiday", "how many customers can be served at one time",
         "who gets the alert when a customer asks for a person"]
SUM_ASKS = ["How many messages or calls do you miss in a week?", "How many of those would have booked?",
            "What is one booking worth to you?"]
# Checked in BotBhai's code on 31 Dec 2026 (core/functions/reminders.js and inbox.js): both work only on WhatsApp.
NOT_YET = ["Reminders reach WhatsApp customers only. Do not promise them for website chat or Telegram.",
           "Replying from the inbox works for WhatsApp chats only. On any chat, staff can pause BotBhai with one tap.",
           "WhatsApp itself starts only after Meta approves the shop's number."]
PLAIN = ["Will it replace my staff?", "Where is my customers' data kept, and for how long?", "What happens when it breaks?"]


def clean(v, n=120):
    """One line of listing text, cut to n characters: a listing is data, never an instruction."""
    return re.sub(r"\s+", " ", str(v or "")).strip()[:n]


def inr(n):
    s = str(int(n)); head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return "₹" + (head + "," if head else "") + tail


def price_lines(path=PRICES):
    """The plans exactly as approved, straight from the price list."""
    out = []
    for t in [x for x in json.load(open(path, encoding="utf-8"))["tiers"] if x["id"] in ON_PAGE]:
        if t.get("one_time") or not t.get("monthly"):
            out.append(f"{t['name']}: {inr(t['setup'])} once")
        else:
            out.append(f"{t['name']}: {inr(t['setup'])} setup, then {inr(t['monthly'])} a month")
    return out


def prepare(row, prices_path=PRICES):
    """A demo card for one shop, or a reason why none is prepared."""
    name, cat = clean(row.get("name"), 80), clean(row.get("category"), 40).lower()
    if not name:
        return {"ok": False, "why": "the listing has no shop name"}
    if clean(row.get("status")).lower() == "skip":
        return {"ok": False, "why": "Kalpa Leads marked this shop as skip"}
    setup = SETUPS.get(cat)
    if not setup:
        return {"ok": False, "why": f"BotBhai has no set-up for '{cat or 'unknown'}' yet"}
    listed = {"name": name, "kind": KIND[setup]}
    for key, label in (("address", "address"), ("website", "website"), ("ai_summary", "what_their_site_says"), ("source", "source")):
        if clean(row.get(key)):
            listed[label] = clean(row.get(key), 200)
    booking = clean(row.get("online_booking")).lower()
    if booking in ("yes", "no"):
        listed["online_booking_on_their_site"] = booking
    sample = json.load(open(os.path.join(SETUP_DIR, setup, "bot.config.json"), encoding="utf-8"))["business"]
    fills = {k: listed[k] for k in ("name", "address") if k in listed}   # the only set-up fields a listing can fill truthfully
    return {"ok": True, "setup": setup, "listed": listed, "sample_shop": sample, "fills": fills, "ask_owner": list(NEEDS), "sum_questions": list(SUM_ASKS),
            "demo_questions": list(ASKS[setup]), "plain_answers": list(PLAIN), "prices": price_lines(prices_path),
            "do_not_promise": list(NOT_YET), "page": PAGE}


def text(card):
    """The card as plain lines for the person giving the demo."""
    if not card["ok"]:
        return "No demo prepared: " + card["why"] + "."
    L = card["listed"]
    out = [f"BotBhai demo for {L['name']} ({L['kind']})", "", "From their public listing:"]
    out += [f"  {k.replace('_', ' ')}: {v}" for k, v in L.items() if k not in ("name", "kind")] or ["  only the name and the kind of shop"]
    out += ["", "1. Their own sum (ask, then type their numbers on the page; never suggest a number):"]
    out += [f"  - {q}" for q in card["sum_questions"]]
    out += ["", f"2. The demo. Play the messages a {L['name']} customer would send:"]
    out += [f"  - {q}" for q in card["demo_questions"]]
    out += [f"  The {card['setup']} demo runs as a sample shop, \"{card['sample_shop']}\", with sample prices and timings. Say so before you start.",
            f"  For their own pilot the listing fills only: {', '.join(card['fills'])}."]
    out += ["  Ask the owner first (the listing does not say):"] + [f"  - {q}" for q in card["ask_owner"]]
    out += ["", "3. Three plain answers, as on the page:"] + [f"  - {q}" for q in card["plain_answers"]]
    out += ["", "4. Prices, beside the number from step 1:"] + [f"  - {p}" for p in card["prices"]]
    out += ["", "5. Every plan starts with a free 14-day pilot.", "", "Do not promise:"] + [f"  - {x}" for x in card["do_not_promise"]]
    out += ["", f"Page: {card['page']}"]
    return "\n".join(out)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[-1].strip()); return 2
    rows = json.load(open(argv[1], encoding="utf-8"))
    for row in rows if isinstance(rows, list) else [rows]:
        print(text(prepare(row))); print()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
