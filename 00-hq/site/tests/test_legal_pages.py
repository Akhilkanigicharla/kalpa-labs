"""Terms, refund and shipping pages (built by 00-hq/tools/legal_pages.py).

  python3 00-hq/site/tests/test_legal_pages.py

Checks: the built pages match the generator; each page names the seller, address, Udyam number, email and grievance
officer, and the sections Razorpay looks for; every product on sale has a row on the refund page; pages that still
have [To decide] blanks or no lawyer sign-off carry the draft banner and noindex and stay out of the sitemap; pages link to each other and
to the privacy notice; no internal details leak (paths, GitHub, roadmap codes). Exit 1 on any FAIL.
"""
import importlib.util, json, re, sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parents[1]
spec = importlib.util.spec_from_file_location("legal_pages", ROOT / "00-hq" / "tools" / "legal_pages.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

fails = []


def check(ok, msg):
    if not ok:
        fails.append(msg)


SECTIONS = {
    "cookies": ["What your browser keeps", "Cookies set by others", "How to clear", "Contact"],
    "terms": ["Who we are", "What we sell", "Payments", "Refund", "Law and courts", "Age"],
    "refunds": ["How to ask for a refund", "Cancelling an order", "Refund rules for each product", "5 to 7 working days"],
    "shipping": ["Digital products", "Kalpa QR shop stand", "We don't ship outside Hyderabad yet", "within 24 hours"],
}
PRODUCTS = ["Exam kits", "Kalpa Photo Studio", "Telugu naming kit", "Bhasha Kids family pack", "Kalpa QR shop stand",
            "BotBhai", "Agent template", "Tab Lifeboat Pro"]
LEAKS = [r"/mnt/", r"github", r"\bC1\d\d\b", r"\bA\d{3}\b", r"roadmap", r"TODO", r"localhost"]

sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
for slug, (title, desc, body) in gen.PAGES.items():
    f = SITE / f"{slug}.html"
    check(f.exists(), f"{slug}.html missing: run python3 00-hq/tools/legal_pages.py")
    if not f.exists():
        continue
    raw = f.read_text(encoding="utf-8")
    check(raw == gen.page(slug, title, desc, body), f"{slug}.html is stale: rerun 00-hq/tools/legal_pages.py")
    for must in [gen.SELLER, gen.ADDRESS, gen.UDYAM, gen.EMAIL, gen.SUPPORT, "Grievance officer", "within 48 hours", "one month"]:
        check(must in raw, f"{slug}: missing seller detail {must!r}")
    for s in SECTIONS[slug]:
        check(s in raw, f"{slug}: missing section {s!r}")
    for other in ("/terms", "/refunds", "/shipping", "/privacy"):
        check(f'href="{other}"' in raw, f"{slug}: no link to {other}")
    draft = 'class="todo"' in raw or not gen.LAWYER_REVIEWED
    has_banner = '<p class="draft" role="note">' in raw
    noindex = 'name="robots" content="noindex"' in raw
    in_map = f"https://kalpalabs.dpdns.org/{slug}<" in sitemap
    if draft:
        check(has_banner and noindex, f"{slug}: still a draft, so it needs the draft banner and noindex")
        check(not in_map, f"{slug}: still a draft, so it must stay out of the sitemap")
    else:
        check(not has_banner and not noindex, f"{slug}: no blanks left, so drop the banner and noindex")
        check(in_map, f"{slug}: final, so add it to sitemap.xml")
    check(f'<link rel="canonical" href="https://kalpalabs.dpdns.org/{slug}">' in raw, f"{slug}: canonical")
    ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', raw, re.S)
    check(ld and json.loads(ld.group(1))["@type"] == "WebPage", f"{slug}: JSON-LD")
    text = re.sub(r"<[^>]+>", " ", raw.split("</style>", 1)[-1])
    for pat in LEAKS:
        check(not re.search(pat, text, re.I), f"{slug}: internal detail {pat!r} in page text")
    check(raw.count("<h1") == 1, f"{slug}: needs exactly one h1")
    check("<table>" not in raw or '<th scope="col">' in raw, f"{slug}: table headers need scope")

refunds = (SITE / "refunds.html").read_text(encoding="utf-8")
check(f'mailto:{gen.SUPPORT}?subject=Refund' in refunds, "refunds: refund requests go to the support email")
check(f'emails <a href="mailto:{gen.SUPPORT}"' in (SITE / "shipping.html").read_text(encoding="utf-8")
      or f'email <a href="mailto:{gen.SUPPORT}"' in (SITE / "shipping.html").read_text(encoding="utf-8"),
      "shipping: missing deliveries go to the support email")
for p in PRODUCTS:
    check(f"<td>{p}" in refunds, f"refunds: no refund row for {p}")

# Akhil, 13 Dec 2026: BotBhai "No refunds after 7 days". The page said the opposite until 24 Dec; keep both facts true.
bot = refunds.split("<td>BotBhai</td>")[1].split("</tr>")[0]
check("full refund within 7 days of paying" in bot and "no refund after the first 7 days" in bot, "refunds: BotBhai row must follow Akhil's rule (7 days, then none)")
check("months not yet started" not in bot, "refunds: BotBhai row promises money back after 7 days")
check("doesn't work as agreed" in bot and "Consumer Protection Act" in refunds, "refunds: faulty-service rights must stay on the page")

# The site footer and the pay pages should be able to reach these pages once live; until then nothing else links them.
print("\n".join("FAIL " + m for m in fails) or "PASS legal pages")
sys.exit(1 if fails else 0)
