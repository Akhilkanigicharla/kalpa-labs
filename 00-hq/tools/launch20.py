#!/usr/bin/env python3
"""Launch-exposure check: the 20 things a page must have before launch (Akhil's reel, 19 Dec 2026).

Standard: /mnt/project-files/standards/launch-exposure-20-2026-12-19.md, copied to 00-hq/design/LAUNCH-20.md.
Indian law behind it: DPDP Act 2023, Consumer Protection (E-Commerce) Rules 2020, CCPA dark-pattern guidelines 2023.

Usage:  python3 00-hq/tools/launch20.py            # every customer page, table, exit 1 on any FAIL
        python3 00-hq/tools/launch20.py --md       # same, as a Markdown table
        python3 00-hq/tools/launch20.py FILE...    # only these pages (site-wide rows still run)

FAIL = fix before launch. WARN = a person reads it (a claim or a review may be real and sourced).
Contrast (row 14) is measured in a browser by 00-hq/design/ui_audit.py, not here.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]
SITE = R / "00-hq/site"

# Customer pages: the company site plus everything stage_apps.sh puts under it.
PAGE_GLOBS = [
    "00-hq/site/**/*.html",
    "02-jobcard/apps/photo-studio/*.html", "02-jobcard/apps/jyotish/*.html", "02-jobcard/apps/bhasha-kids/*.html",
    "08-microapps/qr/*.html", "08-microapps/pinveil/*.html",
    "06-finops/app/*.html",   # Ledger Peaks, served at /ledger-peaks/ (rebuild, 24 Dec 2026)
]
SKIP = re.compile(r"/(tests?|node_modules|research|design)/|/404\.html$")
LEGAL = {"privacy.html", "terms.html", "refunds.html", "shipping.html", "cookies.html"}

# Row 8: every outside script or frame a page loads, and why it is there. Add a row here and in
# 00-hq/design/LAUNCH-20.md ("Third-party scripts") before adding a new one to any page.
SDK_ALLOW = {
    "checkout.razorpay.com": "Razorpay checkout (India payments)",
    "api.razorpay.com": "Razorpay checkout (India payments)",
    "www.paypal.com": "PayPal buttons (buyers abroad, off until keys are set)",
}

# Row 9 (CCPA 2023 dark patterns) and row 12 (claims): phrases that need a reason to stay.
DARK = [
    (r"only \d+ (left|seats?|spots?|copies)", "false scarcity"),
    (r"\b(hurry|act now|last chance|don'?t miss out)\b", "false urgency"),
    (r"\boffer ends (today|tonight|soon|in)\b", "false urgency"),
    (r"\d+ (people|others) (are )?(viewing|watching|bought)", "social-proof pressure"),
    (r"no thanks,? i (don'?t|do not) (want|like|need)", "confirm-shaming"),
    (r"data-countdown|class=\"[^\"]*countdown", "countdown timer"),
]
CLAIMS = [
    r"#\s?1\b", r"\bno\.?\s?1\b", r"\bbest in (india|hyderabad|the world)\b", r"\bguarantee[ds]?\b",
    r"\b100\s?% (accurate|safe|secure|guaranteed|success|pass)", r"\b\d[\d,]*\+ (users|customers|students|downloads|businesses)\b",
    r"\b(world'?s|india'?s) (first|only|best|fastest)\b",
]
# Row 16: Akhil's street address must never be shown (19 Dec 2026). A 6-digit Indian PIN code or a house-number
# style line on a page is treated as a street address.
ADDRESS = [r"\b5\d{5}\b", r"\b(h\.?\s?no|flat no|plot no|door no)\b", r"\b\d+[-/]\d+[-/]\d+\b[^<]{0,40}\b(road|street|colony|nagar)\b"]
# Row 7: fields we never need for what we sell.
NOT_NEEDED = re.compile(r"\b(aadhaar|aadhar|pan\b|date of birth|dob\b|gender|religion|caste|mother'?s name|street address)\b", re.I)


def text_of(src: str) -> str:
    src = re.sub(r"<(script|style)\b.*?</\1>", " ", src, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", src)))


def pages(args: list[str]) -> list[Path]:
    if args:
        return [Path(a).resolve() for a in args]
    out = set()
    for g in PAGE_GLOBS:
        out.update(p for p in R.glob(g) if not SKIP.search("/" + p.relative_to(R).as_posix()))
    return sorted(out)


def sells(src: str) -> bool:
    return bool(re.search(r"(₹|\$|&#8377;|&#x20b9;)\s?\d", src) and re.search(r"\b(pay|buy|order|checkout)\b", src, re.I))


def check_page(p: Path) -> list[tuple[str, int, str, str]]:
    """Returns (level, row, check, detail) for one page. level is PASS, WARN or FAIL."""
    src = p.read_text(encoding="utf-8", errors="replace")
    low = src.lower()
    txt = text_of(src)
    tl = txt.lower()
    rel = p.relative_to(R).as_posix()
    res: list[tuple[str, int, str, str]] = []
    add = lambda ok, row, name, why, warn=False: res.append(("PASS" if ok else ("WARN" if warn else "FAIL"), row, name, "" if ok else why))
    legal_page = p.name in LEGAL
    noindex = 'name="robots"' in low and "noindex" in low
    app_screen = noindex and not sells(src)

    # Rows 1-4: legal pages one tap away. App screens behind a link (noindex, nothing sold) show it in their menu.
    links = set(re.findall(r'href="(/(?:privacy|terms|refunds|cookies|shipping)(?:\.html)?/?)(?:#[^"]*)?"', src))
    norm = {re.sub(r"(\.html)?/?$", "", h) for h in links}
    if not legal_page:
        own_priv = re.search(r'href="((\.\.?/)+|/[\w-]+/)?privacy(\.html)?/?"', src)  # an app's own privacy page (PinVeil, Kalpa QR, Tab Lifeboat)
        own_terms = re.search(r'href="((\.\.?/)+|/[\w-]+/)?terms(\.html)?/?"', src)  # an app's own terms page (24 Dec 2026)
        add("/privacy" in norm or own_priv or "https://kalpalabs.dpdns.org/privacy" in low, 1, "Privacy link", "no link to /privacy", warn=app_screen)
        add("/terms" in norm or own_terms or "https://kalpalabs.dpdns.org/terms" in low, 2, "Terms link", "no link to /terms", warn=app_screen)
        if sells(src):
            add("/refunds" in norm or "https://kalpalabs.dpdns.org/refunds" in low, 3, "Refund link", "page sells but has no link to /refunds")
        add("/cookies" in norm or "https://kalpalabs.dpdns.org/cookies" in low, 4, "Cookie link", "no link to /cookies", warn=True)

    # Row 5: a banner is needed only when a non-essential cookie or tracker is set.
    # Only code the page runs counts: inline scripts and src= addresses. A privacy policy naming PostHog, or a CSP <meta> that lets
    # a press-to-send form reach it, is not a tracker (22 Dec 2026, Tab Lifeboat pages moved onto the main site).
    code = " ".join(re.findall(r"<script\b.*?</script>", low, flags=re.S) + re.findall(r'\ssrc="[^"]*"', low))
    trackers = re.findall(r"(googletagmanager|google-analytics|gtag\(|fbq\(|connect\.facebook|clarity\.ms|hotjar|mixpanel|segment\.com|umami|plausible|posthog)", code)
    sets_cookie = "document.cookie" in low and "document.cookie=" in low.replace(" ", "")
    add(not trackers and not sets_cookie or "cookie-consent" in low, 5, "No tracker without consent", f"loads {sorted(set(trackers)) or 'a cookie'} with no consent banner")

    # Row 6: consent boxes are never pre-ticked, and a form that takes contact details says why, next to it.
    for m in re.finditer(r"<input\b[^>]*type=\"checkbox\"[^>]*>", src, re.I):
        tag = m.group(0).lower()
        if re.search(r"\schecked(\s|>|=)", tag) and re.search(r"consent|agree|terms|privacy|market|news|whatsapp|offer", tag + src[m.end():m.end() + 300].lower()):
            add(False, 6, "No pre-ticked consent", "a consent box is ticked before the customer ticks it")
            break
    for f in re.finditer(r"<form\b.*?</form>", src, re.S | re.I):
        body = f.group(0).lower()
        if "data-local-only" in body.split(">", 1)[0]:
            continue  # what is typed here never leaves the browser (e.g. the text a QR code holds)
        if re.search(r'type="(email|tel)"|name="(email|phone|mobile|whatsapp)"', body):
            add("privacy" in body or "consent" in body or "/privacy" in low and "consent" in low, 6, "Consent next to the form",
                "a form takes email/phone with no consent line or privacy link next to it")
            # Row 7: only what the product needs.
            labels = text_of(body)
            add(not NOT_NEEDED.search(labels), 7, "Only needed data", f"asks for {NOT_NEEDED.search(labels).group(0) if NOT_NEEDED.search(labels) else ''}")

    # Row 8: outside scripts and frames are on the register.
    for host in sorted(set(re.findall(r"<(?:script|iframe)\b[^>]*\bsrc=\"https?://([^/\"]+)", src, re.I))):
        add(host in SDK_ALLOW, 8, f"Third-party script {host}", "not on the register in launch20.py SDK_ALLOW / LAUNCH-20.md")

    # Row 9: dark patterns (CCPA 2023). Legal pages may name them to forbid them.
    if not legal_page:
        for pat, kind in DARK:
            m = re.search(pat, tl if not pat.startswith("data-") else low)
            add(not m, 9, f"No dark pattern ({kind})", f"'{m.group(0) if m else ''}'")

    # Row 10: the price shown is the price paid.
    if sells(src) and not legal_page:
        add(re.search(r"no (hidden|extra) (fees|charges|costs)|final price|all[- ]inclusive|inclusive of|incl\.? (all )?(taxes|gst)|nothing (more|extra) (to pay|at checkout)|price you pay", tl),
            10, "No hidden fees line", "sells but never says the price shown is the full price", warn=True)

    # Row 11: reviews must be real.
    fake = re.search(r"aggregaterating|\"@type\"\s*:\s*\"review\"|★★★★|class=\"[^\"]*(testimonial|review-card)", low)
    add(not fake, 11, "Reviews are real", f"review/rating markup ({fake.group(0) if fake else ''}): needs a real, sourced review", warn=True)

    # Row 12: claims need a source.
    if not legal_page:
        for pat in CLAIMS:
            m = re.search(pat, tl)
            if m:
                ctx = tl[max(0, m.start() - 40):m.end() + 40]
                if not re.search(r"\b(no|never|not|don'?t|nothing|cannot|can'?t|isn'?t|aren'?t)\b", ctx):
                    add(False, 12, "Claim has a source", f"'{m.group(0)}' in '…{ctx.strip()}…'", warn=True)

    # Row 13: every meaningful image has alt text.
    for m in re.finditer(r"<img\b[^>]*>", src, re.I):
        if not re.search(r"\balt=", m.group(0), re.I):
            add(False, 13, "Alt text", f"img without alt: {m.group(0)[:80]}")
    for m in re.finditer(r"<svg\b[^>]*role=\"img\"[^>]*>", src, re.I):
        if not re.search(r"aria-label=|aria-labelledby=", m.group(0)) and "<title" not in src[m.end():m.end() + 200]:
            add(False, 13, "Alt text (svg)", "svg role=img without a label")

    # Row 15: keyboard: skip link, no positive tabindex, focus never hidden.
    add(re.search(r'class="[^"]*skip|href="#(main|content|top-content)"', low) or app_screen, 15, "Skip link", "no 'skip to content' link", warn=True)
    add(not re.search(r'tabindex="[1-9]', low), 15, "Tab order", "positive tabindex changes the tab order")
    if re.search(r"outline\s*:\s*(none|0)", low) and not re.search(r":focus-visible|:focus\s*\{|:focus,", low) and "tap.css" not in low and "tokens.css" not in low:
        add(False, 15, "Visible focus", "outline removed with no :focus-visible style", warn=True)

    # Row 16: who we are and how to reach us; never Akhil's street address.
    if not app_screen:
        add("kalpa labs" in tl or "kalpa" in tl, 16, "Business name", "no business name on the page")
        add(re.search(r"mailto:|@gmail\.com|/contact", low), 16, "Contact", "no contact email or contact link")
        # Anti-clone checklist item 13 (Akhil's reel, 22 Dec 2026): a copyright line on every customer page.
        add(re.search(r"©|&copy;", src), 16, "Copyright line", "no '© 2026 Kalpa Labs' line")
    for pat in ADDRESS:
        m = re.search(pat, tl)
        if m and not re.search(r"udyam|order|payment|pay_|id[: ]", tl[max(0, m.start() - 25):m.start()]):
            add(False, 16, "No street address", f"looks like a street address: '{tl[max(0, m.start() - 30):m.end() + 20]}'")

    # Row 17: products for children carry the parent/guardian rule.
    if re.search(r"\b(kids?|children|child)\b", tl) and "kids" in rel:
        add(re.search(r"parent|guardian", tl), 17, "Parent consent for kids", "a kids product page never mentions a parent or guardian")

    return res


def site_rows() -> list[tuple[str, int, str, str]]:
    res = []
    add = lambda ok, row, name, why, warn=False: res.append(("PASS" if ok else ("WARN" if warn else "FAIL"), row, name, "" if ok else why))
    for f, row in (("privacy.html", 1), ("terms.html", 2), ("refunds.html", 3), ("cookies.html", 4)):
        add((SITE / f).exists(), row, f"{f} exists", "missing")
    priv = text_of((SITE / "privacy.html").read_text()) if (SITE / "privacy.html").exists() else ""
    pl = priv.lower()
    add(re.search(r"\bdelet", pl) and re.search(r"\b\d+\s*(days|hours)\b", pl), 20, "Deletion: how and how fast", "privacy notice must say how to ask for deletion and in how many days")
    add(re.search(r"under 18|parent|guardian", pl), 17, "Children's data rule", "privacy notice has no under-18 / parent rule")
    add(re.search(r"cookie|local storage|stored in your browser|your browser keeps", pl), 5, "Storage explained", "privacy notice never says what the browser stores")
    add("grievance" in pl, 16, "Grievance officer", "no grievance officer (E-Commerce Rules 2020, rule 4(4))")
    # Row 18: any message that markets something carries a one-tap way out. Transactional mail (receipts, kit links) does not need one.
    mail_src = "\n".join(p.read_text(errors="replace") for p in list((SITE / "netlify/functions").rglob("*.mjs")) + list((R / "00-hq/marketing").rglob("*.py")) if "test" not in p.name)
    marketing_mail = re.search(r"newsletter|promo(tion)?al (email|mail)|marketing (email|mail)", mail_src, re.I)
    add(not marketing_mail or re.search(r"unsubscribe|opt[- ]?out|stop", mail_src, re.I), 18, "Unsubscribe in marketing mail",
        "marketing mail code has no unsubscribe / opt-out")
    # Row 19: every font and picture we ship has a recorded licence.
    fonts = sorted({p.name.split("-")[0] for p in (SITE / "fonts").glob("*.woff*")})
    add(all(any(fn in o.name.lower() for o in (SITE / "fonts").glob("OFL*")) for fn in fonts), 19, "Font licences", f"fonts {fonts} need an OFL file each")
    add((R / "00-hq/design/ASSET-LICENCES.md").exists(), 19, "Asset licence register", "00-hq/design/ASSET-LICENCES.md missing")
    return res


def main(argv: list[str]) -> int:
    md = "--md" in argv
    files = [a for a in argv if not a.startswith("--")]
    rows = [("site", *r) for r in site_rows()]
    for p in pages(files):
        rows += [(p.relative_to(R).as_posix(), *r) for r in check_page(p)]
    bad = [r for r in rows if r[1] != "PASS"]
    fails = sum(r[1] == "FAIL" for r in rows)
    warns = sum(r[1] == "WARN" for r in rows)
    if md:
        print("| Page | Level | Row | Check | Why |\n|---|---|---|---|---|")
        for page, lvl, row, name, why in sorted(bad, key=lambda r: (r[1] != "FAIL", r[2], r[0])):
            print(f"| {page} | {lvl} | {row} | {name} | {why.replace('|', '/')} |")
    else:
        for page, lvl, row, name, why in sorted(bad, key=lambda r: (r[1] != "FAIL", r[2], r[0])):
            print(f"{lvl:4} {row:>2} {page}: {name}: {why}")
    print(f"launch20: {len(pages(files))} pages, {len(rows) - fails - warns} pass, {warns} warn, {fails} fail")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
