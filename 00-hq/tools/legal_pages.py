#!/usr/bin/env python3
"""Builds the company site's Terms, Refund and Shipping pages (12 Dec 2026, Akhil: "Draft those 3 pages").
Razorpay asks for Terms and Conditions, Privacy, Refund and Cancellation, and Shipping pages before it switches on
international cards (razorpay.com docs international-debit-credit-cards + its merchant activation checklist, read 12 Dec).
The E-Commerce Rules 2020 ask for the seller's name, address, contact and grievance officer.
DRAFT: every rule Akhil has not set is a highlighted blank. While any blank is left, the pages carry noindex and a draft
banner, stay out of the sitemap, and tests/test_legal_pages.py says so. A lawyer reads them before launch (00-hq/site/LEGAL-PAGES.md).
Run: python3 00-hq/tools/legal_pages.py   (writes 00-hq/site/terms.html, refunds.html, shipping.html, cookies.html)"""
import html, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SITE = os.path.join(ROOT, "00-hq", "site")
VERSION = "Version 1.1 · 22 December 2026"
EMAIL = "aakhiil51458@gmail.com"  # business and legal contact, grievance officer (Akhil, 13 Dec)
SUPPORT = "hustlerlobo29@gmail.com"  # refunds, delivery and help (Akhil, 13 Dec)
SELLER = "Kalpa Labs, a sole proprietorship of Akhil Kanigicharla"
ADDRESS = "Hyderabad, Telangana, India"
UDYAM = "UDYAM-TS-02-0382711"
# Stays False until a lawyer has read the pages and Akhil signs off. While False (or any blank is left) the pages
# carry the draft banner and noindex and stay out of the sitemap.
LAWYER_REVIEWED = True  # 19 Dec 2026, Akhil: "Merge all 5" (pages go live with Hyderabad + email only; AI legal read, no advocate)


def todo(text):
    return f'<mark class="todo">[To decide: {html.escape(text)}]</mark>'


# 13 Dec 2026 legal read (E-Commerce Rules 2020 r.4(2): legal name, principal geographic address, customer-care and
# grievance-officer contact "like e-mail address"; from 1 Jan 2027 every complainant gets a copy of the recorded complaint).
# 17 Dec 2026, Akhil: "dont show address of mine any where". So the pages name the city and state only, give email and the
# site chat callback as the contact routes (no phone), and accept legal notices by email. Remaining risk is in the risk table.
CONTACT = (f"<p>{SELLER}, {ADDRESS}. Udyam registration {UDYAM}.</p>"
           f'<p>Help with an order, refunds and delivery: <a href="mailto:{SUPPORT}">{SUPPORT}</a>, or ask for a callback in the chat on this site. '
           "Monday to Saturday, 10:00 to 18:00 IST, except public holidays. We reply within one working day.</p>"
           f'<p>Business and legal matters: <a href="mailto:{EMAIL}">{EMAIL}</a>. Grievance officer: Akhil Kanigicharla, Proprietor, '
           "at the same email. We acknowledge every complaint within 48 hours, email you a copy of your complaint with a "
           "complaint number, and resolve it within one month. Formal and legal notices to us can be sent by email to this "
           "address and count as received on the day we receive them.</p>")

TERMS = f"""
<h2>Who we are</h2>
{CONTACT}
<h2>What these terms cover</h2>
<p>These terms apply when you buy anything from Kalpa Labs on kalpalabs.dpdns.org or in our apps. Our <a href="/privacy">privacy notice</a>, <a href="/refunds">refund and cancellation policy</a> and <a href="/shipping">shipping and delivery policy</a> are part of these terms.</p>
<h2>What we sell</h2>
<table>
<thead><tr><th scope="col">Product</th><th scope="col">Price</th><th scope="col">What you get</th></tr></thead>
<tbody>
<tr><td>Exam kits</td><td>₹199 a kit; ₹499 for all 6 (TGPSC Group 2, TGPSC Group 3, GATE 2027 CS, SSC CGL, UPSC CSE 2027, and the Salary Tax + SIP Planner 2026-27)</td><td>A study sheet and guide for one exam (or the planner), sent to the email you give at payment within 24 hours</td></tr>
<tr><td>Kalpa Photo Studio</td><td>₹99 (India), $4.99 (outside India)</td><td>Passport and visa photos without the preview mark, on one device for 30 days</td></tr>
<tr><td>Telugu naming kit (Kalpa Jyotish)</td><td>₹199</td><td>A printable kit of birth star, name syllable, names and naming-ceremony days</td></tr>
<tr><td>Bhasha Kids family pack</td><td>$9.99</td><td>All Telugu and Hindi lessons on one device</td></tr>
<tr><td>Kalpa QR shop stand</td><td>₹399</td><td>A printed table stand with your Google review code and UPI code</td></tr>
<tr><td>BotBhai setups, plans and add-ons</td><td>As quoted in your written agreement</td><td>Services for your business, under a separate agreement you sign</td></tr>
<tr><td>Agent template</td><td>₹299 or $9; ₹499 or $15 with a setup call</td><td>The agent runner, a second agent that checks each draft, a beginner setup guide that uses free AI keys, and two Claude skills, sent as a download. The setup-call version adds a 20-minute call and 7 days of email help.</td></tr>
<tr><td>Map Story skill</td><td>₹299 or $9, one payment</td><td>An add-on skill for Claude that makes animated map videos, downloaded right after payment. It needs a paid Claude plan with code execution turned on.</td></tr>
<tr><td>Chart Story skill</td><td>₹299 or $9, one payment</td><td>An add-on skill for Claude that makes animated chart videos (bar chart races, line charts, columns), downloaded right after payment. It needs a paid Claude plan with code execution turned on.</td></tr>
<tr><td>Map Story + Chart Story skills</td><td>₹499 or $15, one payment</td><td>Both add-on skills above together, each downloaded right after payment.</td></tr>
<tr><td>Map Story video made for you</td><td>₹499 or $15 a video</td><td>One map video of 20 to 45 seconds made from the brief you write, on a private order page within 24 hours, with one free change</td></tr>
<tr><td>Tab Lifeboat Pro</td><td>$4 (₹149) a month or $19 (₹599) a year, renewing until you cancel; or $36 (₹1,299) once for lifetime</td><td>Pro features in the extension; renewals and cancelling as in our refund and cancellation policy</td></tr>
<tr><td>SearchMyAIChats Pro (opens soon)</td><td>₹199 for 30 days or ₹1,499 for 365 days; outside India $9.99 once, and Pro then never ends. One payment each time, never renewed by itself</td><td>Pro features in the SearchMyAIChats browser extension for that time. When it ends, nothing you saved is deleted</td></tr>
</tbody>
</table>
<p>A product is on sale only when its page shows a working buy button. The price shown at checkout is the full price you pay. Kalpa Labs is not registered under GST, so no GST is added.</p>
<h2>Payments</h2>
<p>Payments in India, in rupees, are handled by Razorpay. Buyers outside India pay in US dollars through PayPal, once PayPal checkout is switched on for a product; until then its page says so and takes no money. We never see your card number, UPI PIN or bank login. Your bank or card may add its own foreign-exchange or overseas fee; we add none.</p>
<p>Kalpa Labs sells to buyers worldwide. Buyers in the European Union, the European Economic Area and the United Kingdom buy through Dodo Payments, which acts as the seller for those sales, charges any VAT due in your country, shows the final price before you pay and emails your receipt. Until Dodo checkout is switched on for a product, its checkout says so and takes no money.</p>
<h2>Buyers outside India</h2>
<p>If you live outside India, you keep every protection the consumer law of your own country gives you, and nothing in these terms takes it away.</p>
<p><b>EU, EEA and UK buyers: your 14-day right to cancel.</b> You can cancel a purchase within 14 days without giving a reason. For a download or an in-browser unlock we deliver straight away, checkout asks you to agree to delivery starting now and to confirm that you then lose this right once delivery starts; the confirmation email repeats it. If you don't agree, delivery waits until the 14 days are over. For a subscription, you can cancel within 14 days of starting it and we refund the unused part. For a video made for you, you can cancel any time before we start making it for a full refund. To cancel, email <a href="mailto:{SUPPORT}?subject=Cancel%20my%20order">{SUPPORT}</a> with your payment ID, or use the cancel link in your order email where it is shown; we confirm by email with the date and time. Faulty products and products not as described are always fixed or refunded, whatever the time.</p>

<h2>Your licence</h2>
<p>Digital products are for your own use, or your family's for the family pack. Please don't resell, share publicly or copy them for others. Schools and institutes can ask us for a separate licence.</p>
<h2>Products that stay on your device</h2>
<p>Photo Studio, the naming kit, Bhasha Kids and the SearchMyAIChats extension work in your browser. Your photos, birth details and saved chats stay on your device and are not sent to us. After you pay, the unlock is saved in that browser. If you clear your browser data or change phones, write to us with your payment ID and we will help you unlock it again.</p>
<h2>What our products do not promise</h2>
<ul>
<li><b>Exam kits</b> are study aids. They don't promise marks, ranks or selection, and exam names belong to their conducting bodies, which don't endorse us.</li>
<li><b>The Salary Tax + SIP Planner</b> is a planning calculator. It is not tax, investment or financial advice and does not recommend any security or fund.</li>
<li><b>Photo Studio</b> checks each photo against the official rule on the date shown. The office that takes your application makes the final decision on your photo.</li>
<li><b>Kalpa Jyotish and the naming kit</b> give traditional guidance only, with no health, legal or money predictions. Please confirm the ceremony time with your family priest.</li>
</ul>
<h2>Age</h2>
<p>You must be 18 or older to buy. A parent or guardian buys for a child.</p>
<h2>Our responsibility</h2>
<p>As far as the law allows, our total liability for any product is limited to the amount you paid for it. This doesn't limit your rights under the Consumer Protection Act, 2019, or our responsibility for fraud or wilful misconduct.</p>
<h2>Changes</h2>
<p>We will post any change here with a new date. A change does not affect an order you have already paid for.</p>
<h2>Law and courts</h2>
<p>These terms are governed by the laws of India. For business customers, only the courts at Hyderabad, Telangana have jurisdiction. If you are a consumer, this does not take away your right to complain to a Consumer Commission where you live or work, or any other right under the Consumer Protection Act, 2019.</p>
<p>If you are a consumer living outside India, you also benefit from any mandatory provisions of the law of the country where you live, and nothing in these terms, including this clause, affects your right to rely on them. You may also bring a claim in the courts of the country where you live.</p>
"""

REFUNDS = f"""
<h2>How to ask for a refund</h2>
<p>Email <a href="mailto:{SUPPORT}?subject=Refund">{SUPPORT}</a> with your payment ID and what went wrong. We reply within 48 hours and decide within 7 days. If we can't settle it, you can also contact the National Consumer Helpline at consumerhelpline.gov.in.</p>
<p>Approved refunds go back to the way you paid, usually within 5 to 7 working days. If money left your account but the payment failed, your bank or Razorpay usually returns it on its own; write to us if it hasn't arrived within 7 working days.</p>
<h2>Cancelling an order</h2>
<p>A digital product can't be cancelled after payment, because it reaches you straight away or within 24 hours. You can still ask for a refund under the rules below. A QR shop stand can be cancelled for a full refund, with no charge, until we start printing it. Once printing starts it is made for your shop only, so it can't be cancelled.</p>
<h2>Refund rules for each product</h2>
<table>
<thead><tr><th scope="col">Product</th><th scope="col">Refund rule</th></tr></thead>
<tbody>
<tr><td>Exam kits</td><td>If the link fails or a formula is wrong, tell us within 7 days of paying. We fix it within 48 hours; if we can't, or you prefer, we refund in full.</td></tr>
<tr><td>Kalpa Photo Studio</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described.</td></tr>
<tr><td>Telugu naming kit</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described.</td></tr>
<tr><td>Bhasha Kids family pack</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described.</td></tr>
<tr><td>Kalpa QR shop stand</td><td>If it arrives damaged, with a code that doesn't scan, or with details different from what you approved, send us a photo within 7 days of delivery. We replace it free or refund in full, whichever you choose. If it arrives later than our stated delivery time, you can ask for a full refund instead.</td></tr>
<tr><td>BotBhai</td><td>Your signed agreement sets the rules. You can ask for a full refund within 7 days of paying. Monthly plans: tell us before your next billing date and no further month is charged; the month already paid runs to its end. Yearly plans: after the first 7 days, you can cancel any time and we refund the full months not yet started, after charging the months already started at the monthly price (for example, Lite paid yearly at ₹9,990 and cancelled in month 4: 4 months at ₹999 are kept and ₹5,994 is refunded).</td></tr>
<tr><td>Agent template</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described, for example if you follow the setup guide and can't get a first run working. Setup-call version: book the call within 14 days of buying; if we can't hold it in that time, we refund the call part, or the full price if you ask.</td></tr>
<tr><td>Map Story skill</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described, for example if you follow the setup steps and can't get a first video or GIF.</td></tr>
<tr><td>Chart Story skill, or both skills</td><td>Refund in full if you ask within 7 days of paying and it doesn't work as described, for example if you follow the setup steps and can't get a first video or GIF.</td></tr>
<tr><td>Map Story video made for you</td><td>If your video isn't ready within 24 hours of paying, you can ask for a full refund. One change after you see it is free, and we fix our own mistakes at no cost.</td></tr>
<tr><td>Tab Lifeboat Pro</td><td>Full refund of any payment, including a renewal, if you ask within 14 days of that payment.</td></tr>
<tr><td>SearchMyAIChats Pro</td><td>Full refund if you ask within 14 days of paying. Pro then switches off; your saved chats stay on your computer.</td></tr>
</tbody>
</table>
<p>These time limits are our promise of a quick refund. If a product turns out to be faulty or not as described later, write to us anyway: we will fix it or refund it. Nothing in this policy limits your rights under the Consumer Protection Act, 2019, or under the consumer law of the country where you live.</p>
<h2>Buyers outside India</h2>
<p>Refunds to PayPal or Dodo Payments go back to the account or card you paid with, usually within 5 to 7 working days. EU, EEA and UK buyers also have the 14-day right to cancel set out in our <a href="/terms">terms</a>: a download or unlock you asked us to deliver straight away can't be cancelled once delivery has started, but the refund rules above still apply, and a subscription cancelled in its first 14 days is refunded for the unused part. Your own country's consumer law always applies on top of this policy.</p>
<p>If something is wrong, please email us before opening a dispute with your bank or PayPal: we usually fix it or refund it faster, and a refund from us reaches you sooner than a dispute does.</p>
<h2>Cancelling a subscription</h2>
<p>Tab Lifeboat Pro monthly and yearly plans renew until you cancel. Cancel any time by email to <a href="mailto:{SUPPORT}">{SUPPORT}</a>. Cancelling stops the next renewal; Pro stays on until the end of the period you paid for. For Indian cards and UPI, your bank or UPI app tells you at least 24 hours before each renewal.</p>
<h2>Contact</h2>
{CONTACT}
"""

SHIPPING = f"""
<h2>Digital products: nothing is shipped</h2>
<table>
<thead><tr><th scope="col">Product</th><th scope="col">How you receive it</th></tr></thead>
<tbody>
<tr><td>Exam kits</td><td>Sent to the email you give at payment, within 24 hours.</td></tr>
<tr><td>Kalpa Photo Studio, Telugu naming kit, Bhasha Kids family pack</td><td>Unlocked in your browser as soon as the payment is confirmed, usually within a minute.</td></tr>
<tr><td>Agent template</td><td>A download link sent to the email you give at payment, within 24 hours.</td></tr>
<tr><td>Tab Lifeboat Pro</td><td>Switched on inside the extension after payment.</td></tr>
<tr><td>SearchMyAIChats Pro</td><td>Switched on inside the extension when you enter the payment ID from your receipt on its Pro screen.</td></tr>
<tr><td>Map Story skill</td><td>A download button on the Map Story download page as soon as the payment is confirmed.</td></tr>
<tr><td>Chart Story skill, or both skills</td><td>Download buttons on the Map Story download page as soon as the payment is confirmed.</td></tr>
<tr><td>Map Story video made for you</td><td>On your private order page within 24 hours of payment. You can watch and download it there for 30 days.</td></tr>
<tr><td>BotBhai</td><td>Set up for your business on the timeline in your signed agreement.</td></tr>
</tbody>
</table>
<p>If something hasn't arrived in that time, email <a href="mailto:{SUPPORT}">{SUPPORT}</a> with your payment ID and we'll send it by hand.</p>
<h2>Kalpa QR shop stand: shipped</h2>
<ul>
<li><b>Where we ship:</b> Hyderabad only for now.</li>
<li><b>When it leaves:</b> Within 3 working days after you approve the design proof we send you.</li>
<li><b>Delivery time:</b> Usually within 2 working days after dispatch.</li>
<li><b>Shipping charge:</b> Included in the ₹399 price. There is no extra charge.</li>
<li><b>Courier and tracking:</b> India Post Speed Post or a local courier. We email you the tracking number when it leaves.</li>
</ul>
<p>We don't ship outside Hyderabad yet.</p>
<h2>Contact</h2>
{CONTACT}
"""

COOKIES = f"""
<p>Short version: our own pages set no cookies, run no analytics and show no ads. Your browser keeps a few small settings and receipts for you, on your device only. Because nothing here tracks you, we don't show a cookie banner.</p>
<h2>What your browser keeps for our pages</h2>
<p>These are kept in your browser's local or session storage, not in cookies. They never leave your device unless the table says so.</p>
<table>
<thead><tr><th scope="col">What</th><th scope="col">Why</th><th scope="col">How long</th></tr></thead>
<tbody>
<tr><td>Language choice (English or Telugu)</td><td>So the page opens in the language you picked</td><td>Until you clear your browser data</td></tr>
<tr><td>Light or dark look (Kalpa QR)</td><td>So the page keeps the look you picked</td><td>Until you clear your browser data</td></tr>
<tr><td>Chat session number</td><td>So the site chat can follow one conversation. Sent with your chat messages only</td><td>Until you close the tab</td></tr>
<tr><td>Unlock code and payment ID (Photo Studio, naming kit, Bhasha Kids, Kalpa QR)</td><td>So a product you paid for stays unlocked in that browser</td><td>Until you clear your browser data</td></tr>
<tr><td>Kit payment receipt</td><td>So a reload after paying shows your payment, not a new form, and you never pay twice</td><td>Until you clear your browser data</td></tr>
<tr><td>Study progress (exam kit tracker) and child's progress (Bhasha Kids)</td><td>So your ticks and scores are there next time. Stays on your device</td><td>Until you clear your browser data</td></tr>
<tr><td>Form drafts (contact form, QR stand order)</td><td>So you don't lose what you typed if the page reloads</td><td>Until you send the form or close the tab</td></tr>
<tr><td>Map Story order link</td><td>So you can reopen your video order page</td><td>Until you clear your browser data</td></tr>
</tbody>
</table>
<h2>Cookies set by others when you pay</h2>
<p>When you press Pay, Razorpay's checkout (or PayPal's, for buyers outside India) opens on its own page or window. It may set its own cookies to process the payment safely and stop fraud. Those cookies belong to Razorpay or PayPal and follow their own privacy policies, which you can read on their websites.</p>
<h2>How to clear or block them</h2>
<p>Open your browser's settings and clear site data for kalpalabs.dpdns.org. Our pages still work without stored settings; a paid product may ask for your payment ID again to unlock. Write to us with your payment ID and we will help.</p>
<p>If we ever add analytics or any cookie that is not needed for the page to work, we will ask you first, with a clear choice, and update this page.</p>
<p>More about what we collect and how to ask us to delete it: our <a href="/privacy">privacy notice</a>.</p>
<h2>Contact</h2>
{CONTACT}
"""

PAGES = {
    "terms": ("Terms and conditions", "Terms for buying from Kalpa Labs, Hyderabad: what we sell, prices, payments by Razorpay, licences, age, and the law that applies.", TERMS),
    "refunds": ("Refund and cancellation policy", "How to ask Kalpa Labs for a refund, how long it takes, and the refund rule for each product.", REFUNDS),
    "cookies": ("Cookie and browser storage policy", "Kalpa Labs sets no cookies of its own and runs no analytics or ads. What your browser keeps for our pages, why, and how to clear it.", COOKIES),
    "shipping": ("Shipping and delivery policy", "How Kalpa Labs delivers digital products by email or in your browser, and how printed QR shop stands are shipped.", SHIPPING),
}


def css():
    src = open(os.path.join(SITE, "privacy.html"), encoding="utf-8").read()
    return src[src.index("<style>") + 7:src.index("</style>")]


def bar():
    """The site's top bar (logo + 'Kalpa Labs', a 64 px tap target), taken from privacy.html like the CSS, so all four policy
    pages look the same after a site design pass (pro pass, 18 Dec 2026)."""
    src = open(os.path.join(SITE, "privacy.html"), encoding="utf-8").read()
    i = src.find('<header class="bar">')
    return src[i:src.index("</header>", i) + 9] if i >= 0 else '<a class="home" href="/">← Kalpa Labs</a>'


def page(slug, title, desc, body):
    blanks = "To decide:" in body
    draft = blanks or not LAWYER_REVIEWED
    url = f"https://kalpalabs.dpdns.org/{slug}"
    ld = ('{"@context": "https://schema.org", "@type": "WebPage", "name": "%s", "url": "%s", "inLanguage": "en", '
          '"publisher": {"@type": "Organization", "name": "Kalpa Labs", "url": "https://kalpalabs.dpdns.org/"}}') % (title, url)
    robots = '<meta name="robots" content="noindex">\n' if draft else ""
    lead = "The highlighted parts are not decided yet, and a" if blanks else "A"
    banner = (f'<p class="draft" role="note">Draft for review. {lead} lawyer will read this page before it goes live.</p>\n'
              if draft else "")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{title} · Kalpa Labs, Hyderabad</title>
<meta name="description" content="{html.escape(desc)}">
{robots}<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#FCFAF4" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0F1912" media="(prefers-color-scheme: dark) and (max-width: 0px)">
<link rel="icon" href="/favicon.ico" sizes="32x32">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{title} · Kalpa Labs">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:site_name" content="Kalpa Labs">
<meta property="og:locale" content="en_IN">
<meta property="og:image" content="https://kalpalabs.dpdns.org/og.png">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{ld}</script>
<link rel="preload" href="/fonts/rozha-one-latin-400-normal.woff" as="font" type="font/woff" crossorigin>
<link rel="preload" href="/fonts/anek-latin-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/fonts/anek-latin-latin-600-normal.woff" as="font" type="font/woff" crossorigin>
<link rel="stylesheet" href="/tap.css"><script src="/tap.js" defer></script>
<style>{css()}table{{width:100%;border-collapse:collapse;margin:8px 0 12px;font-size:var(--t-base,16px)}}
th,td{{text-align:left;vertical-align:top;padding:8px 6px;border-bottom:1px solid var(--rule)}}
th{{font-weight:600}}
.todo{{background:color-mix(in srgb,var(--gold) 28%,transparent);color:inherit;padding:0 4px;border-radius:4px}}
section a{{white-space:nowrap}}
footer{{padding-bottom:80px}}
html{{scroll-padding-bottom:96px}}
.draft{{border:1px solid var(--gold);border-radius:12px;padding:12px 16px;margin:0 0 20px;background:var(--panel)}}
@media (max-width:480px){{thead{{display:none}}tr{{display:block;border-bottom:1px solid var(--rule);padding:8px 0}}td{{display:block;border:0;padding:2px 0}}td:first-child{{font-weight:600}}}}
</style>
<link rel="stylesheet" href="/v2/kalpa-v2.css"><link rel="stylesheet" href="/kui/kalpa-ui.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
{bar()}
<div class="wrap">
<main id="main">
<h1>{title}</h1>
<p class="meta">{VERSION} · kalpalabs.dpdns.org</p>
{banner}<section>
{body.strip()}
</section>
</main>
<footer><p>© 2026 Kalpa Labs · Hyderabad · <a href="/">Home</a> · <a href="/terms">Terms</a> · <a href="/refunds">Refunds</a> · <a href="/shipping">Shipping</a> · <a href="/privacy">Privacy</a> · <a href="/cookies">Cookies</a></p></footer>
</div>
</body>
</html>
"""


def main():
    for slug, (title, desc, body) in PAGES.items():
        out = page(slug, title, desc, body)
        open(os.path.join(SITE, slug + ".html"), "w", encoding="utf-8").write(out)
        print(slug, "blanks:", len(re.findall(r'class="todo"', out)))


if __name__ == "__main__":
    main()
