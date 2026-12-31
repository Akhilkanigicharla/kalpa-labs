"""Sales desk rules in code (23 Dec 2026): who we may write to and what an email may say. No model is involved here.
Region and mailbox rules follow config.json "regions": opt-in and partners anywhere; cold only to a business role mailbox
on the organisation's own domain in India, or in the US with a business postal address (CAN-SPAM). Never EU/UK cold
(GDPR, PECR), never webmail or personal addresses cold, never anyone on the opt-out list."""
import hashlib, hmac, json, os, re, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}$")


def ohash(text):
    """The only form in which an address or a domain may reach git. Made with the secret SALES_KEY: a plain hash of info@school.in
    can be guessed by anybody, and this repo is public. desk.run() refuses to work without the key."""
    return hmac.new(os.environ.get("SALES_KEY", "").encode(), text.strip().lower().encode(), hashlib.sha256).hexdigest()


def key_mark(key):  # tells whether the opt-out list was made with this key, without giving the key away
    return hmac.new(key.encode(), b"sales desk key check", hashlib.sha256).hexdigest()[:16]


def stop_marks(email, cfg=CFG):
    """What to remember when somebody says stop: the address (also as the short id on the buttons) and, unless it is webmail, the whole organisation's domain."""
    dom = email.strip().lower().split("@", 1)[1]
    return {ohash(email), ohash(email)[:16]} | (set() if dom in cfg["webmail"] else {ohash("@" + dom)})


def host(url):
    h = (urllib.parse.urlparse(url if "//" in (url or "") else "https://" + (url or "")).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def region(lead, cfg=CFG):
    """IN, US, UK, EU or OTHER from every sign we have: a stated country, the site's domain, the address. When signs disagree
    the strictest wins (EU, UK, OTHER, US, IN), so a wrong column can never open a door. No sign at all is OTHER: opt-in only."""
    r, tld = cfg["regions"], host(lead.get("website", "")).rsplit(".", 1)[-1]
    addr, c = (lead.get("address") or "").lower(), (lead.get("country") or "").strip().lower()
    named = lambda names: re.search(r"\b(" + "|".join(names) + r")\b", addr + " | " + c)  # a country written out, in either column
    c = {"india": "in", "united states": "us", "usa": "us", "united kingdom": "uk", "gb": "uk", "great britain": "uk"}.get(c, c)
    if tld in r["eu_tlds"] or c in r["eu_tlds"] or named(r["eu_names"]):
        return "EU"
    if tld in r["uk_tlds"] or c == "uk" or named(r["uk_names"]):
        return "UK"
    if c not in ("", "in", "us") or len(tld) == 2 and tld not in r["in_tlds"] + r["us_tlds"] + r["open_tlds"]:  # another country's ending
        return "OTHER"
    if tld in r["us_tlds"] or c == "us" or re.search(r"\b(usa|united states)\b", addr):
        return "US"
    return "IN" if tld in r["in_tlds"] or c == "in" or re.search(r"\bindia\b", addr) else "OTHER"


def mailbox(email, cfg=CFG):
    local, dom = email.lower().split("@", 1)
    if dom in cfg["webmail"]:
        return "webmail"
    return "role" if re.split(r"[._+-]", local)[0] in cfg["role_mailboxes"] else "person"


def may_write(lead, postal, suppressed, cfg=CFG):
    """(ok, why). US mail always needs a postal address. Opt-in and partners anywhere; cold only to a role mailbox on the org's own domain in a cold_ok region."""
    email = (lead.get("email") or "").strip().split(";")[0].strip()
    if not EMAIL.match(email):
        return False, "no usable email"
    if stop_marks(email, cfg) & set(suppressed):
        return False, "opted out"
    reg, kind = region(lead, cfg), mailbox(email, cfg)
    if reg == "US" and not postal:  # opted in or not
        return False, "US needs a business postal address (CAN-SPAM); set SALES_POSTAL, never a home address"
    if (lead.get("basis") or "").lower() in ("optin", "partner"):
        return True, lead["basis"].lower()
    if reg not in cfg["regions"]["cold_ok"]:
        return False, f"{reg}: only opted-in people or partners"
    if kind != "role":
        return False, f"{kind} address: only opted-in"
    site, dom = host(lead.get("website", "")), email.lower().split("@", 1)[1]
    if "." not in site or not (dom == site or site.endswith("." + dom) or dom.endswith("." + site)):
        return False, "address is not on their own website's domain"
    return True, "business role mailbox"


def footer(sender, reg, cfg=CFG):
    lines = [f"{sender['name']}, {cfg['sender']['brand']}", sender["email"], cfg["sender"]["site"]]
    if reg == "US" and sender.get("postal"):  # FTC CAN-SPAM guide: postal address (PO box ok) + say it is an advertisement
        lines += [sender["postal"], "This is a marketing email from Kalpa Labs."]
    return "\n".join(lines + ["", cfg["opt_out_line"]])


def shingles(text):
    w = re.findall(r"[a-z]+", text.lower())
    return {" ".join(w[i:i + 3]) for i in range(max(0, len(w) - 2))}


def similar(a, b):
    x, y = shingles(a), shingles(b)
    return len(x & y) / len(x | y) if x and y else 0.0


def lint(subject, body, recent, cfg=CFG):
    """Problems that stop a draft (in code, no model): spam words, placeholders, numbers, links, length, look-alikes."""
    p, low = [], (subject + " " + body).lower()
    p += [f"banned phrase '{b}'" for b in cfg["banned"] if b in low]
    if re.search(r"\{\{|\}\}|\[[A-Z ]+\]|<[a-z ]+>", subject + body):
        p.append("placeholder left in")
    if re.match(r"\s*(re|fwd?):", subject, re.I):
        p.append("subject pretends to be a reply")
    if [n for n in re.findall(r"\d+", subject + " " + body) if n not in cfg["allowed_numbers"]]:
        p.append("numbers are not allowed (no checked facts behind them)")
    if re.search(r"https?:|www\.|\b[\w-]+\.(com|in|org|net|io|co|xyz|app|dev)\b", subject + " " + body, re.I):
        p.append("a link we did not add (it may come from the other site's text)")
    if len(body.split()) > cfg["max_words"]:
        p.append("too long")
    if "!!" in body or [w for w in re.findall(r"\b[A-Z]{4,}\b", subject + " " + body) if w not in cfg["acronyms"]]:
        p.append("shouting (capitals or !!)")
    if any(similar(body, r) > cfg["near_duplicate"] for r in recent):
        p.append("too close to an email sent in the last 30 days (no bulk look-alikes)")
    return p
