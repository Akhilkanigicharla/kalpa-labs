#!/usr/bin/env python3
"""Kalpa UI system checks (UI pass 23 Dec 2026; Akhil: "you made shitty job with ui and fonts").

The 291-item standard checked code rules (focus ring, alt text, tap size) but nothing stopped a page from using its own
fonts and its own sizes, so the live worlds drifted into four looks. These checks keep one system:
  1. the copies of 00-hq/design/kui/ match the source (node 00-hq/design/kui/sync.mjs --check)
  2. every public page loads kalpa-ui.css, after its own stylesheets
  3. no served stylesheet names a retired face (Rozha One, Anek Latin) in a rule
  4. served CSS sets text sizes from the scale: no hand-set font-size of 14 px or more outside SVG drawings
Run: python3 00-hq/design/kui/test_kui.py
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SITES = [ROOT / "00-hq/site", ROOT / "08-microapps/pinveil"]
SKIP = ("node_modules", "/examples/", "/vendor/", "/dev/", "/test/", "/spec/")
SERVED_CSS = ["00-hq/site/v2-home/home.css", "00-hq/site/v2/kalpa-v2.css", "00-hq/site/map-story/ms.css",
              "00-hq/site/chat-vault/cv.css", "00-hq/site/tab-lifeboat/site.css", "00-hq/site/tab-lifeboat/lantern.css",
              "08-microapps/pinveil/styles.css", "04-extensions/site/site.css"]
fails = []


def pages():
    for site in SITES:
        for p in site.rglob("*.html"):
            if not any(s in str(p) for s in SKIP):
                yield p


r = subprocess.run(["node", str(ROOT / "00-hq/design/kui/sync.mjs"), "--check"], capture_output=True, text=True)
if r.returncode:
    fails.append("kui copies drift: " + r.stdout.strip().splitlines()[-1])

n = 0
for p in pages():
    t = p.read_text(encoding="utf-8", errors="ignore")
    if "<html" not in t.lower():
        continue
    n += 1
    head = t.split("</head>", 1)[0]  # a late link in <body> (tap.css) carries no type rules
    links = re.findall(r'<link rel="stylesheet" href="([^"]+)"', head)
    rel = p.relative_to(ROOT)
    if not any(h.endswith("kalpa-ui.css") for h in links):
        fails.append(f"{rel}: does not load kalpa-ui.css")
    elif not links[-1].endswith("kalpa-ui.css"):
        fails.append(f"{rel}: kalpa-ui.css must be the last stylesheet (found {links[-1]} after it)")

for rel in SERVED_CSS:
    css = (ROOT / rel).read_text(encoding="utf-8")
    body = re.sub(r"@font-face\{[^}]*\}", "", css)
    for face in ("Rozha One", "Anek Latin"):
        if face in body:
            fails.append(f"{rel}: a rule still names the retired face {face}")
    for m in re.finditer(r"([^{}]*)\{([^}]*)\}", body):
        sel, decl = m.group(1), m.group(2)
        if re.search(r"\bsvg\b|\.fig\b|text\b", sel):
            continue  # SVG drawing units, not the page scale
        for px in re.findall(r"font(?:-size)?:\s*(?:\d{3} )?(\d+(?:\.\d+)?)px", decl):
            if float(px) >= 14:
                fails.append(f"{rel}: '{sel.strip()[:40]}' sets {px}px by hand; use var(--t-*)")

if fails:
    print("FAIL kui:\n  " + "\n  ".join(fails[:40]))
    sys.exit(1)
print(f"PASS kui: {n} pages load kalpa-ui.css last, copies in sync, no retired faces, sizes on the scale")
