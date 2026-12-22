"""Builds the BotBhai web app (customer chat + voice + owner dashboard).
   python3 build.py            → all four setups (sales demo)
   python3 build.py salon      → one industry site (what a salon client gets)
Also refreshes setups/*/bot.config.json for the Python voice agent."""
import json, os, pathlib, re, shutil, subprocess, sys
root = pathlib.Path(__file__).parent
only = (sys.argv[1] if len(sys.argv) > 1 else os.getenv("SETUP", "")).strip()
setups = [only] if only else ["salon", "realestate", "gym", "examkits"]
cfgs = json.loads(subprocess.check_output(["node", "-e", """
const { SETUPS } = require('./setups/index.js');
process.stdout.write(JSON.stringify(SETUPS));"""], cwd=root))
for k, c in cfgs.items():
    c2 = {x: y for x, y in c.items() if x != "quizBank"}
    (root / "setups" / k / "bot.config.json").write_text(json.dumps(c2, indent=2, ensure_ascii=False))
register = "\n".join(f"BotBhai.register({json.dumps(cfgs[s], ensure_ascii=False)});" for s in setups)
page = (root / "web" / "index.src.html").read_text()
# A220 strict CSP: the page has no inline script; engine + setups + page script ship as one file, app.js
# A81 booking figure: anatomy-kit SVG built by web/figure/build.mjs, its model + live script ride in app.js
subprocess.check_call(["node", str(root / "web" / "figure" / "build.mjs")], stdout=subprocess.DEVNULL)
FIG = root / "web" / "figure"
fig_js = (FIG / "booking-model.js").read_text() + "\n" + (FIG / "booking-live.js").read_text().replace("__TRAVEL__", json.loads((FIG / "booking-travel.json").read_text())["css"])
assert page.count("<!--BOOKFIG-->") == 1, "index.src.html must hold one <!--BOOKFIG--> marker"
page = page.replace("<!--BOOKFIG-->", (FIG / "booking-figure.html").read_text())
app = (root / "core" / "minor.js").read_text() + "\n" + (root / "core" / "engine.js").read_text() + "\n" + register + "\n" + (root / "web" / "page.js").read_text() + "\n" + fig_js
APP_TAG = '<script src="app.js"></script>'
assert page.count(APP_TAG) == 1 and "<script>" not in page, "index.src.html must load app.js and carry no inline script"
# A211 price ladder: rendered from the one price file, so the page can never drift from PLAN.md §2
P = json.loads((root.parent / "docs" / "sales" / "prices.json").read_text()); T = {x["id"]: x for x in P["tiers"]}
inr = lambda n: "₹" + format(n, ",")  # all prices are under ₹1 lakh, so Western grouping equals Indian grouping
def tier(x, up=False):
    price = f'{inr(x["setup"])} <small>once, no monthly</small>' if x.get("one_time") else f'{inr(x["monthly"])}<small>/month + {inr(x["setup"])} setup</small>'
    return f'<div class="tier{" up" if up else ""}"><h3>{x["name"]}</h3><p class="price">{price}</p><p>{x["gives"]}.</p></div>'
page = page.replace("<!--LADDER-->", tier(T["starter"]) + tier(T["lite"]) + tier(T["standard"], up=True)).replace(
    "<!--FEES-->", f'{inr(P["whatsapp_fees"]["lite_no_marketing"])}–{inr(P["whatsapp_fees"]["typical"])} a month')
dist = root / "web" / "dist"; dist.mkdir(parents=True, exist_ok=True)
# 17 Dec 2026 UI audit: the public demo had no description, share card or canonical, so a WhatsApp share showed a bare
# link (design polish tip 2, SEO-CHECKS 4-6). The share picture is the Kalpa Labs site's own card.
_site = os.environ.get("SITE_URL", "https://kalpa-botbhai.netlify.app").rstrip("/")
_desc = "Try BotBhai: a front desk that answers customers in Telugu, Hindi or English, books slots and sends reminders. Free 14-day pilot."
# SEO check 10 (audit 17 Dec 2026): structured data for the product and the company. JSON-LD is data, not a script,
# so the strict CSP (no inline scripts) is unaffected. No price here: the page's own price ladder is the one source.
_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "SoftwareApplication", "name": "BotBhai", "url": f"{_site}/", "description": _desc, "applicationCategory": "BusinessApplication",
     "operatingSystem": "Web", "inLanguage": ["en", "te", "hi"], "provider": {"@id": "https://kalpalabs.dpdns.org/#org"}},
    {"@type": "Organization", "@id": "https://kalpalabs.dpdns.org/#org", "name": "Kalpa Labs", "url": "https://kalpalabs.dpdns.org/",
     "address": {"@type": "PostalAddress", "addressLocality": "Hyderabad", "addressRegion": "Telangana", "addressCountry": "IN"}},
    {"@type": "WebSite", "name": "BotBhai demo", "url": f"{_site}/", "inLanguage": ["en", "te", "hi"], "publisher": {"@id": "https://kalpalabs.dpdns.org/#org"}}]}
head = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f'<meta name="description" content="{_desc}"><link rel="canonical" href="{_site}/">'
        f'<meta property="og:title" content="BotBhai live demo · Kalpa Labs"><meta property="og:description" content="{_desc}">'
        f'<meta property="og:url" content="{_site}/"><meta property="og:type" content="website">'
        '<meta property="og:image" content="https://kalpalabs.dpdns.org/og.png"><meta name="twitter:card" content="summary_large_image">'
        f'<script type="application/ld+json">{json.dumps(_ld, ensure_ascii=False)}</script>'
        '</head><body>')
# Audit 17 Dec 2026 (L14/L18, Akhil's client-page rule): the sales-only panes (embed code, lead finder, "how it's built":
# stack, free tiers, model names) stay in the private artifact copy; the public page never ships them.
assert page.count("<!--SALES-->") == page.count("<!--/SALES-->") == 2, "index.src.html: two <!--SALES-->…<!--/SALES--> blocks"
public = re.sub(r"<!--SALES-->.*?<!--/SALES-->", "", page, flags=re.S)
(dist / "index.html").write_text(head + public + "</body></html>")
(dist / "app.js").write_text(app)
# Client-facing rule (Akhil, Nov 2026): the public demo never names Kalpa's stack, models or internal tools. The 17 Dec
# re-check found the public app.js still did in an embed sample and code comments; this stops it coming back.
_leak = re.findall(r"(?i)supabase|openrouter|groq|gemini|lead ?finder|claude draft", app)
assert not _leak, f"public app.js names internal details: {sorted(set(_leak))}"
# Single-file copy for Claude artifacts (inline script). Kept outside dist so the live site never serves an inline-script page.
(root / "dist-artifact").mkdir(exist_ok=True); (root / "dist-artifact" / "artifact.html").write_text(page.replace(APP_TAG, "<script>\n" + app.replace("</script", "<\\/script") + "\n</script>"))
(dist / "artifact.html").unlink(missing_ok=True)
shutil.copy(root / "web" / "widget.js", dist / "widget.js")
for _f in ("tap.css", "tap.js", "motion.css", "motion.js"):  # Kalpa tap feedback on every page (00-hq/design, synced by 00-hq/tools/tap_sync.py); motion kit (MOTION-20.md, copies checked by 00-hq/design/test_motion.py)
    shutil.copy(root / "web" / _f, dist / _f)
shutil.copy(root / "web" / "inbox.html", dist / "inbox.html")  # shared inbox (A04); calls /.netlify/functions/inbox
shutil.copy(root / "web" / "dashboard.html", dist / "dashboard.html")  # owner dashboard (A10); calls /.netlify/functions/leads
shutil.copy(root / "web" / "billing.html", dist / "billing.html")
shutil.copy(root / "web" / "admin.html", dist / "admin.html")  # Kalpa admin console (A132); calls /.netlify/functions/admin
shutil.copy(root / "web" / "onboard.html", dist / "onboard.html")  # salon onboarding form + go live (A133); calls /.netlify/functions/onboard
shutil.copy(root / "core" / "onboard.js", dist / "onboard-rules.js")  # same form rules as the server (A133)
shutil.copy(root / "core" / "daysummary.js", dist / "daysummary.js")  # owner app daily summary, same as the 9 PM push (A134)
for _js in ("inbox.js", "dashboard.js", "activity.js", "billing.js", "admin.js", "invoice-print.js", "onboard.js"):  # page scripts live in files (strict CSP on owner screens)
    shutil.copy(root / "web" / _js, dist / _js)
for _f in ("owner.webmanifest", "owner-sw.js", "ownerapp.js"):  # owner phone app: dashboard + inbox (A286 → A134)
    shutil.copy(root / "web" / _f, dist / _f)
shutil.copytree(root / "web" / "icons", dist / "icons", dirs_exist_ok=True)
shutil.copytree(root / "web" / "fonts", dist / "fonts", dirs_exist_ok=True)  # self-hosted OFL fonts (A424)
shutil.copytree(root / "web" / "legal", dist / "legal", dirs_exist_ok=True)  # policy pack (A135), made by tools/legal_pack.js
subprocess.check_call(["node", str(root / "core" / "poster.js"), "Glow Studio Unisex Salon", "+91 90000 00002", str(dist / "poster-sample.html")])  # Starter counter poster (A286)
shutil.copy(root / "web" / "404.html", dist / "404.html")  # custom 404 (ENGINEERING-CHECKS)  # Kalpa billing (A05); calls /.netlify/functions/billing
# robots.txt + sitemap.xml (SEO checks; live check 14 Nov found both 404). Owner screens are noindex and kept out.
SITE = os.environ.get("SITE_URL", "https://kalpa-botbhai.netlify.app").rstrip("/")
(dist / "robots.txt").write_text("User-agent: *\nAllow: /\nDisallow: /dashboard.html\nDisallow: /inbox.html\n"
                                 f"Disallow: /billing.html\nDisallow: /admin.html\nDisallow: /onboard.html\nDisallow: /.netlify/\n\nSitemap: {SITE}/sitemap.xml\n")
# SEO check 20 (audit 17 Dec 2026): a short llms.txt for AI search, honest about today's channels.
(dist / "llms.txt").write_text("# BotBhai by Kalpa Labs\n\n> BotBhai is a front desk for small businesses in Hyderabad (salons, gyms, real estate, coaching). "
                               "It answers customers on the business's website chat and on Telegram today (WhatsApp once Meta approves the "
                               "business's number) in English, Telugu, Hindi, Tenglish and Hinglish, books real slots and sends reminders. "
                               "Kalpa Labs sets it up with the business's own prices and keeps it running.\n\n"
                               f"- [Live demo]({SITE}/): chat as a customer and watch the lead reach the owner's console.\n"
                               "- [Policies](" + SITE + "/legal/): privacy notice, terms, refunds, data retention.\n"
                               "- [Kalpa Labs](https://kalpalabs.dpdns.org/): the company and how to ask for the free 14-day pilot.\n")
(dist / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                  f"  <url><loc>{SITE}/</loc></url>\n</urlset>\n")
subprocess.check_call(["node", str(root / "tools" / "sample_invoice.js"), str(dist / "invoice-sample.html")])  # sample invoice page
subprocess.check_call([sys.executable, str(root / "tools" / "cards.py"), "--all-demo", "--out", str(dist / "cards" / "demo")], stdout=subprocess.DEVNULL)
print("built", ", ".join(setups), "+ smile cards →", dist)
