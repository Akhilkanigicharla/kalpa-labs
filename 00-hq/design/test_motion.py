"""Kalpa motion kit, static checks (stdlib only, runs in the design job of quality.yml).

  python3 00-hq/design/test_motion.py

1. MOTION-20.md lists all 20 transitions and every kit hook it names exists in motion.css / motion.js;
2. the kit stays small, offline, passive, innerHTML-free and motion-aware (reduced motion + forced colours);
3. the demo page is noindex, loads no inline script or style, and keeps a strict CSP.
The browser check (390 px, light + dark, reduced motion, real taps) is 00-hq/design/test_motion_feel.py.
"""
import gzip, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
css = (HERE / "motion.css").read_text(encoding="utf-8")
js = (HERE / "motion.js").read_text(encoding="utf-8")
doc = (HERE / "MOTION-20.md").read_text(encoding="utf-8")
demo = (HERE / "motion-demo.html").read_text(encoding="utf-8")
fails = []
check = lambda ok, what: ok or fails.append(what)

rows = re.findall(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \|", doc, re.M)
check([int(r[0]) for r in rows] == list(range(1, 21)), f"MOTION-20.md must list rows 1-20 in order, found {[r[0] for r in rows]}")
for num, name, hook in rows:
    for cls in re.findall(r"kl-m-[a-z-]+", hook):
        check(f".{cls}" in css or cls in js, f"row {num} ({name.strip()}): hook .{cls} is not in motion.css/motion.js")
    for attr in re.findall(r"data-kl-[a-z-]+", hook):
        check(attr in js, f"row {num} ({name.strip()}): {attr} is not handled in motion.js")
    for fn in re.findall(r"KlMotion\.(\w+)", hook):
        check(re.search(rf"\b{fn}\b", js.split("window.KlMotion")[-1]), f"row {num}: KlMotion.{fn} is not exported")
    check(f">{num}. " in demo, f"row {num} ({name.strip()}) has no section in motion-demo.html")

for name, text, budget in (("motion.css", css, 4000), ("motion.js", js, 3800)):
    size = len(gzip.compress(text.encode(), 9))
    check(size <= budget, f"{name} is {size} bytes gzipped (budget {budget})")
    check(not re.search(r"https?://|@import|url\(", text), f"{name} must not load anything from the network")

# served copies (pay pages load /motion.*; BotBhai build.py ships web/ copies into dist): run with --sync to refresh
COPIES = ["00-hq/site", "01-botbhai/botbhai/web", "02-jobcard/apps/photo-studio", "04-extensions/src/public"]  # shared motion kit copies: Photo Studio and Tab Lifeboat (25 Dec 2026)
ROOT = HERE.parents[1]
import sys
for d in COPIES:
    for f in ("motion.css", "motion.js"):
        dst = ROOT / d / f
        if "--sync" in sys.argv:
            dst.write_bytes((HERE / f).read_bytes())
        check(dst.exists() and dst.read_bytes() == (HERE / f).read_bytes(), f"{d}/{f} missing or differs from 00-hq/design (python3 00-hq/design/test_motion.py --sync)")

check("@media (prefers-reduced-motion:reduce)" in css, "motion.css needs a prefers-reduced-motion block")
check("@media (forced-colors:active)" in css, "motion.css needs a forced-colors block")
check(js.count("still()") >= 8, "every motion.js helper must check reduced motion")
check("innerHTML" not in js and "insertAdjacentHTML" not in js and "eval(" not in js, "motion.js must build DOM with textContent only")
for call in js.split("addEventListener(")[1:]:
    head = call.split(")")[0] + ")"
    check("passive: true" in call.split(";")[0], f"listener must be passive: addEventListener({head[:40]}")
check("setAttribute('style'" not in js, "motion.js must not set style attributes (blocked by the strict CSP)")
check(re.search(r"\(hover: hover\) and \(pointer: fine\)", js), "3D tilt must be limited to a fine pointer")
check("transition:all" not in css.replace(" ", ""), "no transition:all (animate transform/opacity only)")
for prop in ("width", "height", "top", "left", "margin-top"):
    check(not re.search(rf"transition:[^;}}]*\b{prop}\b", css), f"motion.css must not animate layout property {prop}")

# where the kit is wired in (Akhil, 22 Dec 2026: "Add it to those pages")
WIRED = {
    "01-botbhai/botbhai/web/index.src.html": ['href="/motion.css"', 'src="/motion.js" defer'],
    "01-botbhai/botbhai/web/page.js": ["kl-m-shimmer-text", "kl-m-skel kl-m-organic"],
    "00-hq/site/netlify/functions/_kits/pay-core.mjs": ['href="/motion.css"', 'src="/motion.js" defer', 'class="kl-m-box"', "paid(s.v,true)", "M.confetti(", "M.count("],
    "00-hq/site/netlify/functions/_apps/pay-core.mjs": ['href="/motion.css"', 'src="/motion.js" defer', 'class="kl-m-box"', "success(v,true)", "M.confetti(", "M.count("],
}
for rel, needles in WIRED.items():
    text = (ROOT / rel).read_text(encoding="utf-8")
    for n in needles:
        check(n in text, f"{rel}: motion kit wiring lost ({n})")
check('name="robots" content="noindex' in demo, "motion-demo.html must be noindex")
check("script-src 'self'" in demo and "'unsafe-inline'" not in demo, "motion-demo.html CSP must forbid inline script")
check(not re.search(r"<script>(?!\s*</script>)|<style>| style=\"| on[a-z]+=\"", demo), "motion-demo.html has inline script/style/handlers")
for f in ("tap.css", "tap.js", "motion.css", "motion.js"):
    check(f in demo, f"motion-demo.html must load {f}")

if fails:
    print("FAIL test_motion:\n  " + "\n  ".join(fails))
    raise SystemExit(1)
print(f"PASS test_motion: 20 rows, kit {len(gzip.compress(css.encode(), 9))} + {len(gzip.compress(js.encode(), 9))} bytes gzipped")
