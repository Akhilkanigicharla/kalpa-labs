"""Kit shop pages (A212): one sales page per exam kit + a home page, built from the engine's exam files.

The pitch is what the mock-test subscriptions do not sell: one payment, no expiry; a planner, a tracker and exam-date
alerts; Telugu for Telangana exams; free mock tests elsewhere linked as a companion; a free mini-kit for a Telegram follow.
Static HTML, no JavaScript, strict CSP. Nothing goes online until Akhil says "go" (CLAUDE.md rule 9).

    python3 03-kits/shop/build_shop.py            # writes 03-kits/shop/dist/
"""
import base64, hashlib, importlib.util, json, pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIST = HERE / "dist"
_spec = importlib.util.spec_from_file_location("kit_engine", HERE.parent / "engine" / "kit_engine.py")
E = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(E)
_h = E._h
CFG = json.loads((HERE / "shop.json").read_text(encoding="utf-8"))
UDYAM = "UDYAM-TS-02-0382711"
SUPPORT = "hustlerlobo29@gmail.com"   # kit buyers' support email (Akhil, 4 Dec 2026); same as SUPPORT in netlify/functions/_kits/pay-core.mjs

TE = {  # Telugu lines (draft from K090, free-model output; a Telugu speaker reads them before go: CEO task)
    "once": "ఒకే చెల్లింపు, గడువు ముగింపు లేదు.",
    "plan": "స్టడీ ప్లానర్: రోజుకు ఏ టాపిక్ చదవాలో, ఎప్పుడు రివిజన్ చేయాలో.",
    "track": "రోజువారీ ట్రాకర్: సిలబస్‌లో ఎంత పూర్తయిందో ఫోన్‌లోనే చూడండి.",
    "alert": "పరీక్ష తేదీ హెచ్చరికలు: అధికారిక తేదీ రాగానే మీకు తెలుస్తుంది.",
    "mock": "ఉచిత మాక్ టెస్ట్‌లతో ప్రాక్టీస్ చేయండి; మేము మాక్ టెస్ట్‌లు అమ్మము.",
    "mini": "టెలిగ్రామ్ ఛానెల్‌లో చేరండి, ఉచిత మినీ-కిట్ పొందండి.",
}

CSS = """
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 var(--f-body);overflow-wrap:anywhere}
a{color:var(--accent)}
.wrap{max-width:720px;margin:0 auto;padding:0 16px 40px}
.hero{background:var(--hero);color:var(--hero-fg);padding:24px 0 16px}
.hero .wrap{padding-bottom:0}
.hero h1{font:400 30px/1.12 var(--f-display);margin:0 0 8px}
.hero p{margin:4px 0;color:var(--hero-mute)}
.hero a{color:var(--hero-fg)}
.vine{height:10px;background:var(--vine)}
.crumb{font-size:14px;margin:12px 0 0}
.once{display:inline-block;background:var(--accent);color:var(--accent-fg);font-weight:700;border-radius:var(--r-s);padding:4px 10px;margin:8px 0}
h2{font:400 22px/1.2 var(--f-display);margin:28px 0 8px}
h3{font-size:17px;margin:0 0 4px}
[lang=te]{font-family:"Noto Sans Telugu",var(--f-body)}
.te{font-family:"Noto Sans Telugu",var(--f-body);color:var(--muted);display:block;font-size:15px}
.hero .once{color:var(--accent-fg)}.hero .te{color:var(--hero-mute)}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);padding:16px;margin:10px 0;box-shadow:var(--shadow)}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}
.price{font:600 28px/1.1 var(--f-mono);color:var(--l3)}
.btn{display:flex;align-items:center;justify-content:center;min-height:48px;padding:10px 16px;border-radius:var(--r-s);background:var(--accent);color:var(--accent-fg);font-weight:700;text-decoration:none;margin-top:10px}
.btn.alt{background:var(--panel);color:var(--accent);border:1px solid var(--accent)}
.buy{display:grid;grid-template-columns:24px 1fr;gap:8px 12px;align-items:center;margin-top:12px}
.agechk{width:24px;height:24px;margin:0;accent-color:var(--accent)}
.age{min-height:44px;display:flex;align-items:center;font-size:14px}
.buy .pay{grid-column:1/-1}
.agechk:not(:checked)~.pay{opacity:.5;pointer-events:none}
.soon{display:block;margin-top:10px;padding:10px;border:1px dashed var(--rule);border-radius:var(--r-s);font-size:14px;color:var(--muted)}
.soon a{display:inline-flex;align-items:center;min-height:44px}
ul.ticks{padding-left:20px}ul.ticks li{margin:8px 0}
table{width:100%;border-collapse:collapse;font-size:14px}
td{border-top:1px solid var(--rule);padding:8px;vertical-align:top}
.badge{display:inline-block;font:600 11px/1 var(--f-mono);padding:4px 6px;border-radius:var(--r-s);border:1px solid currentColor}
.CONFIRMED{color:var(--ok)}.EXPECTED{color:var(--warn)}.NOT_ANNOUNCED{color:var(--madder)}
.note{font-size:13px;color:var(--muted)}
footer{border-top:1px solid var(--rule);margin-top:32px;padding-top:12px}
"""


def exams():
    out = []
    for f in E.exam_files():
        d = E.load(f)
        errs = E.validate(d)
        if errs:
            raise ValueError(f"{f.name}: {'; '.join(errs)}")
        out.append(d)
    # Telangana (Telugu) kits first: the shop is narrow on purpose (competitors-2026-11-11.md, tweak 2)
    return sorted(out, key=lambda d: ("te" not in d["languages"], d["short"]))


def on_sale():
    """Kits the shop sells: only those whose syllabus is checked against the official notice
    (launch check 11 Dec 2026). An unchecked kit stays off the shop until it joins official_checked."""
    return [d for d in exams() if d["id"] in CFG.get("official_checked", [])]


def rupees(n):
    return f"₹{n}"


BY_MAIL = "After you pay, the kit comes to the email you give on the payment page within 24 hours."  # Akhil, 10 Dec 2026: kits go out by email
AGE_LINE = "I am 18 or older, or I am the parent or guardian buying for a student under 18."


CATALOG = ROOT / "00-hq" / "site" / "netlify" / "functions" / "_kits" / "catalog.json"


def catalog(ds, base):
    """What the checkout functions may sell, at which price (paise). The order function reads only this, never the browser."""
    pre, p = _pre(base), CFG["prices"]
    notes = _notes_ids()
    # te: the pay page adds Telugu lines (Telangana kits); first: the one first step on the "Payment complete" screen
    # (audit 17 Dec 2026, Payments case 1: the free notes for that exam, or the kit's own page when it has none)
    first = lambda d: ({"url": f"{pre}/notes/{d['id']}/", "label": f"Start today: read the free {d['short']} memory notes"} if d["id"] in notes
                       else {"url": f"{pre}/{d['id']}/", "label": "See everything your kit covers"})
    items = {d["id"]: {"name": f"{d['short']} exam kit", "paise": p["kit"] * 100, "page": f"{pre}/{d['id']}/",
                       "te": "te" in d["languages"], "first": first(d)} for d in ds}
    if tax_on_sale():
        items[TAX_ID] = {"name": "Salary Tax and SIP Planner 2026-27", "paise": p["kit"] * 100, "page": f"{pre}/{TAX_ID}/",
                         "te": False, "first": {"url": f"{pre}/{TAX_ID}/", "label": "See everything your planner covers"}}
    n = len(items)
    items["bundle"] = {"name": f"Kalpa exam kits bundle (all {n} kits)", "paise": p["bundle"] * 100, "page": f"{pre}/#buy",
                       "te": False, "first": {"url": f"{pre}/notes/", "label": "Start today: read the free memory notes"}}
    return {"_note": "Written by 03-kits/shop/build_shop.py from shop.json prices (approved 11 Nov 2026). Do not edit by hand.", "items": items}


def _notes_ids():
    """Kits that have a free notes page (build_notes.py; loaded here, not at the top, because it imports this file)."""
    spec = importlib.util.spec_from_file_location("build_notes", HERE / "build_notes.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return set(m.EXAMS)


def pay(kind, label, kit=None, base=None):
    """kit: a kit id. With checkout on (Razorpay keys set in Netlify, shop.json "checkout": true) the button opens our own
    pay page /pay/<kit>/; otherwise a Razorpay Payment Page link per kit ("kit:<id>") is used if one is set."""
    if CFG.get("checkout") and kind in ("kit", "bundle"):
        target = kit if kind == "kit" else "bundle"
        return f'<a class="btn pay" href="{_pre(base or CFG["base"])}/pay/{_h(target)}/">{_h(label)}</a>'
    url = (CFG["pay_url"].get(f"kit:{kit}") if kit else "") or CFG["pay_url"].get(kind, "")
    if url:  # A175 (DPDP): the buy link stays greyed until the 18+ / parent-guardian box is ticked (CSS only, no script)
        return (f'<div class="buy"><input type="checkbox" class="agechk" id="age-{kind}" name="age_consent" value="yes">'
                f'<label class="age" for="age-{kind}">{AGE_LINE}</label>'
                f'<a class="btn pay" href="{_h(url)}" rel="noopener">{_h(label)}</a></div>')
    # Audit 17 Dec 2026 (UX 5): this used to send buyers to a Telegram channel that also said "opens soon" (a dead end).
    hear = ("Join the Telegram channel below to hear first." if CFG["telegram_url"] else
            f'Write to <a href="mailto:{SUPPORT}?subject=Tell%20me%20when%20kits%20open">{SUPPORT}</a> and we tell you the day it opens.')
    return f'<span class="soon">Payment page opens soon. {hear}</span>'


def mini(te):
    url = CFG["telegram_url"]
    line = f'<span class="te" lang="te">{TE["mini"]}</span>' if te else ""
    act = (f'<a class="btn alt" href="{_h(url)}" rel="noopener">Join Telegram, get the free mini-kit</a>' if url else
           '<span class="soon">Telegram channel opens soon. The mini-kit is free: no payment, no sign-up form.</span>')
    return (f'<h2 id="free">Free mini-kit for a Telegram follow</h2><div class="card"><p>Follow the Kalpa exam channel and get the '
            f'free mini-kit: the full syllabus checklist and a countdown to the official date. One message a day at most, '
            f'leave any time.{line}</p>{act}</div>')


def _pre(base):
    """Path part of the base address: "" at a domain root, "/kits" when the shop lives under another site."""
    path = base.split("://", 1)[-1].partition("/")[2].strip("/")
    return "/" + path if path else ""


def _origin(base):
    """https://host part of the base address (the privacy notice lives at the site root)."""
    scheme, _, rest = base.partition("://")
    return f"{scheme}://{rest.partition('/')[0]}"


FONTS = HERE.parent / "tracker-app" / "web" / "fonts"   # Noto Sans Telugu: the reading font Akhil approved for the kits (5 Dec 2026)
TE_FONTS = {400: "noto-sans-telugu-telugu-400-normal.woff2", 600: "noto-sans-telugu-telugu-600-normal.woff2"}
# Design polish tip 10 (17 Dec 2026, "use my design system"): the kit pages named the Kalpa fonts in tokens.css but never
# loaded them, so phones showed their own system font. The shop now ships the same OFL files the HQ site uses.
KALPA_FONTS = HERE.parents[1] / "00-hq" / "site" / "fonts"
# Audit 17 Dec 2026 (fonts 4/5): body text showed the fallback font (Anek was font-display:optional, and 400 was mapped to the
# 600 file), and JetBrains Mono for prices was never shipped. Now Anek 400 and JetBrains Mono 600 (OFL, same Fontsource files
# BotBhai ships) live in 03-kits/shop/fonts/, and every face swaps in when it arrives.
SHOP_FONTS = HERE / "fonts"
LATIN_FONTS = [("Rozha One", "400", "rozha-one-latin-400-normal.woff", "swap"),
               ("Anek Latin", "400", "anek-latin-latin-400-normal.woff2", "swap"),
               ("Anek Latin", "500 600", "anek-latin-latin-600-normal.woff", "swap"),
               ("Anek Latin", "700", "anek-latin-latin-700-normal.woff", "swap"),
               ("JetBrains Mono", "600", "jetbrains-mono-latin-600-normal.woff2", "swap")]


def font_css(base):
    """Self-hosted Telugu font (OFL), so Telugu reads the same on every phone instead of each phone's own fallback."""
    return "".join(f'@font-face{{font-family:"Noto Sans Telugu";src:url({_pre(base)}/fonts/{f}) format("woff2");'
                   f'font-weight:{"400" if w == 400 else "500 700"};font-display:swap;unicode-range:U+0C00-0C7F,U+200C-200D,U+25CC}}'
                   for w, f in TE_FONTS.items()) + "".join(
        f'@font-face{{font-family:"{fam}";src:url({_pre(base)}/fonts/{f}) format("{f.rsplit(".", 1)[1]}");font-weight:{w};font-display:{d}}}'
        for fam, w, f, d in LATIN_FONTS)


def copy_fonts(out):
    """The font files font_css() points at, plus their OFL licences (build_books.py uses it too)."""
    (out / "fonts").mkdir(parents=True, exist_ok=True)
    for f in [*TE_FONTS.values(), "OFL-noto.txt"]:
        shutil.copy(FONTS / f, out / "fonts" / f)
    for f in [*(x[2] for x in LATIN_FONTS), "OFL-anek.txt", "OFL-rozha-one.txt", "OFL-jetbrains-mono.txt"]:
        shutil.copy((SHOP_FONTS if (SHOP_FONTS / f).exists() else KALPA_FONTS) / f, out / "fonts" / f)


def page(path, title, desc, body, ld, base):
    url = base + "/" + path.removesuffix("index.html")
    style = "\n" + font_css(base) + E.TOKENS.read_text(encoding="utf-8") + CSS
    sha = "'sha256-" + base64.b64encode(hashlib.sha256(style.encode("utf-8")).digest()).decode() + "'"
    csp = (f"default-src 'none'; style-src {sha} 'self'; script-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
    rel = "../" * path.count("/")   # relative, so the page finds the shop's own copy wherever the shop is served
    ldj = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h(title)}</title><meta name="description" content="{_h(desc)}">
<meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark"><link rel="canonical" href="{url}">
<meta property="og:title" content="{_h(title)}"><meta property="og:description" content="{_h(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{base}/og.png"><meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ldj}</script>
<style>{style}</style>{_tap(rel)}</head><body>
{body}
<footer class="wrap"><p class="note">Kalpa Labs, Hyderabad · Udyam {UDYAM}. Not an official product of any exam body; dates come only from official sites.
No pass or rank promises. Works-or-refund within 7 days: if the copy fails or a formula is wrong, we fix it within 48 h or refund in full.
Under 18? A parent or guardian buys for you. We keep only the buyer's email and payment ID, use no trackers, and send no marketing to students under 18:
<a href="{_h(_origin(base))}/privacy#kits">privacy notice</a>.
Questions, or a problem with your kit or payment? Write to <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p></footer>
</body></html>
"""


def offer(d, base, kind="kit"):
    return {"@type": "Offer", "price": str(CFG["prices"][kind]), "priceCurrency": "INR", "url": f"{base}/{d['id']}/",
            "availability": "https://schema.org/PreOrder"}


def kit_page(d, base):
    te = "te" in d["languages"]
    n, ex = len(E.topics(d)), E.exam_date(d)
    p = CFG["prices"]
    conf = sum(k["status"] == "CONFIRMED" for k in d["key_dates"])
    mock = CFG["mocks"].get(d["id"])
    # C10 (audit 17 Dec 2026): the Telegram reminders need the channel; until shop.json has it, the page promises only what
    # the tracker already does (a calendar reminder file made on the phone, and new official dates when it is opened online)
    alerts = ("a Telegram reminder 7 days before, the day before and on the day of each official date" if CFG["telegram_url"] else
              "the phone tracker puts a daily study reminder and the exam day, with a reminder the day before, in your phone "
              "calendar, and shows a new official date the next time you open it online")
    t = lambda k: f'<span class="te" lang="te">{TE[k]}</span>' if te else ""
    rows = "".join(
        f'<tr><td>{_h(k["event"])}{(f"<span class=te lang=te>{_h(k["event_te"])}</span>") if te and k.get("event_te") else ""}</td>'
        f'<td>{_h(k["date"]) if k.get("date") else "—"}<br><span class="badge {k["status"]}">{"OFFICIAL" if k["status"] == "CONFIRMED" else k["status"].replace("_", " ")}</span></td></tr>'
        for k in d["key_dates"])
    mock_html = (f'<a class="btn alt" href="{_h(mock["url"])}" rel="noopener" target="_blank" aria-label="Free mock tests: {_h(mock["title"])}">Free mock tests</a>' if mock else "")
    # 17 Dec 2026 (design polish tip 5): the full "Testbook SSC CGL free mock tests" wrapped to two lines at 390 px;
    # the button now says what it does and the full name stays for screen readers
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{_pre(base)}/">All Kalpa exam kits</a></p>
<h1>{_h(d['short'])} exam kit</h1><p>{_h(d['name'])}{(' · <span lang=te>' + _h(d['name_te']) + '</span>') if te and d.get('name_te') else ''}</p>
<p class="once">One payment, no expiry</p>{t('once')}</div></header><div class="vine" aria-hidden="true"></div>
<main class="wrap">
<p>Mock-test passes stop working when they expire. This kit is yours for good: a plan, a tracker and date alerts for {_h(d['short'])}, {CFG.get('syllabus_note', {}).get(d['id']) or 'built from the official syllabus' if d['id'] in CFG.get('official_checked', []) else 'with a syllabus list that is being re-checked against the official notice'} ({n} topics).</p>
<h2>What you get</h2><ul class="ticks">
<li><b>Study planner:</b> a daily plan of {d['plan']['topics_per_day']} topics, with revisions on days {', '.join(map(str, d['plan']['revision_days']))}, in your phone calendar.{t('plan')}</li>
<li><b>Tracker:</b> a Google Sheet copy plus a phone page; tick topics and see % done per subject.{t('track')}</li>
<li><b>Exam-date alerts:</b> {alerts} ({CFG.get('dates_note', {}).get(d['id']) or (f'{conf} official dates so far; {_h(d["body"])} can still change them' if conf else 'no official date is out yet')}). We add or update a date when {_h(d['body'])} publishes it.{t('alert')}</li>
</ul>
<h2 id="buy">Price</h2><div class="grid">
<div class="card"><h3>This kit</h3><p class="price">{rupees(p['kit'])}</p><p class="note">One payment, no expiry. No subscription. {BY_MAIL}</p>{pay('kit', f"Buy the {d['short']} kit", d['id'], base)}</div>
<div class="card"><h3>All kits bundle</h3><p class="price">{rupees(p['bundle'])}</p><p class="note">Every kit in the shop, one payment. {BY_MAIL}</p>{pay('bundle', 'Buy the bundle', base=base)}</div>
</div>
<h2>Mock tests: use the free ones</h2><div class="card"><p>We do not sell mock tests. Take free mocks wherever you like and log your scores in the kit's mock sheet.{t('mock')}</p>
{mock_html}<a class="btn alt" href="{_h(d['official_site'])}" rel="noopener" target="_blank">Official site</a>
<p class="note">The syllabus PDF comes from {_h(d['body'])}. {_h(CFG.get('papers_note', {}).get(d['id'], ''))} Kalpa is not linked to any mock-test company.</p></div>
{mini(te)}
<h2>Official dates in the kit</h2><div class="card"><table>{rows}</table></div>
<p class="note">Dates checked {_h(d['checked_on'])}. OFFICIAL dates come from the official site and can still be changed by it; the rest are shown as not announced until they are.</p>
<h2>For coaching institutes</h2><div class="card"><p>{rupees(p['institute'])} a copy, at least {p['institute_min']} copies, each with the student's name.</p>{pay('institute', 'Order for an institute')}</div>
</main>"""
    title = f"{d['short']} exam kit: one payment, no expiry"
    if len(title) > 60:
        title = f"{d['short']} kit: one payment, no expiry"
    desc = f"{d['short']} planner, tracker and exam-date alerts{' in Telugu and English' if te else ''}. {rupees(p['kit'])} once, no expiry. Free mock tests linked as a companion."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Product", "name": f"{d['short']} exam kit", "description": desc, "brand": {"@type": "Brand", "name": "Kalpa Labs"},
         "image": f"{base}/og.png", "offers": offer(d, base)},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Kalpa exam kits", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": d["short"], "item": f"{base}/{d['id']}/"}]}]}
    return title, desc, body, ld


def home_page(ds, base):
    p = CFG["prices"]
    cards = "".join(
        f'<div class="card"><h3>{_h(d["short"])}</h3><p class="note">{len(E.topics(d))} topics{" · Telugu + English" if "te" in d["languages"] else ""}</p>'
        f'<a class="btn alt" href="{_pre(base)}/{d["id"]}/">See the {_h(d["short"])} kit</a></div>' for d in ds)
    if tax_on_sale():
        cards += (f'<div class="card"><h3>Salary Tax and SIP Planner 2026-27</h3><p class="note">Old vs new regime · not an exam kit</p>'
                  f'<a class="btn alt" href="{_pre(base)}/{TAX_ID}/">See the tax planner</a></div>')
    body = f"""<header class="hero"><div class="wrap"><h1>Kalpa exam kits</h1>
<p>Planner, tracker and exam-date alerts for Telangana and central government exams, Telugu first.</p>
<p class="once">One payment, no expiry</p><span class="te" lang="te">{TE['once']}</span></div></header><div class="vine" aria-hidden="true"></div>
<main class="wrap">
<p>Mock-test apps sell tests by the month. We sell the plan: what to study each day, what to revise, and a reminder when the official date is out. Pair it with any free mock test.</p>
<h2>Kits</h2><div class="grid">{cards}</div>
<h2 id="buy">Prices</h2><div class="grid">
<div class="card"><h3>One kit</h3><p class="price">{rupees(p['kit'])}</p><p class="note">One payment, no expiry. {BY_MAIL}</p></div>
<div class="card"><h3>All kits bundle</h3><p class="price">{rupees(p['bundle'])}</p>{pay('bundle', 'Buy the bundle', base=base)}</div>
<div class="card"><h3>Institutes</h3><p class="price">{rupees(p['institute'])}</p><p class="note">a copy, at least {p['institute_min']} copies.</p>{pay('institute', 'Order for an institute')}</div>
</div>
{mini(True)}
</main>"""
    title = "Kalpa exam kits: one payment, no expiry"
    desc = f"Planners, trackers and date alerts for TGPSC, UPSC, SSC and GATE, Telugu first, plus a salary tax planner. {rupees(p['kit'])} a kit, {rupees(p['bundle'])} for all."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Organization", "name": "Kalpa Labs", "url": base + "/", "logo": f"{base}/og.png"},
        {"@type": "WebSite", "name": "Kalpa exam kits", "url": base + "/"},
        {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": u, "name": n} for i, (u, n) in enumerate(
            [(f"{base}/{d['id']}/", d["short"]) for d in ds]
            + ([(f"{base}/{TAX_ID}/", "Salary Tax and SIP Planner 2026-27")] if tax_on_sale() else []))]}]}
    return title, desc, body, ld


TAX_ID = "tax-sip-2026-27"   # the one kit that is not an exam: tax-sip/build_kit.py (rules re-checked 10 Dec 2026)


def tax_on_sale():
    return TAX_ID in CFG.get("extra_on_sale", [])


def tax_page(base):
    """Salary tax + SIP planner page (Akhil said yes to selling it at the kit price, 12 Dec 2026)."""
    p = CFG["prices"]
    body = f"""<header class="hero"><div class="wrap"><p class="crumb"><a href="{_pre(base)}/">All Kalpa kits</a></p>
<h1>Salary Tax and SIP Planner 2026-27</h1><p>Old or new tax regime: see which one costs you less, in rupees, on your phone.</p>
<p class="once">One payment, no expiry</p><span class="te" lang="te">పాత లేదా కొత్త పన్ను విధానం: మీకు ఏది తక్కువో రూపాయల్లో చూడండి.</span></div></header><div class="vine" aria-hidden="true"></div>
<main class="wrap">
<p>A Google Sheet you copy to your own Drive. Type your salary and the deductions you really have, and it shows both regimes side by side for tax year 2026-27.</p>
<h2>What you get</h2><ul class="ticks">
<li><b>Old vs new regime:</b> slabs, the rebate up to ₹12 lakh with marginal relief, standard deduction and 4% cess, with the caps applied for you.</li>
<li><b>HRA:</b> your exemption, with the 50% limit for Delhi, Mumbai, Chennai, Kolkata, Bengaluru, Hyderabad, Pune and Ahmedabad.</li>
<li><b>SIP goal:</b> the monthly SIP a goal needs, with a yearly step-up. You choose the return; we name no funds.</li>
<li><b>Home loan:</b> EMI, and how much an extra monthly payment saves.</li>
<li><b>Self-check tab:</b> 3 worked salaries run through the same formulas; all must say PASS.</li>
</ul>
<h2 id="buy">Price</h2><div class="grid">
<div class="card"><h3>This planner</h3><p class="price">{rupees(p['kit'])}</p><p class="note">One payment, no expiry. No subscription. {BY_MAIL}</p>{pay('kit', 'Buy the tax planner', TAX_ID, base)}</div>
<div class="card"><h3>All kits bundle</h3><p class="price">{rupees(p['bundle'])}</p><p class="note">Every kit in the shop, one payment. {BY_MAIL}</p>{pay('bundle', 'Buy the bundle', base=base)}</div>
</div>
<h2>Rules it follows</h2><div class="card"><p>Income-tax Act 2025 and Income-tax Rules 2026, re-checked on 10 Dec 2026 against incometaxindia.gov.in. For salaried residents.
Above ₹50 lakh the sheet warns you, because it does not add surcharge.</p>
<p class="note">A calculator, not tax, investment or legal advice. Check big decisions with a chartered accountant.</p></div>
</main>"""
    title = "Salary tax planner 2026-27: old vs new regime"
    desc = f"Old vs new tax regime for 2026-27 on your phone, with HRA, SIP goal and home-loan tabs. {rupees(p['kit'])} once, no expiry."
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Product", "name": "Salary Tax and SIP Planner 2026-27", "description": desc, "brand": {"@type": "Brand", "name": "Kalpa Labs"},
         "image": f"{base}/og.png", "offers": {"@type": "Offer", "price": str(p["kit"]), "priceCurrency": "INR", "url": f"{base}/{TAX_ID}/",
                                               "availability": "https://schema.org/PreOrder"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Kalpa exam kits", "item": base + "/"},
            {"@type": "ListItem", "position": 2, "name": "Tax and SIP Planner", "item": f"{base}/{TAX_ID}/"}]}]}
    return title, desc, body, ld


def _tap(pre):
    """Kalpa tap feedback (00-hq/design/tap.css + tap.js, copied into the shop folder by build()); pre ends in "/" or is ""."""
    return f'<link rel="stylesheet" href="{pre}tap.css"><script src="{pre}tap.js" defer></script>'


NOT_FOUND = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Page not found · Kalpa exam kits</title>__TAP__</head>
<body style="font:16px/1.5 system-ui,sans-serif;max-width:600px;margin:40px auto;padding:0 16px">
<h1>Page not found</h1><p><a href="/" style="display:inline-block;min-height:44px;line-height:44px">See all Kalpa exam kits</a></p></body></html>
"""


def build(out=DIST, base=None):
    base = (base or CFG["base"]).rstrip("/")
    out = pathlib.Path(out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    ds = on_sale()
    if out.resolve() == DIST.resolve():   # only the real shop build writes the checkout price list (tests build elsewhere)
        CATALOG.write_text(json.dumps(catalog(ds, base), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    pages = {"index.html": home_page(ds, base)} | {f"{d['id']}/index.html": kit_page(d, base) for d in ds}
    if tax_on_sale():
        pages[f"{TAX_ID}/index.html"] = tax_page(base)
    for path, (title, desc, body, ld) in pages.items():
        f = out / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(page(path, title, desc, body, ld, base), encoding="utf-8")
    (out / "404.html").write_text(NOT_FOUND.replace("__TAP__", _tap(_pre(base) + "/")), encoding="utf-8")
    for f in ("tap.css", "tap.js"):
        shutil.copy(ROOT / "00-hq" / "design" / f, out / f)
    shutil.copy(ROOT / "00-hq" / "site" / "og.png", out / "og.png")
    copy_fonts(out)
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    locs = "".join(f"<url><loc>{base}/{p.removesuffix('index.html')}</loc></url>" for p in pages)
    (out / "sitemap.xml").write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{locs}</urlset>\n', encoding="utf-8")
    (out / "llms.txt").write_text("# Kalpa exam kits\n\nOne-payment, no-expiry exam planners, trackers and date alerts by Kalpa Labs (Hyderabad).\n\n"
                                  + "".join(f"- [{d['short']} kit]({base}/{d['id']}/)\n" for d in ds)
                                  + (f"- [Salary Tax and SIP Planner 2026-27]({base}/{TAX_ID}/)\n" if tax_on_sale() else ""), encoding="utf-8")
    (out / "_headers").write_text("/*\n  X-Frame-Options: DENY\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: strict-origin-when-cross-origin\n"
                                  "  Permissions-Policy: camera=(), microphone=(), geolocation=()\n  Strict-Transport-Security: max-age=31536000\n", encoding="utf-8")
    return out, list(pages)


if __name__ == "__main__":
    o, ps = build(base=sys.argv[1] if len(sys.argv) > 1 else None)
    print(f"built {len(ps)} pages in {o}")
