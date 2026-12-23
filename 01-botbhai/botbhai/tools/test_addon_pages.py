"""BotBhai add-on pages (00-hq/site/botbhai/add-ons/, built by tools/addon_pages.py).

Checks: the pages match prices.json (regenerate, compare); every ₹ figure is an approved price or the annual
maths; a proposal (approved: false) never prints its price; no claim of a BotBhai WhatsApp number or API (the
number is parked, CLAUDE.md); no internal details on client pages; each page's button lands on the home form
with an ?addon= slug that app.js knows.
"""
import importlib.util, json, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location("addon_pages", HERE / "addon_pages.py")
ap = importlib.util.module_from_spec(spec); spec.loader.exec_module(ap)

fails = []
check = lambda ok, what: ok or fails.append(what)

P = json.loads(ap.PRICES.read_text())
tiers = {t["id"]: t for t in P["tiers"]}
A = P["addons"]
files = ap.build()
pages = {f.parent.name if f.parent != ap.OUT else "": t for f, t in files.items()}

# 1. committed pages are what the generator makes from prices.json
check(ap.main(["--check"]) == 0, "pages out of date: run python3 01-botbhai/botbhai/tools/addon_pages.py")

# 2. rupee figures come only from approved prices or the annual maths
an = A["annual_plan"]
allowed = set()
if A["starter_pack"]["approved"]:
    allowed.add(tiers[A["starter_pack"]["tier"]]["setup"])
if an["approved"]:
    for t in an["tiers"]:
        m = tiers[t]["monthly"]
        allowed |= {m * an["get_months"], m * an["pay_months"], m * (an["get_months"] - an["pay_months"])}
for k in ("win_back", "website_glow_up"):
    if A[k]["approved"]:
        allowed.add(A[k]["price"])
for slug, html in pages.items():
    found = {int(x.replace(",", "")) for x in re.findall(r"₹([\d,]+)", html)}
    check(found <= allowed, f"{slug or 'hub'}: ₹ figures not from approved prices.json: {sorted(found - allowed)}")

# 3. a proposal shows 'Ask us for the price', never its number, in text or schema
for k, slug in (("win_back", "win-back"), ("website_glow_up", "website-glow-up")):
    if not A[k]["approved"]:
        check(ap.ASK in pages[slug], f"{slug}: unapproved price must read '{ap.ASK}'")
        check(f'"price": "{A[k]["price"]}"' not in pages[slug], f"{slug}: unapproved price in schema")

# 4. honest copy: no BotBhai WhatsApp number/API claim, no internal details, no guarantees
banned = [r"WhatsApp (Business )?API", r"\bour WhatsApp\b", r"BotBhai'?s? WhatsApp number", r"\bguarantee", r"\bagents? team\b",
          r"\bn8n\b", r"OpenRouter", r"\bClaude\b", r"\bLLM\b", r"\bbuild status\b", r"\bbeta\b"]
for slug, html in pages.items():
    text = re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", html, flags=re.S)
    for b in banned:
        check(not re.search(b, text, re.I), f"{slug or 'hub'}: banned wording /{b}/")

# 5. each offer page's button goes to the home form with a slug app.js understands
app = (ROOT / "00-hq/site/app.js").read_text()
for slug in ap.SLUGS:
    check(f'href="/botbhai/?addon={slug}#signup"' in pages[slug], f"{slug}: button must link to /botbhai/?addon={slug}#signup")
    check(f"'{slug}':" in app, f"app.js ADDON map misses {slug}")
check("more:'/botbhai/add-ons/'" in app, "home BotBhai card must link to the add-ons page")

# 5b. a buyer can always reach a person: the support email on every add-on page and in the home page footer (audit 13 Dec)
SUPPORT = 'href="mailto:hustlerlobo29@gmail.com"'
for slug, html in pages.items():
    check(SUPPORT in html, f"{slug or 'hub'}: support email missing")
home = (ROOT / "00-hq/site/index.html").read_text()
foot = home[home.find("<footer"):home.find("</footer>")]
check(SUPPORT in foot, "home footer: support email missing")
check('href="/privacy"' in foot, "home footer: privacy notice link missing")
# 5c. the Telugu home copy (app.js TE) says what the English says: no BotBhai "WhatsApp bot" while the number is parked (audit 13 Dec)
for k in ("f2", "s_lite"):
    m = re.search(rf"\b{k}:'([^']*)'", app)
    check(m and "WhatsApp బాట్" not in m.group(1) and "టెలిగ్రామ్" in m.group(1), f"app.js TE {k}: must name website + Telegram, not a WhatsApp bot")

# 6. the meta CSP's style hash matches the <style> text exactly, or the browser drops every style
for slug, html in pages.items():
    m = re.search(r"<style>(.*?)</style>", html, re.S)
    check(m and ap.style_hash(m.group(1)) in html, f"{slug or 'hub'}: CSP style hash does not match the <style> block")

# 6b. fonts (audit 17 Dec 2026, F4/F5): body text has a real 400-weight face (it used to render semibold from the 600
#     file), every font file a page names exists in the HQ site, and no page uses the mono family it never loads.
for slug, html in pages.items():
    style = re.search(r"<style>(.*?)</style>", html, re.S).group(1)
    check(re.search(r'font-family:"Anek Latin";src:url\(/fonts/[^)]*-400-normal\.woff2?\)[^}]*font-weight:400;', style), f"{slug or 'hub'}: no 400-weight Anek Latin face")
    for f in re.findall(r"url\((/fonts/[^)]+)\)", style):
        check((ROOT / "00-hq/site" / f.lstrip("/")).exists(), f"{slug or 'hub'}: font file {f} missing from 00-hq/site")
    check("var(--f-mono)" not in style or '@font-face{font-family:"JetBrains Mono"' in style, f"{slug or 'hub'}: uses --f-mono without loading it")

# 7. edge cases of the money formatter (Indian grouping)
for n, want in ((999, "₹999"), (14990, "₹14,990"), (149900, "₹1,49,900"), (10000000, "₹1,00,00,000")):
    check(ap.rupees(n) == want, f"rupees({n}) = {ap.rupees(n)}, want {want}")

for x in fails:
    print("FAIL", x)
print("  ✓ add-on pages: prices from prices.json, proposals hidden, honest copy, buttons wired" if not fails
      else f"{len(fails)} add-on page problem(s)")
sys.exit(1 if fails else 0)
