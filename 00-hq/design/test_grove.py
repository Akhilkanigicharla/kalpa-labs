"""Kalpa grove kit, static checks (stdlib only, runs in the design job of quality.yml).

  python3 00-hq/design/test_grove.py          # --sync copies grove.css and grove.js to the site first

1. GROVE-10.md lists ten parts and every hook it names exists in the kit and on the demo page;
2. the kit is small, offline, safe under a strict CSP, and quiet for people who ask for less motion;
3. the parts are still on the pages buyers see, with no control that needs the script to be read.
The browser check (390 px, real touches, motion on and reduced) is 00-hq/design/test_grove_feel.py.
"""
import gzip, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
css, js, doc, demo = ((HERE / f).read_text(encoding="utf-8") for f in ("grove.css", "grove.js", "GROVE-10.md", "grove-demo.html"))
fails = []
check = lambda ok, what: ok or fails.append(what)

rows = re.findall(r"^\| (\d+) \| ([^|]+) \| `([^`]+)` \|", doc, re.M)
check([int(r[0]) for r in rows] == list(range(1, 11)), f"GROVE-10.md must list parts 1-10 in order, found {[r[0] for r in rows]}")
for num, name, hook in rows:
    check(hook in (js if hook.startswith("data-") else css), f"part {num} ({name}): {hook} is not in the kit")
    check(f">{num}. {name}<" in demo and hook in demo, f"part {num} ({name}) is not on grove-demo.html")

for name, text in (("grove.css", css), ("grove.js", js)):
    size = len(gzip.compress(text.encode(), 9))
    check(size <= 4096, f"{name} is {size} bytes gzipped (budget 4096)")
    check(not re.search(r"(?<!www\.w3\.org/)https?://(?!www\.w3\.org/2000/svg)|@import|url\(", text), f"{name} must not load anything")
    dst = ROOT / "00-hq/site" / name
    if "--sync" in sys.argv:
        dst.write_text(text, encoding="utf-8")
    check(dst.exists() and dst.read_text(encoding="utf-8") == text, f"00-hq/site/{name} differs (python3 00-hq/design/test_grove.py --sync)")

check(not re.search(r"innerHTML|insertAdjacentHTML|eval\(|setAttribute\('style'", js), "grove.js must build with DOM calls only (strict CSP)")
for call in js.split("addEventListener(")[1:]:
    check("passive: true" in call.split(";\n")[0] or "{ passive: true }" in call[:700], f"listener must be passive: {call[:40]}")
calm = css.split("@media (prefers-reduced-motion:reduce)")[-1]
for part in ("leaves", "branch", "turn", "pill", "buybar", "steps", "run"):
    check(f".kl-g-{part}" in calm, f"reduced motion must cover .kl-g-{part}")
check("@media (forced-colors:active)" in css, "grove.css needs a forced-colors block")
for m in re.finditer(r"transition(?:-property)?:([^;}]+)", css):
    for prop in re.findall(r"(?:^|,)\s*([a-z-]+)\s", m.group(1)):
        check(prop in ("transform", "opacity", "visibility", "stroke-dashoffset"), f"grove.css animates {prop} (layout or paint cost)")
loops = re.findall(r"([^{}]+)\{[^}]*animation:[^;}]*infinite", css)
check([s.strip() for s in loops] == [".kl-g-strip.is-on ul"], f"only the strip, which has a pause button, may loop: {loops}")
check(not re.search(r"<script>|<style>| style=\"| on[a-z]+=\"", demo) and "noindex" in demo, "grove-demo.html: no inline code, and noindex")

# where the kit is wired in, first the pages buyers see (Akhil, 24 Dec 2026)
WIRED = {
    "00-hq/site/index.html": ['href="/grove.css"', 'src="/grove.js" defer', 'class="lang kl-g-pick"', "kl-g-branch", "data-kl-turn=", "offer kl-g-light"],
    "00-hq/site/kits/ssc-cgl/index.html": ['href="/grove.css"', 'src="/grove.js" defer', "data-kl-leaves=", "kl-g-gallery", 'data-kl-buybar="#buy"', "offer kl-g-light"],
    "00-hq/site/netlify/functions/_kits/pay-core.mjs": ['href="/grove.css"', 'src="/grove.js" defer', "{on ? STEPS", 'G.step($("steps"),3)'],
}
for rel, needles in WIRED.items():
    text = (ROOT / rel).read_text(encoding="utf-8")
    for n in needles:
        check(n in text, f"{rel}: grove kit wiring lost ({n})")
for f in (ROOT / "00-hq/site/kits").glob("*/index.html"):
    text = f.read_text(encoding="utf-8")
    for src in re.findall(r'<img src="/kits/(img/[^"]+)"', text):
        check((ROOT / "00-hq/site/kits" / src).exists(), f"{f.parent.name}: picture {src} is missing")
    bar = re.search(r'kl-g-buybar.*?<a href="([^"]+)">([^<]+)<', text)
    check(not bar or (bar.group(2) == "Buy now") == ("/pay/" in bar.group(1)), f"{f.parent.name}: the buy bar says {bar and bar.group(2)} but opens {bar and bar.group(1)}")

if fails:
    print("FAIL test_grove:\n  " + "\n  ".join(fails)); raise SystemExit(1)
print(f"PASS test_grove: 10 parts, {len(gzip.compress(css.encode(), 9))} + {len(gzip.compress(js.encode(), 9))} bytes gzipped")
