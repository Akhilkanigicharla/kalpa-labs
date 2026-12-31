"""BotBhai add-on offer pages for the Kalpa site (task 10 Dec 2026; research in 01-botbhai/docs/ADDONS.md).

Builds 00-hq/site/botbhai/add-ons/ (hub) + one page per add-on from docs/sales/prices.json, so every rupee
figure on a page comes from prices.json. An add-on whose "approved" flag is false prints "Ask us for the price"
instead of its proposed price, so the pages are safe to merge before Akhil says yes.

  python3 01-botbhai/botbhai/tools/addon_pages.py          # write the pages
  python3 01-botbhai/botbhai/tools/addon_pages.py --check  # exit 1 if the committed pages are out of date
"""
import base64, hashlib, html, json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
PRICES = ROOT / "01-botbhai/docs/sales/prices.json"
TOKENS = ROOT / "00-hq/design/tokens.css"
OUT = ROOT / "00-hq/site/botbhai/add-ons"
BASE = "https://kalpalabs.dpdns.org"
HUB = "/botbhai/add-ons/"
SLUGS = ("starter-pack", "win-back", "annual-plan", "website-glow-up"); OFFERED = ("starter", "lite", "standard")   # OFFERED: plans the BotBhai page sells
ASK = "Ask us for the price"
# Kalpa Labs mark (the one on the home page), same on every Kalpa page header (UI pass 23 Dec 2026)
LOGO = ('<svg viewBox="0 0 32 32" aria-hidden="true" focusable="false"><rect width="32" height="32" rx="9" fill="currentColor"/><path d="M16 25V14m0 3c-3-1-5-3.5-5-7 3 .3 5 2.3 5 5m0 2c3-1 5-3.5 5-7-3 .3-5 2.3-5 5" fill="none" stroke="var(--bg)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>')
TICK = ('<svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" '
        'stroke-linejoin="round"><path d="M20 6L9 17l-5-5"/></svg>')
CHEV = ('<svg class="chev" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.75" '
        'stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>')


def rupees(n):
    """Indian digit grouping: 14990 -> ₹14,990, 149900 -> ₹1,49,900."""
    s = str(int(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ",".join(parts) + "," + tail
    return "₹" + s


def esc(s):
    return html.escape(s, quote=True)


CSS_PAGE = """
@font-face{font-family:"Rozha One";src:url(/fonts/rozha-one-latin-400-normal.woff) format("woff");font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-400-normal.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-600-normal.woff) format("woff");font-weight:600;font-display:swap}
@font-face{font-family:"Anek Latin";src:url(/fonts/anek-latin-latin-700-normal.woff) format("woff");font-weight:700;font-display:swap}
@font-face{font-family:"Anek Telugu";src:url(/fonts/anek-telugu-telugu-400-normal.woff) format("woff");font-display:swap;unicode-range:U+0951-0952,U+0964-0965,U+0C00-0C7F,U+1CDA,U+1CF2,U+200C-200D,U+25CC}
*{box-sizing:border-box}
/* keeps anything scrolled into view clear of the free-plan host badge in the bottom-right corner (64 px) */
html{scroll-padding-bottom:80px}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 var(--f-body);overflow-wrap:anywhere}
a{color:var(--accent)}
a:focus-visible{outline:3px solid var(--gold);outline-offset:3px}
.wrap{max-width:720px;margin:0 auto;padding:0 20px}
.bar{background:var(--panel);border-bottom:1px solid var(--rule)}
.bar .wrap{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:64px}
.brand{display:flex;align-items:center;gap:8px;min-height:44px;color:var(--fg);text-decoration:none;font:400 var(--t-xl,20px) var(--f-display)}
.brand svg{width:30px;height:30px;flex:none}
.back{display:inline-flex;align-items:center;gap:6px;min-height:44px;font-weight:600;font-size:var(--t-sm,14px);text-decoration:none}
.back::before{content:"";width:7px;height:7px;border:solid currentColor;border-width:0 0 2px 2px;transform:rotate(45deg)}
.head{padding:32px 0 8px}
h1{font:400 clamp(32px,8vw,40px)/1.15 var(--f-display);margin:0 0 12px}
.lead{font-size:var(--t-lg,18px);line-height:1.5;color:var(--muted);margin:0 0 4px;max-width:44ch}
.te{font-family:"Anek Telugu",var(--f-body);display:block;font-size:var(--t-base,16px);color:var(--muted)}
main{padding-bottom:48px}
h2{font:400 var(--t-2xl,24px)/1.2 var(--f-display);margin:40px 0 12px}
h3{font-size:var(--t-lg,18px);line-height:1.3;margin:0}
p{margin:0 0 8px}
.card{background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);padding:20px;margin:20px 0;box-shadow:var(--shadow)}
.price{font:650 var(--t-4xl,36px)/1.05 var(--f-display);letter-spacing:-.03em;font-variant-numeric:tabular-nums;margin:0 0 4px}
.price.ask{font:600 var(--t-xl,20px)/1.3 var(--f-body)}.note{font-size:var(--t-sm,14px);color:var(--muted)}
.btn{display:flex;align-items:center;justify-content:center;min-height:48px;padding:0 20px;border-radius:999px;background:var(--accent);color:var(--accent-fg);font-weight:600;text-decoration:none;margin-top:16px;text-align:center;white-space:nowrap;transition:background-color .15s cubic-bezier(.2,.8,.2,1),transform .15s cubic-bezier(.2,.8,.2,1)}
@media (hover:hover){.btn:hover{background:color-mix(in srgb,var(--accent) 88%,var(--fg))}}
.more{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin-top:8px;font-weight:600;text-decoration:none}
.more::after{content:"";width:7px;height:7px;border:solid currentColor;border-width:2px 2px 0 0;transform:rotate(45deg)}
@media (hover:hover){.more:hover,.back:hover{text-decoration:underline;text-underline-offset:4px}}
/* hub: each add-on is one tappable row (the whole card is the link), not a card with a button inside */
.list{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.item{display:grid;grid-template-columns:1fr auto;align-items:end;gap:4px 16px;padding:20px;background:var(--panel);border:1px solid var(--rule);border-radius:var(--r-m);color:var(--fg);text-decoration:none;transition:border-color .15s cubic-bezier(.2,.8,.2,1)}
@media (hover:hover){.item:hover{border-color:var(--accent)}.item:hover h3{color:var(--accent)}}
.item h3{grid-column:1/-1}.item p{grid-column:1/-1;margin:0;color:var(--muted);font-size:var(--t-base,16px);line-height:1.5}
.item .amt{grid-column:1;font-weight:600;font-variant-numeric:tabular-nums;margin-top:4px;line-height:1.4}
.item .amt small{font-weight:400;color:var(--muted);font-size:var(--t-sm,14px)}
/* UI pass 23 Dec 2026: the row says what a tap does ("Details") next to the price, instead of a lone chevron */
.item .chev{width:18px;height:18px}.item .go{grid-column:2;display:inline-flex;align-items:center;gap:2px;font-weight:600;font-size:var(--t-sm,14px);color:var(--accent);line-height:1.4}
ul.ticks{list-style:none;padding:0;margin:0;display:grid;gap:12px}
ul.ticks li{display:grid;grid-template-columns:20px 1fr;gap:12px;align-items:start}
ul.ticks svg{width:20px;height:20px;margin-top:2px;color:var(--accent)}
ol.steps{list-style:none;padding:0;margin:0;counter-reset:s;display:grid;gap:12px}
ol.steps li{counter-increment:s;display:grid;grid-template-columns:28px 1fr;gap:12px;align-items:start}
ol.steps li::before{content:counter(s);width:28px;height:28px;border-radius:50%;display:grid;place-items:center;border:1.5px solid var(--accent);color:var(--accent);font-weight:600;font-size:var(--t-sm,14px);font-variant-numeric:tabular-nums}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:var(--t-sm,14px)}
th,td{border-top:1px solid var(--rule);padding:10px 8px;text-align:left;vertical-align:top}
th{font-weight:600;font-size:var(--t-sm,14px);color:var(--muted)}
td.n{font-variant-numeric:tabular-nums;white-space:nowrap}
details{border-bottom:1px solid var(--rule)}
details:first-of-type{border-top:1px solid var(--rule)}
summary{cursor:pointer;min-height:52px;display:flex;align-items:center;justify-content:space-between;gap:16px;padding:8px 0;font-weight:600;list-style:none}
summary::-webkit-details-marker{display:none}
summary::after{content:"+";font:400 var(--t-2xl,24px)/1 var(--f-display);color:var(--accent);transition:transform .15s cubic-bezier(.2,.8,.2,1)}
details[open] summary::after{transform:rotate(45deg)}
details p{margin:0;padding:0 0 16px;color:var(--muted)}
.end{margin-top:40px}
.end h3{margin:0 0 8px}.end .btn{margin-top:16px}
.after{margin-top:16px}
footer{border-top:1px solid var(--rule);background:var(--panel);padding:24px 0 calc(80px + env(safe-area-inset-bottom))}
footer ul{list-style:none;margin:0 0 8px;padding:0;display:flex;flex-wrap:wrap;gap:0 20px}
footer ul a{display:inline-flex;align-items:center;min-height:44px;font-weight:600;color:var(--fg);text-decoration:none}
footer .note{margin:8px 0 0;max-width:65ch}.nw{white-space:nowrap}
.head .te{margin-top:12px;padding-left:12px;border-left:2px solid var(--rule);line-height:1.6}
footer .note a{white-space:nowrap}
@media (prefers-reduced-motion:reduce){.btn,.item,summary::after{transition:none}}
"""


def load():
    p = json.loads(PRICES.read_text())
    tiers = {t["id"]: t for t in p["tiers"]}
    return p, tiers, p["addons"]


def offers(p, tiers, a):
    """The four add-ons. Only built features and today's channels (no BotBhai WhatsApp number exists yet)."""
    starter = tiers[a["starter_pack"]["tier"]]
    wb, gl, an = a["win_back"], a["website_glow_up"], a["annual_plan"]
    pay, get = an["pay_months"], an["get_months"]
    shown = [t for t in an["tiers"] if t in OFFERED]   # 24 Dec 2026: prices.json also holds Pro, which no public page sells
    annual_rows = [(tiers[t]["name"], tiers[t]["monthly"] * get, tiers[t]["monthly"] * pay, tiers[t]["monthly"] * (get - pay)) for t in shown]
    say = lambda ts, w: (lambda n: ", ".join(n[:-1]) + f" {w} " + n[-1] if len(n) > 1 else n[0])([tiers[t]["name"] for t in ts])
    plans, either, included = say(shown, "and"), say(shown, "or"), say(inc := [t for t in wb["included_in"] if t in OFFERED], "and") + (" plans" if len(inc) > 1 else " plan")

    def price(item, amount, unit):
        return (rupees(amount), unit) if item.get("approved") else (None, unit)

    return {
        "starter-pack": dict(
            name="Starter pack", h1="BotBhai Starter pack",
            title="BotBhai Starter pack: WhatsApp link, QR poster, Google",
            desc=f"A one-time {rupees(starter['setup'])} pack for salons, gyms and real estate agents: a WhatsApp chat link, a counter QR poster, quick replies and a Google Business Profile tidy-up.",
            lead="Make it easy for walk-ins and Google searchers to reach you, in one visit. One payment, no monthly fee.",
            te="ఒకేసారి చెల్లింపు, నెలవారీ ఫీజు లేదు.",
            price=price(a["starter_pack"], starter["setup"], "one time, no monthly fee"),
            card="WhatsApp chat link, QR poster for your counter, quick replies and a Google profile tidy-up.",
            gets=["A chat link that opens a WhatsApp chat with your own business number, for your Instagram bio, Google profile and visiting card.",
                  "A print-ready QR poster for your counter (A4 and A5 PDF). Customers scan it and the chat opens with your number.",
                  "Eight ready-made quick replies for your WhatsApp Business app: prices, timings, location, how to book. In English, Telugu or Hindi.",
                  "A tidy-up of your Google Business Profile: category, hours, services, description, photos and your WhatsApp link."],
            needs=["Your WhatsApp Business number, price list and timings.",
                   "20 minutes with you on your phone, so you stay in charge of your own WhatsApp and Google accounts. We never ask for your password."],
            steps=["You share your number, prices and timings.",
                   "We make the link, the poster and the quick replies, and send them to you to check.",
                   "We sit with you for 20 minutes to add the quick replies and update your Google profile together.",
                   "Ready within 3 working days of getting your details."],
            faq=[("Do I need the BotBhai bot for this?", "No. The Starter pack works on its own. If you later want a bot that answers and books for you, the pack's link and poster keep working with it."),
                 ("Who prints the poster?", "You get the print-ready file. Any local print shop can print it; printing costs are yours."),
                 ("Will you take over my Google profile?", "No. We make the changes with you on your own phone. You keep full control and we never ask for your password.")]),
        "win-back": dict(
            name="Win-back campaign", h1="Win back old customers",
            title="BotBhai win-back: bring old customers back",
            desc="A win-back campaign for salons, gyms and real estate agents: we pick past customers who agreed to hear from you and write an offer in their language.",
            lead="Most businesses have a phone full of customers who stopped coming. One friendly offer brings some of them back.",
            te="పాత కస్టమర్లను తిరిగి రప్పించండి.",
            price=price(wb, wb.get("price", 0), "per campaign"),
            card="One friendly offer message to past customers who agreed to hear from you, with a result count after 7 days.",
            gets=["A list of past customers who gave you their number and have not visited for 60 days or more. Anyone who asked not to be messaged is left out.",
                  "One offer message written for your business, in English, Telugu or Hindi, with your offer and how to book.",
                  "Broadcast lists set up with you in your own WhatsApp Business app, ready for you to send. WhatsApp does not charge for these broadcasts.",
                  "A short result after 7 days: how many replied and how many booked."],
            needs=["Your customer list (from your register, phone contacts or billing app) and the offer you want to give.",
                   "Your OK on the message before anything is sent. You press send yourself."],
            steps=["You choose the offer, for example 20% off this week.",
                   "We clean the list and write the message. You check it.",
                   "We set up the broadcast lists with you; you send on the day you pick.",
                   "After 7 days we count replies and bookings and share the result."],
            faq=[("Will customers who never signed up get the message?", "No. We only use customers who gave you their number, and WhatsApp itself only delivers broadcasts to people who saved your number. Every message tells people how to stop getting offers."),
                 ("How many people can it reach?", "WhatsApp allows up to 256 people in each broadcast list, and you can make several lists. WhatsApp may also limit how many broadcasts some accounts send in a month, so we plan the lists around that."),
                 ("I'm on a BotBhai plan. Do I pay extra?", f"No. Opt-in win-back offers are already part of the {included}.")]),
        "annual-plan": dict(
            name="Annual plan", h1="BotBhai annual plan: pay 10 months, get 12",
            title="BotBhai annual plan: pay for 10 months, get 12",
            desc=f"Pay for a BotBhai plan once a year and get {get - pay} months free. Yearly prices for {plans}, after your free 14-day pilot.",
            lead=f"Prefer one payment a year? Pay for {pay} months and get {get}. No reminders, no monthly bills.",
            te=f"{pay} నెలలు చెల్లించండి, {get} నెలలు వాడండి.",
            price=(f"{get - pay} months free", "on any monthly plan, paid yearly") if an.get("approved") else (None, "paid yearly"),
            card=f"Pay for {pay} months, use BotBhai for {get}. For {plans}.",
            table=annual_rows,
            gets=["The same plan and features as paying monthly.",
                  "One payment a year instead of twelve.",
                  "The one-time setup fee stays the same, split 50% on signing and 50% at go-live."],
            needs=["Your free 14-day pilot first. You choose a yearly plan only after you have seen BotBhai work for your business."],
            steps=["Try BotBhai free for 14 days.", f"Pick {either}.", "Choose yearly billing and pay once for the year."],
            faq=[("Can I start on monthly and switch to yearly later?", "Yes. Tell us before your next monthly bill and we start the yearly plan from then."),
                 ("Is there a lock-in on monthly plans?", "No. Monthly plans have no lock-in. The yearly plan is simply a way to pay less if you already know you want BotBhai all year."), ("Can I get money back if I stop a yearly plan early?", "Yes, in full, if you ask within 7 days of paying. After 7 days there is no refund, and BotBhai keeps working until the end of the year you paid for. If the service doesn't work as agreed, your rights under the law stay the same.")]),
        "website-glow-up": dict(
            name="Website glow-up", h1="Website glow-up for your business",
            title="Website glow-up: your old site, rebuilt fast for phones",
            desc="We rebuild your business's old website into one fast page that looks good on phones, using only your own text, photos and logo. See a before and after first.",
            lead="Most customers open your website on a phone. We rebuild your old site into one fast, clean page from your own text and photos.",
            te="మీ పాత వెబ్‌సైట్‌ను ఫోన్‌లో బాగా కనిపించేలా మళ్లీ తయారు చేస్తాం.",
            price=price(gl, gl.get("price", 0), "one time, per website"),
            card="Your old website rebuilt into one fast page for phones, with a before and after first.",
            gets=["One fast page built from your own text, photos and logo, in the Kalpa design, light and dark.",
                  "A before and after at phone, tablet and computer sizes, so you see the change before you decide.",
                  "Google basics done: page title, description, your business details for Google, and a share picture.",
                  "Hidden location and camera details removed from every photo before it goes on the page.",
                  "The finished files, and help putting them on your own website address."],
            needs=["A short signed permission that the text, photos and logo are yours to use.",
                   "Your current website address, and any new photos or text you want on the page."],
            steps=["You sign the permission and send your text, photos and logo.",
                   "We build the new page and show you the before and after.",
                   "You ask for changes, then we help put it live on your own address.",
                   "Before and after ready within 5 working days of getting your files."],
            faq=[("Will you copy another business's website?", "Never. We use only what you own and send us, and the page is built from scratch."),
                 ("Can I stop halfway?", "Yes. You can withdraw your permission any time; we stop work and delete your files within 30 days."),
                 ("Does it include a booking bot?", "Not on its own. If you also take a BotBhai plan, the bot's chat can sit on the new page.")]),
    }


def style_hash(style):
    return "'sha256-" + base64.b64encode(hashlib.sha256(style.encode("utf-8")).digest()).decode() + "'"


# Keyboard users jump past the top bar (launch-exposure row 15, 22 Dec 2026).
SKIP_CSS = ".skip{position:absolute;left:8px;top:-80px;z-index:100;padding:12px 16px;min-height:44px;background:var(--panel,#fff);color:var(--ink,#111);border:2px solid var(--gold,#b8860b);border-radius:10px;font-weight:600;text-decoration:none}.skip:focus{top:8px}"


def page(path, title, desc, h1, te, lead, body, ld):
    style = TOKENS.read_text().strip() + "\n" + CSS_PAGE + SKIP_CSS
    url = BASE + path
    back = "" if path == HUB else f'<a class="back" href="{HUB}">All add-ons</a>'
    csp = (f"default-src 'none'; style-src {style_hash(style)} 'self'; script-src 'self'; img-src 'self'; font-src 'self'; connect-src 'self'; "
           "base-uri 'none'; form-action 'none'; object-src 'none'")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title><meta name="description" content="{esc(desc)}">
<meta http-equiv="Content-Security-Policy" content="{csp}"><meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="color-scheme" content="light dark"><link rel="canonical" href="{url}">
<link rel="icon" href="/favicon.ico" sizes="32x32"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta property="og:title" content="{esc(title)}"><meta property="og:site_name" content="Kalpa Labs"><meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}/og.png"><meta property="og:type" content="website">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{style}</style>
<link rel="stylesheet" href="/tap.css"><script src="/tap.js" defer></script><link rel="stylesheet" href="/v2/kalpa-v2.css"><link rel="stylesheet" href="/kui/kalpa-ui.css"></head><body>
<a class="skip" href="#main">Skip to content</a>
<header class="bar"><div class="wrap"><a class="brand" href="/">{LOGO}Kalpa Labs</a>{back}</div></header>
<main id="main" class="wrap">
<div class="head"><h1>{esc(h1)}</h1>
<p class="lead">{esc(lead)}</p><span class="te" lang="te">{esc(te)}</span></div>
{body}
</main>
<footer><div class="wrap"><ul aria-label="Footer"><li><a href="/">Kalpa Labs home</a></li><li><a href="{HUB}">All add-ons</a></li><li><a href="/privacy">Privacy notice</a></li><li><a href="/terms">Terms</a></li><li><a href="/refunds">Refunds</a></li><li><a href="/cookies">Cookies</a></li></ul>
<p class="note">Questions or help: <a href="mailto:hustlerlobo29@gmail.com">hustlerlobo29@gmail.com</a>. We use your number only to reply to your request.</p>
<p class="note">BotBhai is for salons, gyms and real estate agents.</p>
<p class="note">© 2026 Kalpa Labs, Hyderabad · <span class="nw">Udyam UDYAM-TS-02-0382711</span></p></div></footer>
</body></html>
"""


def price_block(o):
    amount, unit = o["price"]
    if amount is None:
        return f'<p class="price ask">{ASK}</p><p class="note">{esc(unit.capitalize())}. Ask us in the form and Akhil replies with the price.</p>'
    return f'<p class="price">{esc(amount)}</p><p class="note">{esc(unit.capitalize())}. The price shown is the full price: no extra charges.</p>'


def price_line(o):
    """One line for the hub rows: the amount and its unit, or the ask line for a proposal."""
    amount, unit = o["price"]
    if amount is None:
        return f'<span class="amt">{ASK}</span>'
    return f'<span class="amt">{esc(amount)} <small>{esc(unit)}</small></span>'


def cta(slug, o):
    # 17 Dec 2026 (design polish tip 5): "Ask about the Win-back campaign" wrapped at 390 px; the page's own heading
    # already names the add-on, the label stays one line and the full name stays for screen readers
    return f'<a class="btn" href="/botbhai/?addon={slug}#signup" aria-label="Ask about this add-on: {esc(o["name"])}">Ask about this add-on</a>'


def org():
    return {"@type": "Organization", "name": "Kalpa Labs", "url": BASE + "/", "logo": BASE + "/og.png"}


def offer_page(slug, o):
    path = f"{HUB}{slug}/"
    lis = lambda xs: "".join(f"<li>{esc(x)}</li>" for x in xs)
    ticks = lambda xs: "".join(f"<li>{TICK}<span>{esc(x)}</span></li>" for x in xs)
    table = ""
    if o.get("table"):
        rows = "".join(f'<tr><td>{esc(n)}</td><td class="n">{rupees(full)}</td><td class="n">{rupees(paid)}</td><td class="n">{rupees(save)}</td></tr>'
                       for n, full, paid, save in o["table"])
        table = ('<h2>Yearly prices</h2><div class="scroll"><table><thead><tr><th scope="col">Plan</th><th scope="col">12 months monthly</th>'
                 f'<th scope="col">Yearly</th><th scope="col">You save</th></tr></thead><tbody>{rows}</tbody></table>'
                 '</div><p class="note">Setup fee is separate and paid once.</p>') if o["price"][0] else ""
    faq = "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in o["faq"])
    # pro pass 18 Dec 2026: price and the one button first, then the details as plain text (no card in a card),
    # one closing card with the same button and a quiet text link
    body = (f'<div class="card">{price_block(o)}{cta(slug, o)}</div>{table}'
            f'<h2>What you get</h2><ul class="ticks">{ticks(o["gets"])}</ul>'
            f'<h2>What we need from you</h2><ul class="ticks">{ticks(o["needs"])}</ul>'
            f'<h2>How it works</h2><ol class="steps">{lis(o["steps"])}</ol>'
            f'<h2>Questions</h2>{faq}'
            f'<div class="card end"><h3>Want this for your business?</h3><p class="note">Leave your name and WhatsApp number. Akhil replies personally.</p>{cta(slug, o)}'
            f'<a class="more" href="/">See what BotBhai does</a></div>')
    svc = {"@type": "Service", "name": o["name"], "description": o["desc"], "provider": org(), "areaServed": "Hyderabad, India",
           "url": BASE + path}
    amount = o["price"][0]
    if amount and amount.startswith("₹"):
        svc["offers"] = {"@type": "Offer", "price": amount[1:].replace(",", ""), "priceCurrency": "INR"}
    crumbs = {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "BotBhai add-ons", "item": BASE + HUB},
        {"@type": "ListItem", "position": 2, "name": o["name"], "item": BASE + path}]}
    ld = {"@context": "https://schema.org", "@graph": [svc, crumbs]}
    return page(path, o["title"], o["desc"], o["h1"], o["te"], o["lead"], body, ld)


def hub_page(os_):
    # pro pass 18 Dec 2026: each add-on is one tappable row (the whole row is the link, with a chevron)
    rows = "".join(f'<li><a class="item" href="{HUB}{s}/"><h3>{esc(o["name"])}</h3><p>{esc(o["card"])}</p>{price_line(o)}<span class="go">Details{CHEV}</span></a></li>'
                   for s, o in os_.items())
    body = (f'<h2>Pick an add-on</h2><ul class="list">{rows}</ul>'
            '<p class="note after">These help on their own or next to a BotBhai plan. Every BotBhai plan starts with a free '
            '14-day pilot, and nothing is billed before you say yes. The price shown is the full price: no extra charges.</p>'
            '<div class="card end"><h3>Not sure which one?</h3><p class="note">Tell us about your business in the form. Akhil replies personally.</p>'
            '<a class="btn" href="/botbhai/#signup">Ask Akhil</a></div>')
    ld = {"@context": "https://schema.org", "@graph": [org(), {"@type": "ItemList", "itemListElement": [
        {"@type": "ListItem", "position": i, "url": f"{BASE}{HUB}{s}/", "name": o["name"]} for i, (s, o) in enumerate(os_.items(), 1)]}]}
    return page(HUB, "BotBhai add-ons for salons, gyms and agents",
                "One-time and yearly add-ons for BotBhai: Starter pack, win-back campaigns, annual plan and a website glow-up for salons, gyms and real estate agents.",
                "BotBhai add-ons", "BotBhai తో పాటు అదనపు సేవలు.",
                "Small, one-time extras that bring customers to your counter and back again.", body, ld)


def build():
    p, tiers, a = load()
    os_ = offers(p, tiers, a)
    assert tuple(os_) == SLUGS
    files = {OUT / "index.html": hub_page(os_)}
    for s, o in os_.items():
        files[OUT / s / "index.html"] = offer_page(s, o)
    return files


def main(argv):
    files = build()
    if "--check" in argv:
        stale = [str(f.relative_to(ROOT)) for f, t in files.items() if not f.exists() or f.read_text() != t]
        if stale:
            print("out of date (run addon_pages.py):", ", ".join(stale)); return 1
        print(f"  ✓ {len(files)} add-on pages match prices.json"); return 0
    for f, t in files.items():
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(t)
    print(f"wrote {len(files)} pages under {OUT.relative_to(ROOT)}"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
