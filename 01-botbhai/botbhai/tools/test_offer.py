#!/usr/bin/env python3
"""A211: BotBhai positioned as a done-for-you front desk, not software to learn.
Checks (no browser): the approved ladder (Akhil, 11 Nov 2026: "prices ok") in prices.json; the demo page and the
A5 pitch card lead with the front-desk line, show the ladder from prices.json, say "no per-staff fee", carry the
comparison block (no rival named) and the 14-day pilot; and no fake-scarcity or invented-review wording."""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SALES = ROOT.parent / "docs" / "sales"
P = json.loads((SALES / "prices.json").read_text())
T = {t["id"]: t for t in P["tiers"]}
RIVALS = ["dingg", "miosalon", "zylu", "zenoti", "salonist", "aisensy", "wati", "interakt", "cleomitra", "salonboost"]
SCARCITY = ["spots left", "only 3 left", "hurry", "last chance", "limited time", "offer ends", "★★★★★", "5-star review", "guarantee"]


def visible(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(style|script)[^>]*>.*?</\1>", " ", html, flags=re.S)))


def check_ladder():
    want = {"starter": (999, 0), "lite": (1999, 999), "standard": (2999, 1499)}
    for k, (setup, monthly) in want.items():
        assert k in T, f"prices.json lacks tier {k}"
        assert (T[k]["setup"], T[k]["monthly"]) == (setup, monthly), f"{k}: {T[k]['setup']}+{T[k]['monthly']} ≠ approved {setup}+{monthly}"
    assert T["starter"].get("one_time") is True, "starter must be one-time (no monthly)"
    assert "founding" not in T, "founding tier folded into Standard (same price)"
    assert not any(t["setup"] == 4999 and t["monthly"] == 2999 for t in P["tiers"]), "the ₹4,999 + ₹2,999 tier is paused"
    assert T["lite"]["monthly"] < T["standard"]["monthly"], "Lite must sit under Standard"
    print("  ✓ approved ladder: Starter ₹999 once · Lite ₹1,999 + ₹999/mo · Standard ₹2,999 + ₹1,499/mo; ₹4,999 tier paused")


def check_whatsapp_fees():
    """A223: the two fee figures come from Meta's INR rate card x the typical salon's message mix, + 18% GST."""
    W = P["whatsapp_fees"]; r = W["rates_inr"]; m = W["monthly_mix"]
    assert r["source"].startswith("https://developers.facebook.com/") and re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["fetched"]), "rates need Meta's page + fetch date"
    paid_service = max(0, m["service"] - r["free_service_per_month"])
    base = (m["utility"]) * r["utility"] + paid_service * r["service"]
    full = base + m["marketing"] * r["marketing"]
    for key, amount in (("lite_no_marketing", base), ("typical", full)):
        want = round(amount * (1 + r["gst"]) / 10) * 10
        assert W[key] == want, f"whatsapp_fees.{key} = {W[key]}, rate card gives {want}"


def check_page(name, html, lang_te=False):
    v = visible(html); low = v.lower()
    for need in ["front desk", "5 languages", "set up and run by us", "no per-staff fee", "14-day", "₹999 once", "₹1,999", "₹1,499"]:
        assert need.lower() in low, f"{name}: missing {need!r}"
    if lang_te:
        assert "ఒక్కో స్టాఫ్‌కి ఫీజు లేదు" in v, f"{name}: Telugu 'no per-staff fee' missing"
    for bad in SCARCITY:
        assert bad.lower() not in low, f"{name}: banned persuasion wording {bad!r}"
    for r in RIVALS:
        assert r not in low.replace(" ", ""), f"{name}: names a rival ({r})"
    print(f"  ✓ {name}: front-desk headline, ladder, no per-staff fee, 14-day pilot, no rival named, no fake scarcity")


def check_demo():
    subprocess.check_call([sys.executable, str(ROOT / "build.py")], cwd=ROOT, stdout=subprocess.DEVNULL)
    html = (ROOT / "web" / "dist" / "index.html").read_text()
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S).group(1)
    assert "front desk" in visible(h1).lower(), f"demo h1 must lead with the front desk line: {visible(h1)!r}"
    offer = re.search(r'<section[^>]*id="offer".*?</section>', html, re.S)
    assert offer, "demo page has no #offer section"
    o = offer.group(0)
    assert len(re.findall(r'class="tier( up)?"', o)) == 3, "offer shows exactly the 3 approved tiers"
    assert 'id="compare"' in o, "comparison block missing"
    check_page("demo index.html", html)
    figs = {int(x.replace(",", "")) for x in re.findall(r"₹([\d,]+)", visible(o))}
    allowed = {x for t in P["tiers"] for x in (t["setup"], t["monthly"])} | {P["whatsapp_fees"]["lite_no_marketing"], P["whatsapp_fees"]["typical"]}
    assert figs <= allowed, f"offer has ₹ figures not from prices.json: {sorted(figs - allowed)}"


def check_public_demo():
    """Audit 17 Dec 2026 (fixes 1, 3, 5, 7, 10): the public demo is honest about channels while the WhatsApp number is
    parked, carries no internal details, shows the privacy notice where the chat collects names and numbers, keeps
    SheetJS out of the page load, and has its SEO basics. Run after check_demo (which builds)."""
    dist = ROOT / "web" / "dist"; html = (dist / "index.html").read_text(); v = visible(html); low = v.lower()
    for claim in ["replies on whatsapp", "same engine runs on real whatsapp", "it works inside whatsapp", "customer asks on whatsapp"]:
        assert claim not in low, f"public demo claims WhatsApp today: {claim!r}"
    assert "website chat and telegram today" in low and "once meta approves" in low, "demo must say today's channels"
    for internal in ["lead finder", "how it's built", "groq", "supabase", "sarvam", "pipecat", "free tier", "netlify functions", "automated tests", "openstreetmap"]:
        assert internal not in low and internal not in html.lower(), f"public demo shows an internal detail: {internal!r}"
    assert "<!--SALES-->" not in html and html.count('role="tab"') == 3, "public demo keeps 3 tabs (Leads, Conversations, Smile cards)"
    art = (ROOT / "dist-artifact" / "artifact.html").read_text()
    assert "Lead finder" in art and "How it's built" in art, "the private sales copy keeps the sales panes"
    assert 'id="privacy-link"' in html and 'href="/legal/privacy.html"' in html, "privacy notice link under the chat composer"
    assert re.search(r'<footer>.*href="/legal/".*</footer>', html, re.S), "footer links to the policies"
    assert not re.search(r'<script[^>]+xlsx', html), "SheetJS must not load with the page (lazy on the Excel tap)"
    app = (dist / "app.js").read_text()
    assert "function loadXlsx" in app and 'sc.integrity = XLSX_SRI' in app, "Excel tap loads SheetJS with its SRI pin"
    title = re.search(r"<title>(.*?)</title>", html, re.S).group(1)
    assert 30 <= len(title) <= 60, f"title {len(title)} chars"
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    assert {"SoftwareApplication", "Organization", "WebSite"} <= {g["@type"] for g in ld["@graph"]}, "JSON-LD types"
    llms = (dist / "llms.txt").read_text()
    assert llms.startswith("# ") and "once Meta approves" in llms, "llms.txt honest about channels"
    print("  ✓ public demo: honest channels, no internal panes, privacy line, footer policies, SheetJS lazy, title/JSON-LD/llms.txt")


def check_card():
    out = ROOT / "web" / "dist" / "sales"
    subprocess.check_output(["node", str(ROOT / "tools" / "sales_kit.js"), "all", str(out)])
    check_page("A5 pitch card", (out / "card-a5.html").read_text(), lang_te=True)


if __name__ == "__main__":
    check_ladder(); check_whatsapp_fees(); check_demo(); check_public_demo(); check_card()
    print("offer tests passed")
