"""A192: the built Ledger Peaks site passes the 20 SEO checks and keeps a strict CSP (no inline scripts)."""
import importlib.util, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _build():
    spec = importlib.util.spec_from_file_location("lp_site", ROOT / "06-finops/site/build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(), mod.SITE


def test_site_passes_seo_checks():
    dist, site = _build()
    r = subprocess.run([sys.executable, str(ROOT / "00-hq/site/tests/test_seo.py"), str(dist), site], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-2000:]


def test_no_inline_scripts_and_headers_set():
    dist, _ = _build()
    for page in dist.glob("*.html"):
        assert not re.search(r"<script>(?!\s*$)", page.read_text()), f"inline script left in {page.name}"
        assert "../../" not in page.read_text(), f"repo-relative path left in {page.name}"
        assert " onclick=" not in page.read_text(), f"inline handler left in {page.name}"
    h = (dist / "_headers").read_text()
    for k in ("Strict-Transport-Security", "Content-Security-Policy", "Permissions-Policy", "frame-ancestors 'none'", "X-Content-Type-Options"):
        assert k in h
    assert "Disallow: /api/" in (dist / "robots.txt").read_text()


# ---- audit 17 Dec 2026 fixes ----
def _contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_sample_card_label_is_readable_in_light_and_dark():
    landing = (ROOT / "06-finops/design/landing.html").read_text()
    assert ".hero .peek .eyebrow{color:var(--muted)}" in landing, "the light sample card inside the dark hero needs --muted"
    tokens = (ROOT / "00-hq/design/tokens.css").read_text()
    blocks = re.findall(r"--panel:(#[0-9A-Fa-f]{6});[^}]*?--muted:(#[0-9A-Fa-f]{6})|--muted:(#[0-9A-Fa-f]{6});[^}]*?--panel:(#[0-9A-Fa-f]{6})", tokens)
    pairs = [(m[0], m[1]) if m[0] else (m[3], m[2]) for m in blocks]
    assert len(pairs) >= 2, "light and dark token blocks"
    for panel, muted in pairs:
        assert _contrast(panel, muted) >= 4.5, (panel, muted, _contrast(panel, muted))


def test_sample_page_has_a_real_h1_and_a_way_forward():
    dist, _ = _build()
    t = (dist / "sample-x-ray.html").read_text()
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, flags=re.S).group(1).strip()
    assert h1 == "Chaiwala AI (sample)", h1
    assert 'href="/#xray"' in t and "Get my free X-ray" in t
    assert "mailto:" in t
    assert 'href="/#xray"' not in (ROOT / "06-finops/design/xray.html").read_text(), "client reports keep their own note"


def test_monthly_plans_are_marked_coming_soon_everywhere():
    landing = (ROOT / "06-finops/design/landing.html").read_text()
    cards = re.findall(r'<div class="card price[^"]*">(.*?)</div>', landing, flags=re.S)
    monthly = [c for c in cards if "a month" in c]
    assert len(monthly) == 2 and all("coming soon" in c and "not on sale yet" in c for c in monthly), monthly
    dist, _ = _build()
    llms = (dist / "llms.txt").read_text()
    assert "coming soon" in llms and "not on sale yet" in llms and "not live yet" not in llms


def test_fonts_are_cached_and_the_form_api_has_a_function():
    dist, _ = _build()
    h = (dist / "_headers").read_text()
    assert re.search(r"/vendor/fonts/\*\n  Cache-Control: public, max-age=31536000, immutable", h)
    fn = (ROOT / "06-finops/site/functions/xray-intake.mjs").read_text()
    assert "path: '/api/xray-intake'" in fn and "XRAY_INTAKE_ON" in fn
    toml = (ROOT / "06-finops/site/netlify.toml").read_text()
    assert 'publish = "_dist"' in toml and 'directory = "functions"' in toml
