"""Sales desk rules in code (23 Dec 2026): who we may write to and what an email may say. No model is involved here.
Region and mailbox rules follow config.json "regions": opt-in and partners anywhere; cold only to a business role mailbox
on the organisation's own domain in India, or in the US with a business postal address (CAN-SPAM). Never EU/UK cold
(GDPR, PECR), never webmail or personal addresses cold, never anyone on the opt-out list."""
import hashlib, json, os, re, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
EMAIL = re.compile(r"^[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}$")


def ohash(email):  # full hash for the opt-out list
    return hashlib.sha256(email.strip().lower().encode()).hexdigest()


def host(url):
    h = (urllib.parse.urlparse(url if "//" in (url or "") else "https://" + (url or "")).hostname or "").lower()
    return h[4:] if h.startswith("www.") else h


def region(lead, cfg=CFG, map_country=""):
    """IN, US, UK, EU or OTHER: a 'country' column first, then the site's domain, then the address. A map lead (Kalpa
    Leads' OpenStreetMap search) takes the country of the city it was searched in (map_country, e.g. IN for Hyderabad)."""
    r, tld = cfg["regions"], host(lead.get("website", "")).rsplit(".", 1)[-1]
    addr = (lead.get("address") or "").lower()
    if (lead.get("country") or "").upper() in ("IN", "US", "UK", "EU"):
        return lead["country"].upper()
    if map_country and (lead.get("source") or "").startswith("OpenStreetMap") and tld not in r["eu_tlds"] + r["uk_tlds"]:
        return map_country.upper()
    if tld in r["in_tlds"] or "india" in addr:
        return "IN"
    if tld in r["uk_tlds"] or "united kingdom" in addr:
        return "UK"
    if tld in r["eu_tlds"]:
        return "EU"
    if tld in r["us_tlds"] or re.search(r"\b(usa|united states)\b", addr):
        return "US"
    return "OTHER"


def mailbox(email, cfg=CFG):
    local, dom = email.lower().split("@", 1)
    if dom in cfg["webmail"]:
        return "webmail"
    return "role" if re.split(r"[._+-]", local)[0] in cfg["role_mailboxes"] else "person"


def may_write(lead, postal, suppressed, cfg=CFG, map_country=""):
    """(ok, why). Opt-in and partners anywhere; cold only to a role mailbox on the org's own domain in a cold_ok region."""
    email = (lead.get("email") or "").strip().split(";")[0].strip()
    if not EMAIL.match(email):
        return False, "no usable email"
    if ohash(email) in suppressed:
        return False, "opted out"
    if (lead.get("basis") or "").lower() in ("optin", "partner"):
        return True, lead["basis"].lower()
    reg, kind = region(lead, cfg, map_country), mailbox(email, cfg)
    if reg not in cfg["regions"]["cold_ok"]:
        return False, f"{reg}: only opted-in people or partners"
    if kind != "role":
        return False, f"{kind} address: only opted-in"
    site, dom = host(lead.get("website", "")), email.lower().split("@", 1)[1]
    if not site or not (dom == site or site.endswith("." + dom) or dom.endswith("." + site)):
        return False, "address is not on their own website's domain"
    if reg == "US" and not postal:
        return False, "US needs a business postal address (CAN-SPAM); set SALES_POSTAL, never a home address"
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
    if len(re.findall(r"https?://", body)) > cfg["max_links"]:
        p.append("too many links")
    if len(body.split()) > cfg["max_words"]:
        p.append("too long")
    if "!!" in body or [w for w in re.findall(r"\b[A-Z]{4,}\b", subject + " " + body) if w not in cfg["acronyms"]]:
        p.append("shouting (capitals or !!)")
    if any(similar(body, r) > cfg["near_duplicate"] for r in recent):
        p.append("too close to an email sent in the last 30 days (no bulk look-alikes)")
    return p
