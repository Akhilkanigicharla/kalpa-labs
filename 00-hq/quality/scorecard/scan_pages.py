"""Kalpa site scorecard, page pass (22 Dec 2026, Akhil: "you made shitty job in UI and frontend and backend and
security and fonts and pages"). Measures every page with independent open-source tools; it grades nothing by itself.

  python3 scan_pages.py --base URL --paths paths.txt --shard 0/3 --out DIR

Per page:
  - Lighthouse (Apache-2.0, GoogleChrome/lighthouse) mobile + desktop: performance, accessibility, best practices, SEO,
    plus the failing audits' ids.
  - axe-core (MPL-2.0, dequelabs) at 390 px light + dark and 1366 px: violations by impact.
  - W3C Nu HTML Checker (vnu.jar, MIT): HTML errors.
  - Playwright Chromium (Apache-2.0): console errors, failed requests, sideways scroll at 390 px, tap targets under
    44x44 px, text under 12 px, font families/sizes/weights actually used, fonts that never loaded, SEO head tags,
    owner rules (street address, code repo link, internal words), and screenshots (390 light/dark, 1366 light).
Tools are run unmodified as test tools; nothing here ships.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

LH = os.environ.get("LH_BIN", "lighthouse")
AXE = os.environ["AXE_JS"]
VNU = os.environ.get("VNU_JAR")
# Owner rules (Akhil): no street address anywhere (17 Dec), no code repo link on public pages (22 Dec), client pages
# carry no internal agent/model/build talk (Nov). Words below are signals for a person to read, counted not judged.
REPO_LINK = re.compile(r"(github|gitlab)\.com/akhilkanigicharla", re.I)
ADDRESS = re.compile(r"\b(flat no|plot no|h\.?\s?no\.?|house no|door no|road no\.?|pin ?code)\s*[:#.]?\s*\d", re.I)
INTERNAL = re.compile(r"\b(openrouter|groq|gemini|claude|llama|n8n|agent team|ai agents? (?:team|swarm)|build status|"
                      r"github actions|netlify function)\b", re.I)

PAGE_JS = r"""() => {
  const vis = e => { const s = getComputedStyle(e), r = e.getBoundingClientRect();
    return s.visibility !== 'hidden' && s.display !== 'none' && r.width > 0 && r.height > 0; };
  const fam = {}, size = {}, weight = {}; let small = 0;
  for (const e of document.querySelectorAll('body *')) {
    if (!vis(e)) continue;
    const t = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!t) continue;
    const s = getComputedStyle(e);
    const f = s.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    fam[f] = (fam[f] || 0) + 1; size[s.fontSize] = (size[s.fontSize] || 0) + 1; weight[s.fontWeight] = (weight[s.fontWeight] || 0) + 1;
    if (parseFloat(s.fontSize) < 12) small++;
  }
  let taps = 0, tapEx = [];
  for (const e of document.querySelectorAll('a[href], button, input:not([type=hidden]), select, textarea, [role=button], summary')) {
    if (!vis(e)) continue; const r = e.getBoundingClientRect();
    const inline = e.tagName === 'A' && getComputedStyle(e).display === 'inline' && e.closest('p, li, td');
    if (!inline && (r.width < 44 || r.height < 44)) { taps++; if (tapEx.length < 4) tapEx.push((e.innerText || e.getAttribute('aria-label') || e.tagName).trim().slice(0, 30) + ` ${Math.round(r.width)}x${Math.round(r.height)}`); }
  }
  const fonts = [...document.fonts].map(f => ({family: f.family.replace(/["']/g, ''), weight: f.weight, status: f.status}));
  const m = n => document.querySelector(`meta[name="${n}"],meta[property="${n}"]`)?.content || null;
  return {
    sideways: document.documentElement.scrollWidth > window.innerWidth + 1,
    font_families: fam, font_sizes: size, font_weights: weight, text_under_12px: small,
    small_taps: taps, small_tap_examples: tapEx, fonts,
    title: document.title, description: m('description'), canonical: document.querySelector('link[rel=canonical]')?.href || null,
    og_image: m('og:image'), robots: m('robots'), h1: document.querySelectorAll('h1').length,
    imgs_no_alt: [...document.images].filter(i => !i.hasAttribute('alt')).length,
    jsonld: document.querySelectorAll('script[type="application/ld+json"]').length,
    lang: document.documentElement.lang || null, viewport: !!document.querySelector('meta[name=viewport]'),
    tap_feedback: !!document.querySelector('script[src*="tap"], link[href*="tap"]'),
    text: document.body.innerText.slice(0, 200000),
  };
}"""


def lighthouse(url, form):
    tmp = Path(f"/tmp/lh-{form}.json")
    tmp.unlink(missing_ok=True)
    cmd = [LH, url, "--quiet", "--output=json", f"--output-path={tmp}", "--max-wait-for-load=45000",
           "--chrome-flags=--headless=new --no-sandbox", "--only-categories=performance,accessibility,best-practices,seo"]
    if form == "desktop":
        cmd.append("--preset=desktop")
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        r = json.loads(tmp.read_text())  # a file, not stdout: a piped report was cut at 64 KB
    except Exception as e:  # noqa: BLE001  one bad page must not stop the scan
        return {"error": str(e)[:200]}
    cats = {k: (round(v["score"] * 100) if v.get("score") is not None else None) for k, v in r["categories"].items()}
    fails = sorted(k for k, a in r["audits"].items() if a.get("score") is not None and a["score"] < 0.9
                   and a.get("scoreDisplayMode") in ("binary", "numeric", "metricSavings"))
    met = {k: r["audits"][k].get("numericValue") for k in ("largest-contentful-paint", "cumulative-layout-shift",
                                                            "total-blocking-time", "first-contentful-paint") if k in r["audits"]}
    def items(k, f):
        return [str(f(i))[:160] for i in (r["audits"].get(k, {}).get("details") or {}).get("items", [])[:4]]
    why = {"console": items("errors-in-console", lambda i: (i.get("description") or "") + " " + (i.get("sourceLocation") or {}).get("url", "")),
           "inspector": items("inspector-issues", lambda i: i.get("issueType", "")),
           "bootup": items("bootup-time", lambda i: f"{i.get('url', '')} {round(i.get('scripting', 0))} ms")}
    return {"scores": cats, "failing": fails, "metrics": met, "why": why}


def vnu(url):
    if not VNU:
        return None
    try:
        out = subprocess.run(["java", "-jar", VNU, "--format", "json", "--exit-zero-always", url],
                             capture_output=True, text=True, timeout=120).stderr
        msgs = json.loads(out)["messages"]
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)[:200]}
    errs = [m for m in msgs if m.get("type") == "error"]
    return {"errors": len(errs), "examples": [m.get("message", "")[:120] for m in errs[:5]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--paths", required=True)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    i, n = map(int, a.shard.split("/"))
    paths = [p.strip() for p in Path(a.paths).read_text().splitlines() if p.strip()][i::n]
    out = Path(a.out)
    (out / "shots").mkdir(parents=True, exist_ok=True)
    axe = Path(AXE).read_text(encoding="utf-8")
    res = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for path in paths:
            url = a.base.rstrip("/") + path
            slug = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "home"
            row = {"path": path, "url": url}
            for form in ("mobile", "desktop"):
                row[f"lh_{form}"] = lighthouse(url, form)
            row["html"] = vnu(url)
            try:  # the raw end of the page: anything a host injects after </html> shows here
                row["html_tail"] = subprocess.run(["curl", "-fsSL", "--max-time", "20", url], capture_output=True, text=True).stdout[-600:]
            except Exception:  # noqa: BLE001
                row["html_tail"] = None
            row["axe"] = {}
            for name, vp, scheme in (("390-light", (390, 844), "light"), ("390-dark", (390, 844), "dark"),
                                     ("1366-light", (1366, 900), "light")):
                ctx = b.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme,
                                    device_scale_factor=2 if vp[0] == 390 else 1, is_mobile=vp[0] == 390, has_touch=vp[0] == 390)
                pg = ctx.new_page()
                cons, bad = [], []
                pg.on("console", lambda m, c=cons: c.append(m.text[:160]) if m.type == "error" else None)
                pg.on("requestfailed", lambda r, c=bad: c.append(r.url[:160]))
                pg.on("response", lambda r, c=bad: c.append(f"{r.status} {r.url[:150]}") if r.status >= 400 else None)
                try:
                    resp = pg.goto(url, wait_until="networkidle", timeout=45000)
                    row.setdefault("status", resp.status if resp else None)
                    pg.wait_for_timeout(600)
                    pg.screenshot(path=str(out / "shots" / f"{slug}--{name}.png"), full_page=False)
                    pg.evaluate(axe + "\n;true")  # via DevTools, so the page keeps its real CSP (a CSP bypass showed a blocked Netlify badge)
                    v = pg.evaluate("async () => (await axe.run(document, {resultTypes: ['violations']})).violations"
                                    ".map(v => ({id: v.id, impact: v.impact, n: v.nodes.length}))")
                    row["axe"][name] = v
                    if name == "390-light":
                        info = pg.evaluate(PAGE_JS)
                        text = info.pop("text")
                        html = pg.content()
                        info["owner_repo_link"] = bool(REPO_LINK.search(html))
                        info["owner_address_like"] = ADDRESS.findall(text)[:3]
                        info["internal_words"] = sorted({w.lower() for w in INTERNAL.findall(text)})
                        row["page"] = info
                    row.setdefault("console_errors", {})[name] = cons[:8]
                    row.setdefault("failed_requests", {})[name] = bad[:8]
                except Exception as e:  # noqa: BLE001
                    row.setdefault("errors", []).append(f"{name}: {str(e)[:200]}")
                ctx.close()
            res.append(row)
            print(f"done {path}", flush=True)
    (out / f"pages-{i}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    sys.exit(main())
