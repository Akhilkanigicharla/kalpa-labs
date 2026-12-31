"""Ledger Peaks app as the company site serves it (06-finops/site/build.py -> _dist): SEO 20, strict CSP, no inline code,
honest wording, Kalpa page rules (support email, no street address, no code-repository link, legal links, tap + motion)."""
import importlib.util, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "06-finops/app"


def _build():
    spec = importlib.util.spec_from_file_location("lp_site", ROOT / "06-finops/site/build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(), mod.SITE


DIST, SITE = _build()
PAGE = (DIST / "ledger-peaks/index.html").read_text()
JS = {p.name: p.read_text() for p in (APP / "js").glob("*.js")}


def test_site_passes_seo_checks():
    r = subprocess.run([sys.executable, str(ROOT / "00-hq/site/tests/test_seo.py"), str(DIST), SITE], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_no_inline_script_style_or_handlers():
    scripts = re.findall(r"<script(?![^>]*\bsrc=)([^>]*)>", PAGE)
    assert all('type="application/ld+json"' in s for s in scripts), "only JSON-LD may be inline"
    assert not re.search(r"\sstyle=", PAGE), "no style attributes (the /ledger-peaks/ CSP has no 'unsafe-inline')"
    assert not re.search(r"\son[a-z]+=", PAGE), "no inline event handlers"
    assert "<style" not in PAGE


def test_csp_headers_for_the_app():
    h = (DIST / "_headers").read_text()
    csp = re.search(r"Content-Security-Policy: (.*)", h).group(1)
    for d in ("script-src 'self'", "style-src 'self'", "worker-src 'self'", "connect-src 'self'", "frame-ancestors 'none'", "object-src 'none'"):
        assert d in csp, d
    assert "unsafe" not in csp
    toml = (ROOT / "00-hq/site/netlify.toml").read_text()
    assert 'for = "/ledger-peaks/*"' in toml, "the company site sends the same strict policy under /ledger-peaks/"
    block = toml.split('for = "/ledger-peaks/*"', 1)[1].split("[[headers]]", 1)[0]
    assert "worker-src 'self'" in block and "style-src 'self';" in block


def test_every_local_asset_exists():
    for ref in re.findall(r'(?:src|href)="(/[^"#?]*)"', PAGE):
        if ref in ("/",) or ref.startswith("/apps/pay/"):
            continue
        p = DIST / ref.lstrip("/")
        assert p.exists() or p.with_suffix(".html").exists() or (p / "index.html").exists(), ref
    for f in ("tap.js", "motion.js", "region.js", "ledger-peaks/js/main.js", "ledger-peaks/js/worker.js", "ledger-peaks/data/prices.json", "ledger-peaks/data/sample.csv", "ledger-peaks/og.png"):
        assert (DIST / f).exists(), f
    assert '<script src="/tap.js" defer></script>' in PAGE and '<script src="/motion.js" defer></script>' in PAGE


def test_no_untrusted_html_sinks_in_app_code():
    for name, src in JS.items():
        assert not re.search(r"\.(innerHTML|outerHTML)\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function\(", src), name
        assert "setAttribute(\"style\"" not in src and "setAttribute('style'" not in src, name


def test_honest_wording_on_the_page():
    text = re.sub(r"<[^>]+>", " ", PAGE)
    assert not re.search(r"\bcompliant\b|\bcertified\b|\bguarantee[ds]?\b", text, re.I)
    assert "not a certification" in text.lower()
    assert not re.search(r"save (up to )?\d+ ?%", text, re.I), "no savings % that was not computed from the buyer's rows"


def test_kalpa_page_rules():
    assert "hustlerlobo29@gmail.com" in PAGE
    for link in ('href="/privacy"', 'href="/terms"', 'href="/refunds"'):
        assert link in PAGE
    assert not re.search(r"github\.com|gitlab\.com|bitbucket\.org", PAGE + "".join(JS.values()), re.I), "never link the code repository"
    assert not re.search(r"\b\d{1,4}[-/ ]?\d*,? ?(road|street|nagar|colony|lane)\b", PAGE, re.I), "no street address"
    assert 'lang="en"' in PAGE and 'name="viewport"' in PAGE


def test_prices_on_the_page_match_the_catalog():
    cat = json.loads((ROOT / "00-hq/site/netlify/functions/_apps/catalog.json").read_text())["items"]
    assert cat["ledgerpeaks-in"]["amount"] == 499900 and cat["ledgerpeaks-intl"]["amount"] == 29900
    assert "₹4,999" in PAGE and "$299" in PAGE
    # buying is closed until a test order works (Akhil, 31 Dec 2026); switch on_sale and the button back together
    assert not cat["ledgerpeaks-in"]["on_sale"] and not cat["ledgerpeaks-intl"]["on_sale"]
    assert "/apps/pay/ledgerpeaks" not in PAGE and "Buying opens soon" in PAGE and 'id="restore"' in PAGE
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', PAGE, re.S).group(1))
    offers = {(o["price"], o["priceCurrency"]) for g in ld["@graph"] for o in g.get("offers", [])}
    assert {("4999", "INR"), ("299", "USD"), ("0", "USD")} <= offers


def test_sitemap_and_llms_list_the_app():
    assert f"{SITE}/ledger-peaks/" in (DIST / "sitemap.xml").read_text()
    assert "Ledger Peaks" in (DIST / "llms.txt").read_text()


def test_bundled_files_stay_small_for_phones():
    assert (APP / "data/prices.json").stat().st_size < 400_000
    assert (APP / "data/sample.csv").stat().st_size < 300_000
    assert sum(p.stat().st_size for p in (APP / "js").glob("*.js")) < 200_000
