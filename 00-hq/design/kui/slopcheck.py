#!/usr/bin/env python3
"""Kalpa slop check: Impeccable's 63 anti-pattern rules on every rendered public page (Akhil's reel, 23 Dec 2026).

Impeccable (github.com/pbakaus/impeccable, Apache-2.0) lists 63 rules that flag the generic "AI look" (slop) and long-standing
quality defects. slopcheck.js re-implements them from their published descriptions; this runner adds the four that need the
browser itself (script-error, hover-layout-shift) or our design system (design-system-font, design-system-font-size), serves
the sites, renders every public page at 390 px light and dark and 1280 px light, and scores each page.

  python3 00-hq/design/kui/slopcheck.py                  # report, exit 1 on any slop finding
  python3 00-hq/design/kui/slopcheck.py --json out.json  # also write every finding
  python3 00-hq/design/kui/slopcheck.py --pages /kits/ /pinveil/   # only these (prefix match)
  python3 00-hq/design/kui/slopcheck.py --dir PATH       # also check a built folder (the Tab Lifeboat popup and settings in CI)

Score per page: 100, minus 8 for each distinct slop rule and 3 for each distinct quality rule it trips (floor 0).
A deliberate exception is waived in the page itself with data-impeccable-ignore="rule-id", as Impeccable does, so it is visible.
"""
import argparse
import functools
import http.server
import json
import os
import re
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
JS = (Path(__file__).parent / "slopcheck.js").read_text(encoding="utf-8")
SITES = {"hq": ROOT / "00-hq/site", "pinveil": ROOT / "08-microapps/pinveil"}
SKIP = ("node_modules", "/examples/", "/vendor/", "/dev/", "/test/", "/spec/", "/kui/", "/sdk/", "/status/")
SLOP_RULES = {"side-tab", "border-accent-on-rounded", "overused-font", "flat-type-hierarchy", "gradient-text", "ai-color-palette",
              "cream-palette", "nested-cards", "monotonous-spacing", "bounce-easing", "pulsing-dot", "blinking-cursor",
              "shape-assembled-illustration", "dark-glow", "radial-halo", "radial-spotlight-glow", "marquee", "icon-tile-stack",
              "italic-serif-display", "hero-eyebrow-chip", "kicker-above-heading", "numbered-section-labels", "em-dash-overuse",
              "marketing-buzzword", "aphoristic-cadence", "oversized-h1", "extreme-negative-tracking", "gpt-thin-border-wide-shadow",
              "repeating-stripes-gradient", "codex-grid-background", "theater-slop-phrase"}
# the shared type system (00-hq/design/kui/kalpa-ui.css): faces and the phone sizes of the scale (390 px wide)
FACES = {"ibm plex sans", "ibm plex mono", "noto sans telugu", "noto sans devanagari",
         "ui-sans-serif", "system-ui", "ui-monospace",
         "anek telugu label",  # BotBhai: a 2 KB subset for the one Telugu word on the language button (A302, keeps 124 KB off the first load)
         "sans-serif", "monospace", "apple color emoji", "segoe ui emoji", "noto color emoji"}
SIZES = {12, 13, 14, 16, 18, 20, 24, 30, 36}

CREAM = """(() => { const c = getComputedStyle(document.body).backgroundColor, h = getComputedStyle(document.documentElement).backgroundColor;
  const m = /rgba?\\(([^)]+)\\)/.exec(c !== 'rgba(0, 0, 0, 0)' ? c : h); if (!m) return null; const [r, g, b] = m[1].split(/[ ,]+/).map(Number);
  return [r, g, b]; })()"""
DESIGN = """(sizes) => { const out = []; const faces = new Set(); const offSizes = new Set();
  for (const e of document.body.querySelectorAll('*')) { if (!e.getClientRects().length || e.closest('svg')) continue;
    const own = [...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim()); if (!own) continue;
    const s = getComputedStyle(e); faces.add(s.fontFamily.split(',')[0].replace(/["']/g, '').trim().toLowerCase());
    const fs = parseFloat(s.fontSize); if (!sizes.includes(Math.round(fs)) && Math.abs(fs - Math.round(fs)) < 0.01 && !e.closest('.fig,code,pre,kbd,.mono')) offSizes.add(Math.round(fs) + 'px ' + e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.split(' ')[0] : '')); }
  return { faces: [...faces], offSizes: [...offSizes].slice(0, 6) }; }"""
HOVER = """() => { const out = []; const els = [...document.querySelectorAll('a.btn, button, .btn, nav a, .item, .row')].filter(e => e.getClientRects().length).slice(0, 40);
  return els.map((e, i) => { e.setAttribute('data-sc-h', i); return i; }); }"""


def page_paths(prefixes):
    for name, site in SITES.items():
        for p in sorted(site.rglob("*.html")):
            s = str(p)
            if any(k in s for k in SKIP):
                continue
            t = p.read_text(encoding="utf-8", errors="ignore")
            if "<html" not in t.lower() or 'http-equiv="refresh"' in t:
                continue
            rel = "/" + str(p.relative_to(site)).replace("index.html", "")
            key = ("/pinveil" if name == "pinveil" else "") + rel
            if prefixes and not any(key.startswith(x) for x in prefixes):
                continue
            yield name, rel, key


def serve(directory):
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(directory))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def check_page(ctx_factory, url, path):
    found, errors = [], []
    for width, scheme in ((390, "light"), (390, "dark"), (1280, "light")):
        ctx = ctx_factory(width, scheme)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(str(e)[:120]))
        # the PinVeil dashboard needs its API; signed out is the state every visitor sees first
        pg.route("**/pinveil/api/v1/**", lambda r: r.fulfill(status=401, content_type="application/json", body="{}"))
        try:
            pg.goto(url, wait_until="networkidle", timeout=20000)
        except Exception:
            pass
        pg.wait_for_timeout(400)
        try:
            res = pg.evaluate(JS)
        except Exception as e:
            res = [{"rule": "script-error", "kind": "quality", "el": "slopcheck", "note": str(e)[:100]}]
        for f in res:
            if f["rule"] == "low-contrast" and scheme == "light" and width == 1280:
                continue  # contrast is judged on the phone renders
            f["view"] = f"{width}-{scheme}"
            found.append(f)
        if width == 390 and scheme == "light":
            rgb = pg.evaluate(CREAM)
            if rgb:
                r, g, b = rgb
                if min(r, g, b) > 200 and r - b >= 8 and r >= g >= b:
                    found.append({"rule": "cream-palette", "kind": "slop", "el": "body", "note": f"rgb({r},{g},{b})", "view": "390-light"})
            d = pg.evaluate(DESIGN, sorted(SIZES))
            bad = [f for f in d["faces"] if f not in FACES]
            for f in bad:
                found.append({"rule": "design-system-font", "kind": "quality", "el": "page", "note": f, "view": "390-light"})
            if d["offSizes"]:
                found.append({"rule": "design-system-font-size", "kind": "quality", "el": "page", "note": ", ".join(d["offSizes"]), "view": "390-light"})
        if width == 1280:
            n = pg.evaluate(HOVER)
            for i in n:
                loc = pg.locator(f'[data-sc-h="{i}"]')
                try:
                    box0 = pg.evaluate("i => { const e = document.querySelector(`[data-sc-h='${i}']`); const p = e.parentElement; return [e, ...p.children].map(c => [c.offsetLeft, c.offsetTop, c.offsetWidth, c.offsetHeight]); }", i)
                    loc.hover(timeout=1500)
                    pg.wait_for_timeout(260)
                    box1 = pg.evaluate("i => { const e = document.querySelector(`[data-sc-h='${i}']`); const p = e.parentElement; return [e, ...p.children].map(c => [c.offsetLeft, c.offsetTop, c.offsetWidth, c.offsetHeight]); }", i)
                    if any(abs(a - b) > 1 for x, y in zip(box0, box1) for a, b in zip(x, y)):
                        found.append({"rule": "hover-layout-shift", "kind": "quality", "el": pg.evaluate("i => { const e = document.querySelector(`[data-sc-h='${i}']`); return e.tagName.toLowerCase() + ' ' + (e.innerText || '').trim().slice(0, 30); }", i), "note": "", "view": "1280-light"})
                except Exception:
                    pass
                pg.mouse.move(0, 0)
        ctx.close()
    for e in sorted(set(errors))[:3]:
        found.append({"rule": "script-error", "kind": "quality", "el": "page", "note": e, "view": "-"})
    # one finding per (rule, element)
    seen, uniq = set(), []
    for f in found:
        k = (f["rule"], f["el"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq


def score(findings):
    slop = {f["rule"] for f in findings if f["rule"] in SLOP_RULES}
    qual = {f["rule"] for f in findings if f["rule"] not in SLOP_RULES}
    return max(0, 100 - 8 * len(slop) - 3 * len(qual)), sorted(slop), sorted(qual)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--pages", nargs="*")
    ap.add_argument("--dir", action="append", default=[])
    ap.add_argument("--chromium", default=os.environ.get("SLOPCHECK_CHROMIUM"))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    from playwright.sync_api import sync_playwright
    servers = {k: serve(v) for k, v in SITES.items()}
    targets = [(f"{servers[n][1]}{rel}", key) for n, rel, key in page_paths(a.pages)]
    for d in a.dir:
        srv, base = serve(d)
        for p in sorted(Path(d).rglob("*.html")):
            targets.append((f"{base}/{p.relative_to(d)}", f"{Path(d).name}/{p.relative_to(d)}"))
    report, total_slop = {}, 0
    with sync_playwright() as p:
        kw = {"args": ["--no-sandbox", "--font-render-hinting=none"]}
        if a.chromium:
            kw["executable_path"] = a.chromium
            kw["args"] += ["--single-process", "--no-zygote"]
        holder = {}

        def ctx_factory(width, scheme):
            # a fresh browser per render: the single-process browser used locally does not survive closing contexts
            if a.chromium:
                if holder.get("b"):
                    holder["b"].close()
                holder["b"] = p.chromium.launch(**kw)
            elif not holder.get("b"):
                holder["b"] = p.chromium.launch(**kw)
            return holder["b"].new_context(viewport={"width": width, "height": 844 if width < 600 else 900}, color_scheme=scheme,
                                           reduced_motion="no-preference", is_mobile=width < 600, has_touch=width < 600)
        for url, key in targets:
            f = check_page(ctx_factory, url, key)
            sc, slop, qual = score(f)
            report[key] = {"score": sc, "slop": slop, "quality": qual, "findings": f}
            total_slop += len(slop)
            if not a.quiet:
                print(f"{sc:3d}  {key:48s} slop: {', '.join(slop) or '-'} | quality: {', '.join(qual) or '-'}")
        if holder.get("b"):
            holder["b"].close()
    if a.json:
        Path(a.json).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    avg = sum(v["score"] for v in report.values()) / max(1, len(report))
    print(f"slopcheck: {len(report)} pages, average {avg:.1f}/100, {total_slop} slop rule hits")
    sys.exit(1 if total_slop else 0)


if __name__ == "__main__":
    main()
