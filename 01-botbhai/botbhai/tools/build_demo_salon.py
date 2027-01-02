#!/usr/bin/env python3
"""Builds the BotBhai sample salon page (customer chat beside the owner's side) into web/dist/demo-salon/.
   python3 tools/build_demo_salon.py                 → a draft copy, marked "do not index"
   SITE_URL=https://example.org/botbhai/sample-salon python3 tools/build_demo_salon.py   → with that canonical address
The folder is self-contained (own app.js, demo.css, tap.css, tap.js; only the fonts come from the site root), so it can
be copied to any path on the Kalpa site once the BotBhai page's owner and Akhil agree the link. Nothing here deploys."""
import json, os, pathlib, re, shutil, subprocess
root = pathlib.Path(__file__).resolve().parent.parent
src = root / "web" / "demo-salon"
out = pathlib.Path(os.environ.get("OUT", root / "web" / "dist" / "demo-salon")); out.mkdir(parents=True, exist_ok=True)
salon = json.loads(subprocess.check_output(["node", "-e", "const { SETUPS } = require('./setups/index.js'); const c = Object.assign({}, SETUPS.salon); delete c.quizBank; process.stdout.write(JSON.stringify(c));"], cwd=root))
tpl = json.loads((root / "setups" / "salon" / "templates.json").read_text())
reminders = {k: tpl[k]["body"] for k in ("day_before", "two_hours")}
for k, body in reminders.items():
    assert "{{1}}" in body and "http" not in body, f"reminder template {k} changed shape"
core = ["minor.js", "tz.js", "slots.js", "spelling.js", "guard.js", "timewords.js", "engine.js"]  # order matters: the engine picks up Slots and Minor from the page
app = "\n".join((root / "core" / f).read_text() for f in core)
app += f"\nBotBhai.register({json.dumps(salon, ensure_ascii=False)});\nwindow.BB_REMINDERS = {json.dumps(reminders, ensure_ascii=False)};\n"
app += "\n".join((src / f).read_text() for f in ("sample.js", "turn.js", "demo.js"))
# Client-facing rule (Akhil, Nov 2026): a public page never names Kalpa's stack, models or internal tools.
leak = sorted(set(re.findall(r"(?i)supabase|openrouter|groq|gemini|lead ?finder|claude|netlify|github", app)))
assert not leak, f"sample salon app.js names internal details: {leak}"
page = (src / "index.src.html").read_text()
assert "<script>" not in page and " onclick=" not in page and "style=" not in page, "no inline script or style: the site's CSP is script-src 'self'"
site = os.environ.get("SITE_URL", "").rstrip("/")
desc = "Try a salon front desk that answers in Telugu, Hindi or English: book, move or cancel a slot as a customer, then see the owner's side. A sample, nothing is sent."
head = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        f'<meta name="description" content="{desc}"><meta name="theme-color" content="#FAFAF8">'
        + (f'<link rel="canonical" href="{site}/"><meta property="og:url" content="{site}/"><meta property="og:title" content="BotBhai sample salon"><meta property="og:description" content="{desc}"><meta property="og:type" content="website"><meta property="og:image" content="https://kalpalabs.dpdns.org/og.png"><meta name="twitter:card" content="summary_large_image">'
           if site else '<meta name="robots" content="noindex">'))
title, body = page.split("\n", 1)
(out / "index.html").write_text(head + title + "</head><body>" + body + "</body></html>")
(out / "app.js").write_text(app)
tokens = (root.parent.parent / "00-hq" / "design" / "tokens.css").read_text()
light = re.search(r":root\{.*?\n\}", tokens, flags=re.S).group(0)  # the light palette only: Kalpa pages are white (Akhil, 23 Dec 2026)
(out / "demo.css").write_text(light + "\n" + (src / "demo.css").read_text())
for f in ("tap.css", "tap.js"):
    shutil.copy(root / "web" / f, out / f)
print(f"sample salon built: {out} ({len(app) // 1024} KB app.js)")
