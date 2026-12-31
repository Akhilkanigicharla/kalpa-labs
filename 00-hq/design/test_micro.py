"""Kalpa micro-interactions kit, static checks (stdlib only, runs in the design job of quality.yml).

  python3 00-hq/design/test_micro.py

1. MICRO-20.md lists the 20 rows in order, each with a status, and every "kit" row's hook exists in micro.css / micro.js
   and has a section on the demo page;
2. the kit stays small, offline, passive, innerHTML-free, CSP-safe and motion-aware (reduced motion + forced colours);
3. colours come from tokens.css only, and tap targets are at least 44 px.
"""
import gzip, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
css = (HERE / "micro.css").read_text(encoding="utf-8")
js = (HERE / "micro.js").read_text(encoding="utf-8")
doc = (HERE / "MICRO-20.md").read_text(encoding="utf-8")
demo = (HERE / "micro-demo.html").read_text(encoding="utf-8")
fails = []
check = lambda ok, what: ok or fails.append(what)

rows = re.findall(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) \|", doc, re.M)
check([int(r[0]) for r in rows] == list(range(1, 21)), f"MICRO-20.md must list rows 1-20 in order, found {[r[0] for r in rows]}")
STATUSES = {"kit", "existing", "later", "not relevant", "never"}
kit_rows = []
for num, name, status, hook in rows:
    status = status.strip()
    check(status in STATUSES, f"row {num} ({name.strip()}): status {status!r} is not one of {sorted(STATUSES)}")
    if status != "kit":
        continue
    kit_rows.append(num)
    for cls in re.findall(r"kl-i-[a-z-]+", hook):
        check(f".{cls}" in css or cls in js, f"row {num} ({name.strip()}): hook .{cls} is not in micro.css/micro.js")
    for attr in re.findall(r"data-kl-[a-z-]+", hook):
        check(attr in js, f"row {num} ({name.strip()}): {attr} is not handled in micro.js")
    for fn in re.findall(r"KlMicro\.(\w+)", hook):
        check(re.search(rf"\b{fn}\b", js.split("window.KlMicro")[-1]), f"row {num}: KlMicro.{fn} is not exported")
    check(f">{num}. " in demo or f">{num} and " in demo or f" and {num}. " in demo, f"row {num} ({name.strip()}) has no section in micro-demo.html")
check(len(kit_rows) >= 6, f"the kit must build at least the 6 agreed rows, has {kit_rows}")

# 2 small, safe, motion-aware
for name, text in (("micro.css", css), ("micro.js", js)):
    check(len(gzip.compress(text.encode())) < 4096, f"{name} must stay under 4 KB gzipped")
    check(len(text.splitlines()) <= 300, f"{name} must stay at or under 300 lines")
code = re.sub(r"/\*.*?\*/|//[^\n]*", "", js, flags=re.S)
check("innerHTML" not in code and "insertAdjacentHTML" not in js and "eval(" not in js, "micro.js must not build HTML from strings")
check(not re.search(r"\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon", code), "micro.js must not use the network")
check(code.count("addEventListener(") == code.count("{ passive: true }") + code.count("{ once: true }"),
      "every micro.js listener must be passive (only the one-time DOMContentLoaded is exempt)")
check(not re.search(r"\.style\.(?!setProperty\('--|removeProperty\('--)", js), "micro.js may only set custom properties (--*) on style")
check("@media (prefers-reduced-motion:reduce)" in css, "micro.css needs a reduced-motion block")
check("@media (forced-colors:active)" in css, "micro.css needs a forced-colours block")
check("Content-Security-Policy" in demo and "'unsafe-inline'" not in demo, "demo page must keep a strict CSP")
check('name="robots" content="noindex' in demo, "demo page must be noindex")
check(not re.search(r"<script>(?!\s*</script>)|\sstyle=\"|\son[a-z]+=", demo), "demo page must have no inline script, style or on* handler")

# 3 tokens only, 44 px targets
check(not re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", css), "micro.css must use tokens.css colours only (no hex or rgb)")
for sel in (".kl-i-acc>summary", ".kl-i-bell", ".kl-i-toast>button", ".kl-i-swipe>.kl-i-del"):
    rule = re.search(re.escape(sel) + r"\{([^}]*)\}", css)
    check(rule and re.search(r"min-height:4[4-9]px|min-height:[5-9]\dpx", rule.group(1)), f"{sel} needs min-height 44px or more")
check(re.search(r"\.kl-i-slide\{[^}]*height:5[6-9]px", css), ".kl-i-slide track must be at least 56px tall (48px thumb)")

if fails:
    print("\n".join("FAIL " + f for f in fails))
    raise SystemExit(1)
print(f"PASS micro kit: 20 rows, kit rows {', '.join(kit_rows)}")
