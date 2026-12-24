"""Build the Ledger Peaks app into 06-finops/site/_dist exactly as the company site serves it (rebuild, 24 Dec 2026).

  python3 06-finops/site/build.py            # SITE_URL env overrides the host (default: the company site)

The product lives in 06-finops/app and ships at https://kalpalabs.dpdns.org/ledger-peaks/ through
00-hq/launch/stage_apps.sh (only with LEDGERPEAKS_LIVE=1, after Akhil's go). This script makes a local copy of that layout
for the tests and checks (SEO 20, tap feel at 390 px, Playwright flows in tests/test_app_ui.py, eng_check "finops-site"):
  _dist/                   the committed company site (00-hq/site, without tests, notes, node_modules and function code),
                           so every shared file the app links to ("tap.js", tap.css, motion.*, region.js, v2/, kui/, fonts,
                           favicons, the legal pages) is there as it is live;
  _dist/ledger-peaks/      the app (index.html, lp.css, og.png, js/, data/), added to the sitemap and llms.txt;
  _dist/netlify/functions/ only the route lines of the company's functions (so link checks know /apps/pay/:item exists);
  _dist/_headers           the extra /ledger-peaks/* policy that 00-hq/site/netlify.toml sends.
Not deployed here (rule 9).
"""
import os, re, shutil, subprocess
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
APP = ROOT / "06-finops/app"
CO = ROOT / "00-hq/site"
DIST = HERE / "_dist"
SITE = os.environ.get("SITE_URL", "https://kalpalabs.dpdns.org").rstrip("/")
SKIP = {"tests", "netlify", "node_modules", "v2-home"}
SKIP_FILES = {"package.json", "package-lock.json", "lighthouserc.json", "test_headers.py", "netlify.toml"}

# The /ledger-peaks/* policy that 00-hq/site/netlify.toml adds on top of the site-wide one: no inline script or style,
# the worker from this site only, network only to this site (prices and the pack check).
CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; "
       "worker-src 'self'; manifest-src 'self'; frame-src 'none'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'; "
       "object-src 'none'; upgrade-insecure-requests")

LLMS = """
## Ledger Peaks

Ledger Peaks, by Kalpa Labs, is an AI cost X-ray: drop the usage exports you already have (OpenAI, Anthropic, Azure OpenAI, AWS Bedrock, Google Vertex AI, OpenRouter, LiteLLM, Langfuse or a plain CSV) and the browser shows cost per customer, feature and model, daily spikes, a month-end forecast and savings what-ifs from live public model prices. Files are read on the visitor's device and never uploaded.

- [Ledger Peaks X-ray]({site}/ledger-peaks/): free, no sign-up.
- [Audit pack]({site}/ledger-peaks/#pack): one payment (₹4,999 in India, US$299 elsewhere); guardrails policies, evidence mapped to NIST AI RMF and ISO/IEC 42001 controls, EU AI Act dates and a 30-day monitoring setup. Evidence for the buyer's own review, not a certification.
"""


def build():
    shutil.rmtree(DIST, ignore_errors=True)
    files = subprocess.run(["git", "ls-files", "-z", "--", "."], cwd=CO, capture_output=True, check=True).stdout.decode().split("\0")
    for f in filter(None, files):
        parts = Path(f).parts
        if parts[0] in SKIP or f in SKIP_FILES or f.endswith(".md") or Path(f).name.startswith("."):
            continue
        (DIST / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(CO / f, DIST / f)
    shutil.copytree(APP, DIST / "ledger-peaks")
    # the company's function routes, as comments only (no code), so the link checks know /apps/pay/:item is served
    routes = [f"// {fn.name}: {m.group(0)}" for fn in sorted((CO / "netlify/functions").glob("*.mjs"))
              for m in [re.search(r"config\s*=\s*\{[^}]*\}", fn.read_text())] if m]
    (DIST / "netlify/functions").mkdir(parents=True)
    (DIST / "netlify/functions/routes.mjs").write_text("// Route lines of 00-hq/site/netlify/functions, for local link checks.\n" + "\n".join(routes) + "\n")
    sm = DIST / "sitemap.xml"
    sm.write_text(sm.read_text().replace("</urlset>", f"  <url><loc>{SITE}/ledger-peaks/</loc><lastmod>{date.today().isoformat()}</lastmod></url>\n</urlset>"))
    llms = DIST / "llms.txt"
    llms.write_text(llms.read_text().rstrip("\n") + "\n" + LLMS.format(site=SITE))
    (DIST / "_headers").write_text(
        "/ledger-peaks/data/*\n  Cache-Control: public, max-age=3600\n"
        "/*\n  Strict-Transport-Security: max-age=31536000; includeSubDomains\n  X-Frame-Options: DENY\n"
        "  X-Content-Type-Options: nosniff\n  Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=(), usb=()\n"
        "  Referrer-Policy: strict-origin-when-cross-origin\n  Cross-Origin-Opener-Policy: same-origin\n"
        f"  Content-Security-Policy: {CSP}\n")
    return DIST


if __name__ == "__main__":
    print(build())
