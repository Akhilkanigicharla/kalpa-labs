"""Kalpa tap feedback, static checks (stdlib only, runs in the design job of quality.yml).

  python3 00-hq/design/test_tap.py

1. every site copy of tap.css / tap.js equals 00-hq/design, and every public page links both (00-hq/tools/tap_sync.py --check);
2. tap.js stays small, passive, inline-free and motion-aware; tap.css never hides focus outlines or the grey flash without JS.
The browser check (real taps at 390 px, light + dark, reduced motion) is 00-hq/design/test_tap_feel.py.
"""
import gzip, importlib.util, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("tap_sync", HERE.parent / "tools" / "tap_sync.py")
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)

fails = []
check = lambda ok, what: ok or fails.append(what)

bad = ts.problems()
check(not bad, "tap_sync --check:\n  " + "\n  ".join(bad))

js = (HERE / "tap.js").read_text(encoding="utf-8")
css = (HERE / "tap.css").read_text(encoding="utf-8")
size = len(gzip.compress(js.encode(), 9))
check(size <= 3200, f"tap.js is {size} bytes gzipped (budget 3200)")
calls = js.split("addEventListener(")[1:]
for ev in ("pointerdown", "pointerup", "pointercancel", "touchstart", "click"):
    body = next((c for c in calls if c.startswith(f"'{ev}'")), "")
    check("passive: true" in body, f"{ev} listener must be passive")
check("prefers-reduced-motion: reduce" in js and "still.matches" in js, "tap.js must honour reduced motion")
check("forced-colors" in js and "forced-colors" in css, "Windows high-contrast mode must hide the ripple")
check(not re.search(r"innerHTML|eval\(|new Function|setAttribute\('style'|cssText\s*=", js), "no innerHTML, eval or inline style strings")
check("preventDefault" not in js, "tap.js must never cancel a tap, scroll or key")
check("data-no-tap" in js and "[data-tap]" in js, "opt-out (data-no-tap) and opt-in (data-tap) hooks")
check("outline" not in css and ":focus" not in css, "tap.css must not touch focus outlines")
check(re.search(r"html\.kl-tap-on\{-webkit-tap-highlight-color:transparent\}", css), "grey flash removed only once tap.js runs")
check("pointer-events:none" in css and "position:fixed" in css, "ripple layer is fixed and lets taps through")

# a page made by a generator must carry the tags too (the generator's own output, not a hand edit)
for gen, needle in (("03-kits/shop/build_shop.py", "tap.js"), ("01-botbhai/botbhai/tools/addon_pages.py", "/tap.js"),
                    ("01-botbhai/botbhai/tools/legal_pack.js", "/tap.js"), ("03-kits/tracker-app/build.py", '"tap.js"'),
                    ("01-botbhai/botbhai/build.py", '"tap.js"'), ("04-extensions/site/build.mjs", '"tap.js"'),
                    ("06-finops/site/build.py", '"tap.js"')):
    check(needle in (ts.ROOT / gen).read_text(encoding="utf-8"), f"{gen} must ship tap.css + tap.js")

if fails:
    print("FAIL\n- " + "\n- ".join(fails))
    raise SystemExit(1)
print(f"  ✓ tap feedback on {len(ts.PAGES)} pages + {len(ts.GENERATED)} generated folders, {len(ts.COPIES)} copies in sync, tap.js {size} B gzipped")
