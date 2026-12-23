"""Kit shop pages (A212): one sales page per exam kit + a home page, built from the engine's exam files.

The pitch is what the mock-test subscriptions do not sell: one payment, no expiry; a planner, a tracker and exam-date
alerts; Telugu for Telangana exams; free mock tests elsewhere linked as a companion; a free mini-kit for a Telegram follow.
Static HTML, strict CSP; the only scripts are the shared tap feedback and reviews.js (verified buyer reviews). Nothing goes online until Akhil says "go" (CLAUDE.md rule 9).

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
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 var(--f-body);overflow-wrap:anywhere;-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:3px;text-decoration-thickness:1px}
a:focus-visible,button:focus-visible,input:focus-visible{outline:3px solid var(--gold);outline-offset:2px;border-radius:var(--r-s)}
.wrap{max-width:720px;margin:0 auto;padding:0 20px}
main.wrap{padding-bottom:64px}
[id]{scroll-margin-top:16px}
.ic{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.75;stroke-linecap:round;stroke-linejoin:round}
/* quiet top bar: logo + name left, one link right */
.bar{background:var(--panel);border-bottom:1px solid var(--rule)}
.bar .wrap{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:56px}
.brand{display:inline-flex;align-items:center;gap:8px;min-height:44px;color:var(--fg);text-decoration:none;font-weight:700;font-size:var(--t-base,16px)}
.logo{width:28px;height:28px;flex:none}.logo .k1{fill:var(--accent)}.logo .k2{fill:var(--leaf)}.logo .k3{fill:var(--gold)}.logo .k4{fill:var(--bark)}
.barlink{display:inline-flex;align-items:center;min-height:44px;padding:0 4px;font-weight:600;font-size:var(--t-sm,14px);text-decoration:none}
.crumb{display:inline-flex;align-items:center;gap:4px;min-height:44px;margin-top:8px;font-size:var(--t-sm,14px);font-weight:600;text-decoration:none}
.crumb .ic{width:16px;height:16px}
/* type: 36 h1, 28 h2, 18 h3, 18 lead, 16 body, 14 small, 13 meta */
h1{font:400 var(--t-3xl,30px)/1.15 var(--f-display);margin:16px 0 8px;text-wrap:balance}
h2{font:400 var(--t-2xl,24px)/1.2 var(--f-display);margin:56px 0 12px;text-wrap:balance}
.first{margin-top:40px}
h3,.h3{font:700 var(--t-lg,18px)/1.3 var(--f-body);margin:0}
p{margin:12px 0}
.sub{margin:0;color:var(--muted)}
.lead{font-size:var(--t-lg,18px);margin:12px 0 0;max-width:62ch}
.prose{max-width:65ch}
.trust{display:flex;align-items:center;gap:8px;margin:16px 0 0;font-size:var(--t-sm,14px);font-weight:600;color:var(--ok)}
[lang=te]{font-family:"Noto Sans Telugu",var(--f-body)}
.te{font-family:"Noto Sans Telugu",var(--f-body);color:var(--muted);display:block;font-size:var(--t-sm,14px)}
.note{font-size:var(--t-sm,14px);color:var(--muted)}
/* cards only for things you can buy or act on */
.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);padding:20px;margin:16px 0;box-shadow:var(--shadow)}
.offer{margin-top:24px}
.ph{display:flex;align-items:flex-start;justify-content:space-between;gap:16px}
.ph .m{margin:4px 0 0;font-size:var(--t-sm,14px);color:var(--muted)}
.price{font:600 var(--t-3xl,30px)/1 var(--f-mono);font-variant-numeric:tabular-nums;color:var(--fg);margin:0;white-space:nowrap}
.price.sm{font-size:var(--t-2xl,24px)}
.offer .note{margin:12px 0 0}
ul.fine{list-style:none;margin:16px 0 0;padding:16px 0 0;border-top:1px solid var(--rule);font-size:var(--t-sm,14px);line-height:1.5;color:var(--muted)}
ul.fine li{margin:0 0 8px;max-width:65ch}ul.fine li:last-child{margin:0}ul.fine b{color:var(--fg);font-weight:600}
.prose+ul.fine{border-top:0;padding-top:0;margin-top:8px}
ul.ticks{list-style:none;padding:0;margin:16px 0 0}
ul.ticks li{display:flex;gap:12px;margin:12px 0;max-width:65ch}
ul.ticks li .ic{color:var(--ok);margin-top:2px}
ul.ticks.sm li{margin:8px 0;font-size:var(--t-base,16px)}
/* buttons: one filled primary per screen; everything else is a quiet link with a chevron */
.btn{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:52px;padding:12px 20px;border-radius:var(--r-m);border:1px solid var(--accent);background:var(--accent);color:var(--accent-fg);font:700 var(--t-base,16px)/1.2 var(--f-body);text-decoration:none;margin-top:16px;white-space:nowrap;transition:background-color .15s cubic-bezier(.2,.8,.2,1),transform .15s cubic-bezier(.2,.8,.2,1)}
@media (hover:hover){.btn:hover{background:color-mix(in srgb,var(--accent) 88%,var(--fg))}}
.btn:active{transform:scale(.98)}
.btn.alt,.quiet .btn{background:transparent;color:var(--accent)}
@media (hover:hover){.btn.alt:hover,.quiet .btn:hover{background:var(--soft)}}
.more{display:inline-flex;align-items:center;gap:4px;min-height:44px;margin-top:8px;font-weight:600;text-decoration:none}
.more .ic{width:18px;height:18px}
/* the 18+ tick before a Razorpay Payment Page link (A175) */
.buy{display:grid;grid-template-columns:24px 1fr;gap:8px 12px;align-items:center;margin-top:16px}
.agechk{width:24px;height:24px;margin:0;accent-color:var(--accent)}
.age{min-height:44px;display:flex;align-items:center;font-size:var(--t-sm,14px)}
.buy .pay,.buy .why{grid-column:1/-1}
.agechk:not(:checked)~.pay{opacity:.5;pointer-events:none}
.why{display:none;margin:0;font-size:var(--t-sm,14px);color:var(--muted)}
.agechk:not(:checked)~.why{display:block}
/* round 8: a not-yet-open notice is a plain line led by a small amber status dot, not a grey box (four grey boxes read as
   disabled controls) */
.soon{display:block;margin:16px 0 0;font-size:var(--t-sm,14px);color:var(--fg)}
.soon::before{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--warn);margin:0 8px 2px 0;vertical-align:middle}
.soon a{font-weight:600}
/* whole-row links: exams, notes */
.list{list-style:none;margin:16px 0 0;padding:0;background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);box-shadow:var(--shadow)}
.list li+li{border-top:1px solid var(--rule)}
.row{display:flex;align-items:center;gap:12px;min-height:72px;padding:12px 16px;color:var(--fg);text-decoration:none;transition:background-color .15s cubic-bezier(.2,.8,.2,1)}
@media (hover:hover){.row:hover{background:var(--soft)}}
.list li:first-child .row{border-radius:var(--r-m) var(--r-m) 0 0}.list li:last-child .row{border-radius:0 0 var(--r-m) var(--r-m)}.list li:only-child .row{border-radius:var(--r-m)}
.row:focus-visible{outline-offset:-3px}
.row .t{flex:1;min-width:0}
.row .t b{display:block;font-size:var(--t-base,16px);line-height:1.3}
.row .t span{display:block;margin-top:2px;font-size:var(--t-sm,14px);color:var(--muted)}
.row .p{font:600 var(--t-base,16px)/1 var(--f-mono);font-variant-numeric:tabular-nums}
.row .chev{color:var(--muted)}
/* links out (mock tests, official site) */
.links{list-style:none;margin:8px 0 0;padding:0}
.links li{border-top:1px solid var(--rule)}.links li:last-child{border-bottom:1px solid var(--rule)}
.links a{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:52px;font-weight:600;text-decoration:none}
/* official dates */
.dates{list-style:none;margin:8px 0 0;padding:0}
.dates li{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 16px;padding:12px 0;border-top:1px solid var(--rule)}
.dates li:last-child{border-bottom:1px solid var(--rule)}
.dates .ev{flex:1 1 200px}
.dates .dt{font:600 var(--t-sm,14px)/1.4 var(--f-mono);font-variant-numeric:tabular-nums;white-space:nowrap}
.badge{display:inline-block;font:500 var(--t-xs,13px)/1 var(--f-body);padding:6px 10px;border-radius:999px;border:1px solid var(--rule);white-space:nowrap;margin-left:8px;vertical-align:middle}
/* UI pass 23 Dec 2026: seven loud orange "NOT ANNOUNCED" pills read as alarms; not announced is the normal state, so it is quiet grey
   and only an official date gets colour */
.CONFIRMED{color:var(--ok);border-color:currentColor;font-weight:600}.EXPECTED{color:var(--warn);border-color:currentColor}.NOT_ANNOUNCED{color:var(--muted)}
/* footer: help line, one row of links, the legal lines */
footer{border-top:1px solid var(--rule);background:var(--panel);margin-top:32px;padding:24px 0 96px}  /* 96px: clear of the 64px Netlify badge (site-taps, 22 Dec 2026) */
footer .help{margin:0 0 8px;font-size:var(--t-sm,14px)}
.flinks{display:flex;flex-wrap:wrap;gap:0 20px;margin:0 0 8px}
.flinks a{display:inline-flex;align-items:center;min-height:44px;font-size:var(--t-sm,14px);font-weight:600;text-decoration:none}
footer .note{max-width:65ch;margin:12px 0 0}
.nw{white-space:nowrap}
/* older pages built on the same CSS (book lists) */
.hero{background:var(--hero);color:var(--hero-fg);padding:24px 0 16px}.hero h1{margin-top:0}.hero p{color:var(--hero-mute)}.hero a{color:var(--hero-fg)}
.vine{height:10px;background:var(--vine)}
.grid{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(min(100%,280px),1fr))}
.once{display:inline-block;background:var(--accent);color:var(--accent-fg);font-weight:700;border-radius:var(--r-s);padding:4px 10px;margin:8px 0}
.hero .once{color:var(--accent-fg)}.hero .te{color:var(--hero-mute)}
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


# CCPA dark-pattern guidelines 2023 (drip pricing) + launch-exposure row 10: say the shown price is the whole price.
FULL_PRICE = "The price shown is the full price: no extra charges at checkout."


# Risk reversal next to the price (22 Dec 2026 review; AMA review of 22 studies: lenient return terms lift purchases).
# Same promise as the Exam kits row of /refunds and the footer, so nothing new is promised here; fine() below prints it.

def fine(base, sub=True):
    """The buying terms under a price, as three short labelled lines instead of one grey paragraph (UI pass 23 Dec 2026:
    the reviewer found the price buried under nine lines of small print). Same promises as BY_MAIL, FULL_PRICE and the
    works-or-refund row of /refunds, so nothing new is promised."""
    rows = [("Delivery", BY_MAIL[0].lower() + BY_MAIL[1:]),
            ("Price", "the full price: no extra charges at checkout" + (", no subscription." if sub else ".")),
            ("Works or refund", "if a link fails or a formula is wrong, tell us within 7 days; we fix it within 48 hours or refund in full.")]
    return '<ul class="fine" id="terms">' + "".join(f"<li><b>{k}:</b> {v}</li>" for k, v in rows) + "</ul>"


def short_terms():
    """One line under a price card (round 7: the full terms in every card made the kit page 1.3 screens per card);
    the labelled lines of fine() sit once further down the page, under #terms."""
    return ('<p class="note">By email within 24 hours · the full price, no extra charges · works or refund within 7 days. '
            '<a class="nw" href="#terms">Buying terms</a></p>')


def BUNDLE_LINE():
    """Honest price anchor (22 Dec 2026 review): the bundle against today's real price of the same kits bought one by one.
    Not a 'was' price or a discount claim, so no 30-day price history is needed; it moves with shop.json and the kits on sale."""
    n, kit = len(on_sale()) + (1 if tax_on_sale() else 0), CFG["prices"]["kit"]
    return f"Every kit in the shop, one payment: {n} kits that cost {rupees(f"{n * kit:,}")} one by one."
BY_MAIL = "After you pay, the kit comes to the email you give on the payment page within 24 hours."  # Akhil, 10 Dec 2026: kits go out by email
AGE_LINE = "I am 18 or older, or I am the parent or guardian buying for a student under 18."

# Pro design pass 18 Dec 2026 (00-hq/design/PRO-PASS-2026-12-18.md): one icon style (24 px grid, 1.75 stroke, round caps,
# drawn for us in the Phosphor manner), a quiet top bar instead of the dark hero band, whole-row links with a chevron.
def _ic(d, cls=""):
    return f'<svg class="ic{(" " + cls) if cls else ""}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="{d}"/></svg>'


CHEV = _ic("M9 5.5l6.5 6.5L9 18.5", "chev")
BACK = _ic("M15 5.5L8.5 12l6.5 6.5")
TICK = _ic("M4.5 12.5l4.5 4.5L19.5 7")
OUT = _ic("M14 4.5h5.5V10M19.5 4.5L11 13M18 14v4.5a1 1 0 0 1-1 1H5.5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1H10")
# Kalpa Labs mark (the one on the home page), same on every Kalpa page header (UI pass 23 Dec 2026)
LOGO = ('<svg class="logo" viewBox="0 0 32 32" aria-hidden="true" focusable="false"><rect width="32" height="32" rx="9" fill="currentColor"/><path d="M16 25V14m0 3c-3-1-5-3.5-5-7 3 .3 5 2.3 5 5m0 2c3-1 5-3.5 5-7-3 .3-5 2.3-5 5" fill="none" stroke="var(--bg)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')


def topbar(base, right="notes"):
    """Logo + name left, one link right (free notes, or all kits on the notes pages)."""
    pre = _pre(base)
    link = (f'<a class="barlink" href="{pre}/notes/">Free notes</a>' if right == "notes" else
            f'<a class="barlink" href="{pre}/">All kits</a>')
    return (f'<header class="bar"><div class="wrap"><a class="brand" href="{pre}/">{LOGO}<span>Kalpa exam kits</span></a>'
            f'{link}</div></header>')


def crumb(href, label):
    return f'<a class="crumb" href="{href}">{BACK}{_h(label)}</a>'


def ticks(items, cls="ticks"):
    return f'<ul class="{cls}">' + "".join(f"<li>{TICK}<span>{x}</span></li>" for x in items) + "</ul>"


def row(href, name, meta, right=""):
    return (f'<li><a class="row" href="{href}"><span class="t"><b>{name}</b><span>{meta}</span></span>'
            f'{f"<span class=p>{right}</span>" if right else ""}{CHEV}</a></li>')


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


_NOTES = []


def _notes_ids():
    """Kits that have a free notes page (build_notes.py; loaded here, not at the top, because it imports this file)."""
    if _NOTES:
        return _NOTES[0]
    spec = importlib.util.spec_from_file_location("build_notes", HERE / "build_notes.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    _NOTES.extend([set(m.EXAMS), m])
    return _NOTES[0]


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
                f'<a class="btn pay" href="{_h(url)}" rel="noopener">{_h(label)}</a>'
                f'<p class="why">Tick the box above to buy.</p></div>')
    # Audit 17 Dec 2026 (UX 5): this used to send buyers to a Telegram channel that also said "opens soon" (a dead end).
    hear = ("Join the Telegram channel below to hear first." if CFG["telegram_url"] else
            f'Write to <a href="mailto:{SUPPORT}?subject=Tell%20me%20when%20kits%20open">{SUPPORT}</a> and we tell you the day it opens.')
    return f'<p class="soon">Payment page opens soon. {hear}</p>'


def pay_more(*a, **k):
    """pay() for the second offer on a page: while payments are closed, one short line instead of the full notice again."""
    out = pay(*a, **k)
    return '<p class="soon">Payment page opens soon.</p>' if 'class="soon"' in out else out


def mini(te):
    url = CFG["telegram_url"]
    line = f'<span class="te" lang="te">{TE["mini"]}</span>' if te else ""
    act = (f'<a class="btn alt" href="{_h(url)}" rel="noopener">Join Telegram, get the mini-kit</a>' if url else
           '<p class="soon">Telegram channel opens soon. The mini-kit is free: no payment, no sign-up form.</p>')
    return (f'<h2 id="free">Free mini-kit for a Telegram follow</h2><p class="prose">Follow the Kalpa exam channel and get the '
            f'free mini-kit: the full syllabus checklist and a countdown to the official date. One message a day at most, '
            f'leave any time.{line}</p>{act}')


def _pre(base):
    """Path part of the base address: "" at a domain root, "/kits" when the shop lives under another site."""
    path = base.split("://", 1)[-1].partition("/")[2].strip("/")
    return "/" + path if path else ""


def _origin(base):
    """https://host part of the base address (the privacy notice lives at the site root)."""
    scheme, _, rest = base.partition("://")
    return f"{scheme}://{rest.partition('/')[0]}"


RV_CSS = """
/* verified buyer reviews (22 Dec 2026): filled by reviews.js, hidden when none are shown */
.rv{margin:40px 0 0}.rv h2{margin-top:0}
.rv-sum{margin:0 0 12px;font-weight:600}
.rv-l{list-style:none;margin:0;padding:0}
.rv-i{border-top:1px solid var(--rule);padding:16px 0}
.rv-top{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px;margin:0}
.rv-s{color:var(--gold);letter-spacing:2px}
.rv-v{font-size:13px;font-weight:600;color:var(--ok)}
.rv-t{margin:8px 0 0;white-space:pre-line;max-width:65ch}
.rv-d{display:block;margin:4px 0 0;font-size:13px;color:var(--muted)}
.rv-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.rv-more{display:inline-flex;align-items:center;min-height:44px;margin:8px 0 0;padding:0 16px;border:1px solid var(--rule);border-radius:var(--r-m);background:var(--panel);color:var(--accent);font:600 var(--t-sm,14px) var(--f-body);cursor:pointer}
.rv .note a{display:inline-flex;align-items:center;min-height:44px}
"""


def reviews(product, base, label="Reviews from verified buyers"):
    """Verified buyer reviews (22 Dec 2026): an empty, hidden block that reviews.js fills from /reviews/api/<product> only when
    buyers have agreed to show reviews. No reviews shown = nothing on the page (no placeholder, no made-up text)."""
    hid = "rv-h-" + product.replace("/", "-")
    return (f'<section class="rv" id="reviews" data-reviews="{_h(product)}" aria-labelledby="{hid}" hidden><h2 id="{hid}">{_h(label)}</h2>'
            f'<p class="rv-sum"></p><ul class="rv-l"></ul><p class="note">Every review comes from a paid order, and every rating is shown, '
            f'low ones too. <a href="{_h(_origin(base))}/reviews-policy">How reviews work</a></p></section>')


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


# Keyboard users jump past the top bar (launch-exposure row 15, 22 Dec 2026).
SKIP_CSS = ".skip{position:absolute;left:8px;top:-80px;z-index:100;padding:12px 16px;min-height:44px;background:var(--panel,#fff);color:var(--ink,#111);border:2px solid var(--gold,#b8860b);border-radius:10px;font-weight:600;text-decoration:none}.skip:focus{top:8px}"


def page(path, title, desc, body, ld, base):
    url = base + "/" + path.removesuffix("index.html")
    style = "\n" + font_css(base) + E.TOKENS.read_text(encoding="utf-8") + CSS + SKIP_CSS + (RV_CSS if 'data-reviews="' in body else "")
    sha = "'sha256-" + base64.b64encode(hashlib.sha256(style.encode("utf-8")).digest()).decode() + "'"
    csp = (f"default-src 'none'; style-src {sha} 'self'; script-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; object-src 'none'")
    rel = "../" * path.count("/")   # relative, so the page finds the shop's own copy wherever the shop is served
    ldj = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h(title)}</title><meta name="description" content="{_h(desc)}">
<meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark"><link rel="canonical" href="{url}">
<link rel="icon" href="{rel}favicon.ico" sizes="32x32"><link rel="icon" href="{rel}favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="{rel}apple-touch-icon.png">
<meta property="og:title" content="{_h(title)}"><meta property="og:description" content="{_h(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{base}/og.png"><meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ldj}</script>
<style>{style}</style>{_tap(rel)}{f'<script src="{rel}reviews.js" defer></script>' if 'data-reviews="' in body else ""}</head><body>
<a class="skip" href="#main">Skip to content</a>
{body.replace('<main class="wrap">', '<main id="main" class="wrap">', 1)}
<footer><div class="wrap"><p class="help"><b>Questions, or a problem with your kit or payment?</b> Write to <a href="mailto:{SUPPORT}">{SUPPORT}</a>.</p>
<nav class="flinks" aria-label="More"><a href="{_pre(base)}/">All exam kits</a><a href="{_pre(base)}/notes/">Free notes</a><a href="{_h(_origin(base))}/privacy#kits">Privacy</a><a href="{_h(_origin(base))}/terms">Terms</a><a href="{_h(_origin(base))}/refunds">Refunds</a><a href="{_h(_origin(base))}/cookies">Cookies</a></nav>
<p class="note">Not an official product of any exam body; dates come only from official sites. No pass or rank promises.
Works-or-refund within 7 days: if the copy fails or a formula is wrong, we fix it within 48 h or refund in full.</p>
<p class="note">Under 18? A parent or guardian buys for you. We keep only the buyer's email and payment ID, use no trackers, and send no marketing to students under 18:
<a href="{_h(_origin(base))}/privacy#kits">privacy notice</a>.</p>
<p class="note">© 2026 Kalpa Labs, Hyderabad · <span class="nw">Udyam {UDYAM}</span></p></div></footer>
</body></html>
"""


def offer(d, base, kind="kit"):
    return {"@type": "Offer", "price": str(CFG["prices"][kind]), "priceCurrency": "INR", "url": f"{base}/{d['id']}/",
            "availability": "https://schema.org/PreOrder"}


def kit_page(d, base):
    te = "te" in d["languages"]
    n, ex = len(E.topics(d)), E.exam_date(d)
    p = CFG["prices"]
    pre = _pre(base)
    conf = sum(k["status"] == "CONFIRMED" for k in d["key_dates"])
    mock = CFG["mocks"].get(d["id"])
    # C10 (audit 17 Dec 2026): the Telegram reminders need the channel; until shop.json has it, the page promises only what
    # the tracker already does (a calendar reminder file made on the phone, and new official dates when it is opened online)
    alerts = ("a Telegram reminder 7 days before, the day before and on the day of each official date" if CFG["telegram_url"] else
              "a daily study reminder and the exam day in your phone calendar, and new official dates when you open the tracker online")
    t = lambda k: f'<span class="te" lang="te">{TE[k]}</span>' if te else ""
    dates = "".join(
        f'<li><span class="ev">{_h(k["event"])}{(f"<span class=te lang=te>{_h(k["event_te"])}</span>") if te and k.get("event_te") else ""}</span>'
        f'<span class="dt">{_h(k["date"]) if k.get("date") else ""}<span class="badge {k["status"]}">{"Official" if k["status"] == "CONFIRMED" else k["status"].replace("_", " ").capitalize()}</span></span></li>'
        for k in d["key_dates"])
    # 17 Dec 2026 (design polish tip 5): the full "Testbook SSC CGL free mock tests" wrapped to two lines at 390 px;
    # the link says what it does and the full name stays for screen readers
    mock_html = (f'<li><a href="{_h(mock["url"])}" rel="noopener" target="_blank" aria-label="Free mock tests: {_h(mock["title"])}">'
                 f'<span>Free mock tests</span>{OUT}</a></li>' if mock else "")
    syl = (CFG.get('syllabus_note', {}).get(d['id']) or 'built from the official syllabus' if d['id'] in CFG.get('official_checked', [])
           else 'with a syllabus list that is being re-checked against the official notice')
    buy = pay('kit', f"Buy the {d['short']} kit", d['id'], base)
    # Sales closed: the free notes are the one thing a visitor can start today, so they take the filled button
    notes = d["id"] in _notes_ids()
    # round 7 (23 Dec 2026): the filled notes button sat right under the price card and read as the kit's buy button,
    # so the free notes are now a "Free first" link just under the lead, above the price
    nlink = (f'<a class="more free1" href="{pre}/notes/{d["id"]}/"><span>Free first: read the {_h(d["short"])} memory notes</span>{CHEV}</a>'
             if notes else "")
    body = f"""{topbar(base)}<main class="wrap">{crumb(f"{pre}/", "All exam kits")}
<h1>{_h(d['short'])} exam kit</h1><p class="sub">{_h(d['name'])}{(' · <span lang=te>' + _h(d['name_te']) + '</span>') if te and d.get('name_te') else ''}</p>
<p class="lead">This kit is yours for good: a plan, a tracker and date alerts for {_h(d['short'])}, {syl} ({n} topics).</p>
{nlink}
<section class="card offer" id="buy" aria-labelledby="buy-h"><div class="ph"><div><h2 class="h3" id="buy-h">This kit</h2><p class="m">One payment, no expiry</p>{t('once')}</div>
<p class="price">{rupees(p['kit'])}</p></div>
{ticks(["Daily study planner in your phone calendar", "Tracker: tick topics, see % done", "Exam-date alerts"], "ticks sm")}
{buy}{short_terms()}</section>
{reviews(f"kits/{d['id']}", base)}
<h2>What you get</h2>{ticks([
    f"<b>Study planner:</b> a daily plan of {d['plan']['topics_per_day']} topics, with revisions on days {', '.join(map(str, d['plan']['revision_days']))}, in your phone calendar.{t('plan')}",
    f"<b>Tracker:</b> a Google Sheet copy plus a phone page; tick topics and see % done per subject.{t('track')}",
    f"<b>Exam-date alerts:</b> {alerts} ({CFG.get('dates_note', {}).get(d['id']) or (f'{conf} official dates so far; {_h(d['body'])} can still change them' if conf else 'no official date is out yet')}). We add or update a date when {_h(d['body'])} publishes it.{t('alert')}"])}
<section class="card offer quiet" aria-labelledby="bundle-h"><div class="ph"><div><h2 class="h3" id="bundle-h">All kits bundle</h2><p class="m">{BUNDLE_LINE()}</p></div>
<p class="price sm">{rupees(p['bundle'])}</p></div>{pay_more('bundle', 'Buy the bundle', base=base)}{short_terms()}</section>
<h2>Mock tests: use the free ones</h2><p class="prose">Mock-test passes stop working when they expire. We do not sell mock tests. Take free mocks wherever you like and log your scores in the kit's mock sheet.{t('mock')}</p>
<ul class="links">{mock_html}<li><a href="{_h(d['official_site'])}" rel="noopener" target="_blank"><span>Official site</span>{OUT}</a></li></ul>
<p class="note">The syllabus PDF comes from {_h(d['body'])}. {_h(CFG.get('papers_note', {}).get(d['id'], ''))} Kalpa is not linked to any mock-test company.</p>
{mini(te)}
<h2>Official dates in the kit</h2><ul class="dates">{dates}</ul>
<p class="note">Dates checked {_h(d['checked_on'])}. Official dates come from the official site and can still be changed by it; the rest are shown as not announced until they are.</p>
<h2>For coaching institutes</h2><p>{rupees(p['institute'])} a copy, at least {p['institute_min']} copies, each with the student's name.</p>{pay_more('institute', 'Order for an institute')}
<h2>Buying terms</h2>{fine(base)}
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
    pre = _pre(base)
    rows = "".join(row(f"{pre}/{d['id']}/", _h(d["short"]), f'{len(E.topics(d))} topics{" · Telugu + English" if "te" in d["languages"] else ""}',
                       rupees(p["kit"])) for d in ds)
    if tax_on_sale():
        rows += row(f"{pre}/{TAX_ID}/", "Salary Tax and SIP Planner 2026-27", "Old vs new regime · not an exam kit", rupees(p["kit"]))
    body = f"""{topbar(base)}<main class="wrap">
<h1>Kalpa exam kits</h1>
<p class="lead">Planner, tracker and exam-date alerts for Telangana and central government exams, Telugu first.</p>
<p class="trust">{TICK}<span>One payment, no expiry · {rupees(p['kit'])} a kit</span></p><span class="te" lang="te">{TE['once']}</span>
<figure class="kshow"><picture><source srcset="/v2/kit-tracker-tgpsc-dark.webp" media="(prefers-color-scheme: dark) and (max-width: 0px)"><img src="/v2/kit-tracker-tgpsc.webp" width="336" height="696" alt="The kit's study tracker on a phone for TGPSC Group 2: a place to add your exam date, a 25-minute study timer and today's topics"></picture><figcaption>Every kit comes with a tracker like this: today's topics, revision rounds and a countdown to your exam.</figcaption></figure>
<h2 class="first">Pick your exam</h2><ul class="list">{rows}</ul>
<p class="prose">Mock-test apps sell tests by the month. We sell the plan: what to study each day, what to revise, and a reminder when the official date is out. Pair it with any free mock test.</p>
<a class="more" href="{pre}/notes/">Free memory notes for {len({v[0] for v in _NOTES[1].EXAMS.values()} if _notes_ids() else ())} exams{CHEV}</a>
<h2 id="buy">Prices</h2><p class="prose"><b>One kit: {rupees(p['kit'])}.</b> One payment, no expiry.</p>{fine(base)}
<section class="card offer quiet" aria-labelledby="bundle-h"><div class="ph"><div><h3 id="bundle-h">All kits bundle</h3><p class="m">{BUNDLE_LINE()}</p></div>
<p class="price">{rupees(p['bundle'])}</p></div>{pay('bundle', 'Buy the bundle', base=base)}</section>
<h3>Institutes</h3><p>{rupees(p['institute'])} a copy, at least {p['institute_min']} copies.</p>{pay_more('institute', 'Order for an institute')}
{reviews("kits/bundle", base, "Bundle reviews from verified buyers")}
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
    pre = _pre(base)
    body = f"""{topbar(base)}<main class="wrap">{crumb(f"{pre}/", "All kits")}
<h1>Salary Tax and SIP Planner 2026-27</h1>
<p class="lead">Old or new tax regime: see which one costs you less, in rupees, on your phone.</p>
<span class="te" lang="te">పాత లేదా కొత్త పన్ను విధానం: మీకు ఏది తక్కువో రూపాయల్లో చూడండి.</span>
<section class="card offer" id="buy" aria-labelledby="buy-h"><div class="ph"><div><h2 class="h3" id="buy-h">This planner</h2><p class="m">One payment, no expiry</p></div>
<p class="price">{rupees(p['kit'])}</p></div>
{ticks(["Old vs new regime, side by side", "HRA, SIP goal and home-loan tabs", "A self-check tab with 3 worked salaries"], "ticks sm")}
{pay('kit', 'Buy the tax planner', TAX_ID, base)}{short_terms()}</section>
{reviews(f"kits/{TAX_ID}", base)}
<h2>What you get</h2><p class="prose">A Google Sheet you copy to your own Drive. Type your salary and the deductions you really have, and it shows both regimes side by side for tax year 2026-27.</p>
{ticks(["<b>Old vs new regime:</b> slabs, the rebate up to ₹12 lakh with marginal relief, standard deduction and 4% cess, with the caps applied for you.",
        "<b>HRA:</b> your exemption, with the 50% limit for Delhi, Mumbai, Chennai, Kolkata, Bengaluru, Hyderabad, Pune and Ahmedabad.",
        "<b>SIP goal:</b> the monthly SIP a goal needs, with a yearly step-up. You choose the return; we name no funds.",
        "<b>Home loan:</b> EMI, and how much an extra monthly payment saves.",
        "<b>Self-check tab:</b> 3 worked salaries run through the same formulas; all must say PASS."])}
<section class="card offer quiet" aria-labelledby="bundle-h"><div class="ph"><div><h2 class="h3" id="bundle-h">All kits bundle</h2><p class="m">{BUNDLE_LINE()}</p></div>
<p class="price sm">{rupees(p['bundle'])}</p></div>{pay_more('bundle', 'Buy the bundle', base=base)}{short_terms()}</section>
<h2>Rules it follows</h2><p class="prose">Income-tax Act 2025 and Income-tax Rules 2026, re-checked on 10 Dec 2026 against incometaxindia.gov.in. For salaried residents.
Above ₹50 lakh the sheet warns you, because it does not add surcharge.</p>
<p class="note">A calculator, not tax, investment or legal advice. Check big decisions with a chartered accountant.</p>
<h2>Buying terms</h2>{fine(base)}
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


ICONS = ("favicon.ico", "favicon.svg", "apple-touch-icon.png")   # the site's own icon trio (00-hq/site), SEO row 21


def copy_icons(out):
    """Ship the Kalpa icons inside the shop folder, so page() links them relatively (same origin, CSP img-src 'self')."""
    for f in ICONS:
        shutil.copy(ROOT / "00-hq" / "site" / f, pathlib.Path(out) / f)


def _tap(pre):
    """Kalpa tap feedback (00-hq/design/tap.css + tap.js, copied into the shop folder by build()); pre ends in "/" or is ""."""
    return f'<link rel="stylesheet" href="{pre}tap.css"><script src="{pre}tap.js" defer></script><link rel="stylesheet" href="/v2/kalpa-v2.css"><link rel="stylesheet" href="/kui/kalpa-ui.css">'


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
    shutil.copy(HERE / "reviews.js", out / "reviews.js")   # verified buyer reviews on the shop pages (22 Dec 2026)
    copy_icons(out)
    shutil.copy(ROOT / "00-hq" / "site" / "og.png", out / "og.png")
    copy_fonts(out)
    _notes_ids(); _, notes = _NOTES[1].build(out, base)   # kit pages and the footer link to the free notes: build them alongside
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n", encoding="utf-8")
    locs = "".join(f"<url><loc>{base}/{p.removesuffix('index.html')}</loc></url>" for p in [*pages, *notes])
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
