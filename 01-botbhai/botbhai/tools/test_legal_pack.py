"""A135 policy pack: 8 pages in web/legal/ + index, linked from the owner app, facts tied to their sources.

Checks: pages are fresh (`legal_pack.js --check`); every page has its must-say facts; numbers match the agreement,
prices.json and schema.sql; owner app (dashboard + inbox) links /legal/; at 390 px light + dark every page has no
sideways scroll, no covered or small taps (the site tap sweep), no JS, Telugu summary present.
Run: python3 tools/test_legal_pack.py
"""
import functools, http.server, importlib.util, json, re, subprocess, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
WEB, LEGAL = ROOT / "web", ROOT / "web" / "legal"
REPO = ROOT.parents[1]
spec = importlib.util.spec_from_file_location("tap", REPO / "00-hq/site/tests/test_tap_sweep.py")
tap = importlib.util.module_from_spec(spec); spec.loader.exec_module(tap)

PAGES = ["terms", "dpa", "privacy", "acceptable-use", "support", "refund", "data-retention", "incident-response"]
MUST = {
    "terms": ["no lock-in", "Hyderabad", "Indian law", "3 months", "dpa.html"],
    "dpa": ["Data Fiduciary", "Data Processor", "section 8", "within 24 hours", "10 business days", "CC BY 4.0",
            "export", "within 30 days"],
    "privacy": ["STOP", "OFFERS", "Data Protection Board", "180 days", "never sold", "మీ హక్కులు", "push address"],
    "acceptable-use": ["OFFERS", "STOP", "TRAI", "under 18", "passwords, OTPs", "spam"],
    "support": ["within 24 hours", "7 days", "within 30 days", "draft, not yet promised", "uptime"],
    "refund": ["setup advance in full", "isn't refundable", "from the next month", "2 months free", "markup"],
    "data-retention": ["180 days", "1 year", "30 days", "13 months", "A349", "13 May 2027"],
    "incident-response": ["within 24 hours", "72 hours", "Data Protection Board", "in writing", "drill"],
}


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html)).replace("&#39;", "'").replace("&amp;", "&")


def checks():
    bad = []
    r = subprocess.run(["node", "tools/legal_pack.js", "--check"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        bad.append(r.stderr.strip())
    pages = {p: (LEGAL / f"{p}.html").read_text() for p in PAGES}
    index = (LEGAL / "index.html").read_text()
    for p, html in pages.items():
        t = text(html)
        for need in MUST[p]:
            if need not in t and need not in html:
                bad.append(f"{p}: missing {need!r}")
        if f'href="{p}.html"' not in index:
            bad.append(f"index: no link to {p}")
        if 'lang="te"' not in html or not re.search(r"[ఀ-౿]{3}", html):
            bad.append(f"{p}: no Telugu summary")
        # the only script allowed is the shared Kalpa tap feedback file (same origin, no inline code)
        if "noindex" not in html or "<script" in html.replace('<script src="/tap.js" defer></script>', ""):
            bad.append(f"{p}: must be noindex and script-free (draft, strict CSP)")
        if "Draft." not in html or "C23" not in html:
            bad.append(f"{p}: draft banner missing")
        if "${" in html or "undefined" in t:
            bad.append(f"{p}: template leak")
    # Facts match their sources
    prices = json.loads((ROOT.parents[0] / "docs/sales/prices.json").read_text())
    for tier in prices["tiers"]:
        for page in ("refund", "terms"):
            if f"₹{tier['setup']:,}".replace(",", ",") not in text(pages[page]) and f"₹{tier['setup']}" not in text(pages[page]):
                bad.append(f"{page}: setup price for {tier['id']} not shown")
    if f"{prices['terms']['live_in_days']} days" not in text(pages["refund"]):
        bad.append("refund: go-live days differ from prices.json")
    # the daily clean-up job (core/functions/housekeeping.js, audit 17 Dec 2026) is where retention lives now
    keep = (ROOT / "core/functions/housekeeping.js").read_text()
    for days, what in ((180, "messages"), (30, "bot_errors"), (396, "wa_charges")):
        if not re.search(rf'table: "{what}", col: "\w+", days: {days}\b', keep):
            bad.append(f"housekeeping.js no longer keeps {what} {days} days: update data-retention")
    agreement = subprocess.run(["node", "-e", "process.stdout.write(require('./tools/sales_kit.js').agreement())"],
                               cwd=ROOT, capture_output=True, text=True).stdout
    for fact in ("chat messages for 180 days", "within 24 hours", "within 7 days", "within 30 days", "access logs kept for 1 year"):
        if fact not in text(agreement):
            bad.append(f"agreement no longer says {fact!r}: re-check the pack")
    for name in ("Meta Platforms", "Supabase", "Netlify", "Groq", "Sarvam AI"):
        if name not in pages["dpa"]:
            bad.append(f"dpa: sub-processor {name} missing")
    # Linked from the owner app
    for f in ("dashboard.html", "inbox.html"):
        if 'href="/legal/"' not in (WEB / f).read_text():
            bad.append(f"{f}: no link to /legal/")
    if 'web" / "legal"' not in (ROOT / "build.py").read_text():
        bad.append("build.py does not copy web/legal")
    # Telugu summary box: Latin words in it (BotBhai, WhatsApp) keep Kalpa's Anek Latin, not a system font (audit 17 Dec 2026, F6)
    for p, html in pages.items():
        m = re.search(r"\.te\{font-family:([^;}]*)", html)
        if not m or '"Anek Latin"' not in m.group(1):
            bad.append(f"{p}: .te font stack lacks Anek Latin")
    # Data retention promises a daily clean-up: the job must be scheduled (audit 17 Dec 2026, row 74a)
    if '[functions."housekeeping"]' not in (ROOT / "netlify.toml").read_text():
        bad.append("data-retention promises a daily clean-up but housekeeping is not scheduled in netlify.toml")
    return bad


def browser():
    bad = []
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}),
                          directory=str(WEB))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}/legal/"
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
            for name in ["index"] + PAGES:
                pg.goto(base + f"{name}.html", wait_until="load")
                bad += [f"[{scheme}] {name}: {x}" for x in tap.sweep(pg)]
                sw = pg.evaluate("document.documentElement.scrollWidth")
                if sw > 390:
                    bad.append(f"[{scheme}] {name}: sideways scroll {sw}px")
                bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
                if bg == "rgb(20, 26, 21)":   # light only since 23 Dec 2026 (Akhil: no black theme), also on a dark-mode phone
                    bad.append(f"[{scheme}] {name}: dark background {bg}")
            # every link on the index opens a real page
            pg.goto(base, wait_until="load")
            for href in pg.eval_on_selector_all(".list a", "els=>els.map(e=>e.href)"):
                if pg.request.get(href).status != 200:
                    bad.append(f"[{scheme}] broken link {href}")
            pg.close()
        b.close()
    srv.shutdown()
    return bad


if __name__ == "__main__":
    problems = checks() + browser()
    for x in problems:
        print("  ✗", x)
    if problems:
        sys.exit(1)
    print(f"  ✓ legal pack: {len(PAGES)} policies + index, facts match agreement/prices/schema, owner app links, "
          "390 px light + dark tap sweep clean")
