#!/usr/bin/env python3
"""
A369: the b3 "How to use" manual in English, Telugu and Hindi, as a printable A5 PDF per language.

One source: content.json (the tracker app's "How to use" screen reads the same file, see tracker-app/build.py).
Pictures are real: screenshots of the actual tracker build (Playwright, 390 px phone, light) and of the actual
Google Sheets kit (exam-kits/build.py, rendered by LibreOffice). Phone menus we cannot capture (Chrome, Telegram,
the calendar app) are drawn and captioned "Example picture".

  python3 03-kits/manual/build.py                 # pictures + HTML + PDFs + 3 preview pages
  python3 03-kits/manual/build.py --reuse-img     # keep img/ (faster when only words changed)

Writes img/ (pictures, git-ignored), dist/manual-<lang>.html + dist/Kalpa-How-to-use-<lang>.pdf (git-ignored) and
preview/<lang>-page-<n>.png (small, for Akhil). Needs: playwright + chromium, LibreOffice (soffice), pdftoppm, pypdf.
No network.
"""
import argparse, datetime as dt, functools, html, http.server, importlib.util, json, pathlib, re, shutil, subprocess, sys, tempfile, threading

HERE = pathlib.Path(__file__).resolve().parent
KITS = HERE.parent
ROOT = KITS.parent
IMG, DIST, PREVIEW = HERE / "img", HERE / "dist", HERE / "preview"
TRACKER = KITS / "tracker-app"
LANGS = ("en", "te", "hi")
DAY = dt.date(2026, 12, 4)                      # pinned clock for every picture, so a rebuild gives the same pictures
EXAM = {"en": "ibps-clerk", "te": "tg-tet", "hi": "ctet"}   # a real kit per language with an official exam date (countdown shows)
SHEET_EXAM = "ibps-clerk"                       # Sheets kit pictured (English + Telugu labels, Final Stretch on 4 Dec)
TRACKER_SHOTS = ("welcome", "today", "timer", "progress", "mocks", "more", "backup", "help")
SHEET_SHOTS = ("sheet-start", "sheet-syllabus", "sheet-final", "sheet-dates")
ART = ("art-install", "art-copy", "art-calendar", "art-telegram")   # drawn in HTML below, never screenshots
PREVIEW_PAGES = {"en": "quick", "te": "screens", "hi": "faq"}       # one sample page per language for Akhil
MARK = "KLSEC-"                                  # tiny invisible text per section start: finds its page for the contents list


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def content():
    return json.loads((HERE / "content.json").read_text(encoding="utf-8"))


def contact():
    """contact.json: the one place for the support email and the channel link (the tracker build reads it too)."""
    c = json.loads((HERE / "contact.json").read_text(encoding="utf-8"))
    return {"email": str(c.get("support_email") or "").strip(), "channel": str(c.get("channel_link") or "").strip()}


def filled(M, c):
    """[support contact] -> the email; a line with [channel link] -> the link, or 'coming soon' until the channel exists.
    An empty value keeps the placeholder (printed in red), so a missing contact is never hidden."""
    def line(x):
        if "[channel link]" in x:
            x = x.replace("[channel link]", c["channel"]) if c["channel"] else M["channel_soon"]
        return x.replace("[support contact]", c["email"]) if c["email"] else x
    return {**M, "sections": [{**s, "items": [{**it, "lines": [line(x) for x in it["lines"]]} for it in s["items"]]} for s in M["sections"]]}


def labels():
    return json.loads((TRACKER / "web" / "labels.json").read_text(encoding="utf-8"))


# ------------------------------------------------------------------ pictures: tracker app
def sample(kit, lang, welcomed=True):
    """Two weeks of on-time use (no late revisions): one topic a day from 13 days ago, each revised on its 1/3/7/21-day
    schedule, one revision already ticked today, 4 mock tests, 50 minutes studied yesterday."""
    rev = (kit.get("plan") or {}).get("revision") or [1, 3, 7, 21]
    ts, topics = kit["topics"], {}
    for i, t in enumerate(ts[:13]):
        learnt = DAY - dt.timedelta(days=13 - i)
        r = sum(1 for g in rev if learnt + dt.timedelta(days=g) < DAY)          # rounds done before today, all on time
        rd = learnt + dt.timedelta(days=rev[r - 1]) if r else None
        if i == 12:                                                            # learnt yesterday, revised this morning
            r, rd = 1, DAY
        topics[t["id"]] = {"s": 3 if i < 2 else 2 if r else 1, "d": learnt.isoformat(), "r": r, "rd": rd.isoformat() if rd else ""}
    days = [(DAY - dt.timedelta(days=n)).isoformat() for n in range(13, -1, -1)]
    mocks = [{"id": f"m{i}", "at": i, "date": (DAY - dt.timedelta(days=d)).isoformat(), "name": f"Mock {i + 1}", "got": g, "total": 100, "tried": tr, "right": r}
             for i, (d, g, tr, r) in enumerate([(26, 38.5, 52, 33), (19, 44.5, 55, 38), (12, 41, 50, 37), (5, 52.5, 58, 45)])]
    return {"v": 2, "exam": kit["id"], "lang": lang, "theme": "light", "welcomed": welcomed, "start": days[0], "topics": topics, "days": days,
            "mocks": mocks, "tm": {}, "mins": {(DAY - dt.timedelta(days=1)).isoformat(): 50}, "timer": None}


def serve(folder):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def tracker_shots(pw, out):
    """img/<lang>/<shot>.png from the real tracker build (390 x 844 phone, light, 2x)."""
    tb = load("kl_tracker_build", TRACKER / "build.py")
    with tempfile.TemporaryDirectory() as tmp:
        only = sum((["--only", e] for e in sorted(set(EXAM.values()))), [])
        if tb.main(only + ["--out", tmp]) != 0:
            raise SystemExit("tracker build failed")
        srv, url = serve(tmp)
        b = pw.chromium.launch()
        try:
            for lang in LANGS:
                kit = json.loads((pathlib.Path(tmp) / EXAM[lang] / "kit.json").read_text(encoding="utf-8"))
                key = f"kalpa-tracker:{kit['id']}:v2"
                d = out / lang; d.mkdir(parents=True, exist_ok=True)
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                                    color_scheme="light", service_workers="block", locale="en-IN")
                pg = ctx.new_page(); pg.clock.install(time=f"{DAY}T09:00:00")
                errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.add_init_script(f"if(!sessionStorage.getItem('kl'))localStorage.setItem({json.dumps(key)},{json.dumps(json.dumps(sample(kit, lang, False)))})")
                pg.goto(url + kit["id"] + "/")
                pg.wait_for_selector(".welcome .langs"); pg.wait_for_timeout(250)             # step 1: the language choice
                pg.screenshot(path=str(d / "welcome.png"))
                pg.evaluate("s => {sessionStorage.setItem('kl','1'); localStorage.setItem(s[0], s[1])}", [key, json.dumps(sample(kit, lang))])
                pg.reload(); pg.wait_for_selector(".task")
                shot = lambda n: (pg.wait_for_timeout(350), pg.screenshot(path=str(d / f"{n}.png")))
                shot("today")
                pg.locator(".timer .btn").click(); pg.clock.fast_forward("08:20"); shot("timer")
                pg.locator(".timer .btn").click(); pg.clock.fast_forward("00:05")               # stop and save; let its toast go
                tabs = pg.locator(".tab")
                tabs.nth(1).click(); pg.locator(".subj summary").first.click(); pg.evaluate("window.scrollTo(0,0)"); shot("progress")
                tabs.nth(2).click(); shot("mocks")
                tabs.nth(3).click(); shot("more")
                pg.locator(".help-btn").click(); pg.wait_for_selector(".man h3"); shot("help")
                pg.locator(".man .back").click()
                pg.evaluate("document.querySelectorAll('.card')[2].scrollIntoView({block:'center'})"); shot("backup")
                ctx.close()
                if errors:
                    raise SystemExit(f"{lang}: page errors {errors[:2]}")
        finally:
            b.close(); srv.shutdown()


# ------------------------------------------------------------------ pictures: Google Sheets kit (LibreOffice render)
def lo_fonts(tmp):
    """The server has no Telugu font, so LibreOffice would draw the sheet's Telugu labels wrongly. Convert our own Noto
    fonts (OFL, woff) to ttf in the temp folder and point a private fontconfig file at them. Nothing is installed."""
    import os
    from fontTools.ttLib import TTFont
    d = tmp / "fonts"; d.mkdir(exist_ok=True)
    for w in (HERE / "fonts").glob("noto-sans-*.woff"):
        f = TTFont(str(w)); f.flavor = None; f.save(str(d / (w.stem + ".ttf")))
    conf = tmp / "fonts.conf"
    conf.write_text(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
                    f'<dir>{d}</dir><cachedir>{tmp}/fc-cache</cachedir></fontconfig>', encoding="utf-8")
    return {**os.environ, "FONTCONFIG_FILE": str(conf)}


def sheet_shots(out):
    """img/sheet-*.png: the real kit for SHEET_EXAM, with a week of sample marks, each sheet printed by LibreOffice."""
    from openpyxl import load_workbook
    kb = load("kl_kit_build", KITS / "exam-kits" / "build.py")
    exam = kb.load_exams(SHEET_EXAM)[0]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp); xl = tmp / "kit.xlsx"
        kb.build(exam, xl, DAY)
        wb = load_workbook(xl)
        sy, st, lg, mk = wb["Syllabus"], wb["Start"], wb["Daily log"], wb["Mocks"]
        marks = [("Done", 10, 3), ("Done", 9, 2), ("Done", 8, 3), ("Learning", 3, 1), ("Learning", 2, 0), ("Learning", 1, 0), ("Learning", 6, 1)]
        for i, (s, ago, rev) in enumerate(marks):
            r = 5 + i
            sy.cell(row=r, column=4, value=s); sy.cell(row=r, column=5, value=DAY - dt.timedelta(days=ago)); sy.cell(row=r, column=6, value=rev)
        st["B4"] = dt.date(2026, 12, 27)                                   # the official mains date in dates.json
        for n, hrs in enumerate([2, 3, 0, 2.5, 3, 2]):
            lg.cell(row=5 + n, column=1, value=DAY - dt.timedelta(days=6 - n)); lg.cell(row=5 + n, column=2, value=hrs)
            lg.cell(row=5 + n, column=3, value=["Quant: simplification", "Reasoning: puzzles", "", "English: cloze test", "Quant: data interpretation", "GA: banking awareness"][n])
        for n, (ago, nm, sc) in enumerate([(9, "Free mock 1", 92), (2, "Free mock 2", 108)]):
            mk.cell(row=5 + n, column=1, value=DAY - dt.timedelta(days=ago)); mk.cell(row=5 + n, column=2, value=nm)
            mk.cell(row=5 + n, column=3, value=sc); mk.cell(row=5 + n, column=4, value=200)
        dts = wb["Dates"]; dts["B12"] = dt.date(2026, 12, 27)              # "Next stage exam" row = mains
        dts["D12"] = "https://www.ibps.in/wp-content/uploads/IBPS_CALENDAR_2026-27_final.pdf"
        fs = wb["Final Stretch"]
        for c in "GHIJKL":                                                 # plan and live rank side by side in the picture
            fs.column_dimensions[c].hidden = True
        areas = {"sheet-start": ("Start", "A1:C13"), "sheet-syllabus": ("Syllabus", "A1:I15"), "sheet-final": ("Final Stretch", "A1:N19"), "sheet-dates": ("Dates", "A1:D12")}
        base = tmp / "base.xlsx"; wb.save(base)
        env = lo_fonts(tmp)
        for shot, (name, area) in areas.items():
            w = load_workbook(base)
            for ws in w.worksheets:
                ws.sheet_state = "visible" if ws.title == name else "hidden"
            ws = w[name]; w.active = w.worksheets.index(ws)
            ws.print_area = area
            ws.page_setup.orientation = "landscape"; ws.sheet_properties.pageSetUpPr.fitToPage = True
            ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 1
            src = tmp / f"{shot}.xlsx"; w.save(src)
            subprocess.run(["soffice", f"-env:UserInstallation=file://{tmp}/lo", "--headless", "--convert-to", "pdf", "--outdir", str(tmp), str(src)],
                           check=True, capture_output=True, timeout=180, env=env)
            subprocess.run(["pdftoppm", "-r", "170", "-png", "-f", "1", "-l", "1", "-singlefile", str(tmp / f"{shot}.pdf"), str(tmp / shot)], check=True, timeout=60)
            subprocess.run(["convert", str(tmp / f"{shot}.png"), "-trim", "+repage", "-bordercolor", "white", "-border", "14", str(out / f"{shot}.png")], check=True, timeout=60)


# ------------------------------------------------------------------ HTML for print
def rich(s, L):
    """Escape, then {{key}} -> the app's own button name in this language, [[text]] -> a word on another app's screen."""
    def sub(m):
        word = L[m.group(1)] if m.group(1) else m.group(2)
        return f'<b class="ui">{html.escape(word)}</b>'
    out, last = [], 0
    for m in re.finditer(r"\{\{(\w+)\}\}|\[\[([^\]]+)\]\]", s):
        out.append(html.escape(s[last:m.start()])); out.append(sub(m)); last = m.end()
    out.append(html.escape(s[last:]))
    page = "".join(out).replace("[support contact]", '<span class="todo">[support contact]</span>').replace("[channel link]", '<span class="todo">[channel link]</span>')
    mail = contact()["email"]
    return page.replace(html.escape(mail), f'<a class="ui" href="mailto:{html.escape(mail, quote=True)}">{html.escape(mail)}</a>') if mail else page


def phone(inner, cls=""):
    return f'<div class="phone {cls}"><div class="scr">{inner}</div></div>'


def art(name):
    """Drawn pictures of other apps' screens (English UI words, as most phones show them)."""
    icon = '<img src="icon.svg" alt="" class="kicon">'
    tap = '<i class="tap" aria-hidden="true"></i>'
    if name == "art-install":
        menu = "".join(f'<li{" class=hl" if x == "Add to Home screen" else ""}>{x}{tap if x == "Add to Home screen" else ""}</li>'
                       for x in ("New tab", "Bookmarks", "Downloads", "Add to Home screen", "Settings"))
        return phone(f'<div class="bar"><span class="url">kalpa…/tracker</span><b class="dots hlb">⋮</b></div><ul class="menu">{menu}</ul>'
                     f'<div class="home"><div class="app">{icon}<small>Kalpa</small></div></div>', "art")
    if name == "art-copy":
        return phone('<div class="bar"><span class="url">docs.google.com</span></div><div class="dlg2"><b>Copy document</b>'
                     '<p>Would you like to make a copy of <i>Kalpa Exam Kit</i>?</p>'
                     f'<span class="gbtn">Make a copy{tap}</span></div>', "art")
    if name == "art-calendar":
        return phone('<div class="bar"><span class="url">Files</span></div><div class="file"><b>📅</b><span>ibps-clerk-calendar.ics</span></div>'
                     '<div class="dlg2"><b>Add events?</b><p>IBPS Clerk · exam dates and study plan</p>'
                     f'<div class="row"><span>Cancel</span><span class="gbtn">Add{tap}</span></div></div>', "art")
    if name == "art-telegram":
        return phone('<div class="tg-head"><span class="av">K</span><b>Kalpa exam alerts</b><small>channel</small></div>'
                     '<div class="bubble">⏰ 7 days to IBPS Clerk mains (27 Dec 2026). Official: ibps.in</div>'
                     '<div class="bubble">⏰ Tomorrow: IBPS Clerk mains. Official: ibps.in</div>'
                     f'<div class="join">JOIN CHANNEL{tap}</div>', "art tg")
    raise KeyError(name)


def figure(img, lang, M):
    if img in ART:
        return f'<figure class="fig">{art(img)}<figcaption>{html.escape(M["example"])}</figcaption></figure>'
    if img in SHEET_SHOTS:
        return f'<figure class="fig wide"><img src="img/{img}.png" alt=""></figure>'
    shot = f'<img src="img/{lang}/{img}.png" alt="">'
    return f'<figure class="fig">{phone(shot)}</figure>'


def page_html(lang, M, L, pages=None):
    secs = M["sections"]
    toc = "".join(f'<li><span class="n">{i}</span><span class="t">{html.escape(s["title"])}</span><span class="p">{(pages or {}).get(s["id"], "")}</span></li>'
                  for i, s in enumerate(secs, 1))
    body = []
    for i, s in enumerate(secs, 1):
        head = (f'<header class="sh"><span class="mark">{MARK}{s["id"]}</span><span class="num">{i}</span><h2>{html.escape(s["title"])}</h2></header>'
                + (f'<p class="intro">{rich(s["intro"], L)}</p>' if s.get("intro") else ""))
        if s["kind"] == "steps":
            items = "".join(f'<li class="step"><span class="badge">{n}</span>{figure(it["img"], lang, M)}<h3>{rich(it["title"], L)}</h3>'
                            + "".join(f"<p>{rich(x, L)}</p>" for x in it["lines"]) + "</li>" for n, it in enumerate(s["items"], 1))
            body.append(f'<section class="sec">{head}<ol class="steps">{items}</ol></section>')
        elif s["kind"] == "faq":
            items = "".join(f'<div class="qa"><h3><span class="q">?</span>{rich(it["title"], L)}</h3>' + "".join(f"<p>{rich(x, L)}</p>" for x in it["lines"]) + "</div>"
                            for it in s["items"])
            body.append(f'<section class="sec">{head}{items}</section>')
        else:
            items = []
            for it in s["items"]:
                fig = figure(it["img"], lang, M) if it.get("img") else ""
                tick = s["id"] == "routine"
                lines = "".join(f'<li>{"<i class=box></i>" if tick else ""}<span>{rich(x, L)}</span></li>' for x in it["lines"])
                cls = "item" + (" wide" if it.get("img") in SHEET_SHOTS else "") + ("" if fig else " nofig") + (" tickl" if tick else "")
                items.append(f'<article class="{cls}">{fig}<div class="txt"><h3>{rich(it["title"], L)}</h3><ul>{lines}</ul></div></article>')
            body.append(f'<section class="sec sec-{s["id"]}">{head}{"".join(items)}</section>')
    cover = (f'<section class="cover"><div class="band"><img src="icon.svg" alt="" class="logo"><p class="eyebrow">Kalpa Labs · {html.escape(M["lang_name"])}</p>'
             f'<h1>{html.escape(M["title"])}</h1><p class="sub">{html.escape(M["subtitle"])}</p></div><div class="vine"></div>'
             f'<div class="cover-in"><p class="lead">{html.escape(M["intro"])}</p><h2 class="toc-h">{html.escape(M["contents"])}</h2><ol class="toc">{toc}</ol></div></section>')
    tail = f'<section class="honest"><p>{html.escape(M["honest"])}</p><p class="udyam">Kalpa Labs · Udyam UDYAM-TS-02-0382711</p></section>'
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>{html.escape(M["title"])}</title>
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="manual.css">
</head>
<body class="l-{lang}">
{cover}
{"".join(body)}
{tail}
</body>
</html>
"""


CSS = """/* A369 manual, print (A5). Palette = 00-hq/design/tokens.css; b3 world colour --l3; fonts self-hosted (OFL). */
@font-face{font-family:"Noto Sans";src:url(fonts/noto-sans-latin-400-normal.woff) format("woff");font-weight:400}
@font-face{font-family:"Noto Sans";src:url(fonts/noto-sans-latin-600-normal.woff) format("woff");font-weight:500 700}
@font-face{font-family:"Noto Sans Telugu";src:url(fonts/noto-sans-telugu-telugu-400-normal.woff) format("woff");font-weight:400}
@font-face{font-family:"Noto Sans Telugu";src:url(fonts/noto-sans-telugu-telugu-600-normal.woff) format("woff");font-weight:500 700}
@font-face{font-family:"Noto Sans Devanagari";src:url(fonts/noto-sans-devanagari-devanagari-400-normal.woff) format("woff");font-weight:400}
@font-face{font-family:"Noto Sans Devanagari";src:url(fonts/noto-sans-devanagari-devanagari-600-normal.woff) format("woff");font-weight:500 700}
@font-face{font-family:"Noto Serif";src:url(fonts/noto-serif-latin-600-normal.woff) format("woff");font-weight:400 700}
@font-face{font-family:"Noto Serif Telugu";src:url(fonts/noto-serif-telugu-telugu-600-normal.woff) format("woff");font-weight:400 700}
@font-face{font-family:"Noto Serif Devanagari";src:url(fonts/noto-serif-devanagari-devanagari-600-normal.woff) format("woff");font-weight:400 700}
@page{size:A5;margin:13mm 12mm 15mm}
@page:first{margin:0}
:root{--world:var(--l3);--f-body:"Noto Sans","Noto Sans Telugu","Noto Sans Devanagari",ui-sans-serif,system-ui,sans-serif;
  --f-display:"Noto Serif","Noto Serif Telugu","Noto Serif Devanagari",Georgia,serif}
*{box-sizing:border-box}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{margin:0;background:#fff;color:var(--fg);font:400 10.5pt/1.5 var(--f-body);overflow-wrap:break-word}
.l-te,.l-hi{font-size:10.5pt;line-height:1.6}
h1,h2,h3{margin:0;line-height:1.2;text-wrap:balance}
h1,h2{font-family:var(--f-display);font-weight:600}
.l-te h1,.l-te h2,.l-hi h1,.l-hi h2{line-height:1.4}
h3{font-size:11.5pt;font-weight:700}
p{margin:0}
.ui{font-weight:700;color:var(--accent);background:color-mix(in srgb,var(--world) 10%,#fff);padding:0 .3em;border-radius:4px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
a.ui{text-decoration:none}
.todo{font-weight:700;color:var(--bad);background:color-mix(in srgb,var(--bad) 8%,#fff);padding:0 .3em;border-radius:4px}
.mark{position:absolute;font-size:1px;color:#fff;opacity:.01}

/* cover */
.cover{height:210mm;display:flex;flex-direction:column;break-after:page;position:relative}
.band{background:var(--hero);color:var(--hero-fg);padding:18mm 14mm 12mm;display:flex;flex-direction:column;gap:3mm}
.logo{width:16mm;height:16mm;border-radius:4mm}
.eyebrow{font-size:8.5pt;letter-spacing:.12em;text-transform:uppercase;color:var(--hero-mute)}
.cover h1{font-size:25pt;color:var(--hero-fg)}
.l-te .cover h1,.l-hi .cover h1{font-size:21pt}
.sub{color:var(--gold);font-size:11pt;font-weight:600}
.vine{height:10px;background:var(--vine);background-color:var(--hero)}
.cover-in{padding:9mm 14mm 10mm;display:flex;flex-direction:column;gap:4mm;flex:1}
.lead{font-size:11pt}
.toc-h{font-size:14pt;color:var(--hero)}
.toc{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.toc li{display:flex;align-items:center;gap:3mm;padding:2.2mm 0;border-bottom:1px solid var(--rule)}
.toc .n{flex:none;width:7mm;height:7mm;border-radius:50%;background:var(--world);color:#fff;display:grid;place-items:center;font-weight:700;font-size:9.5pt}
.toc .t{flex:1;font-weight:600}
.toc .p{color:var(--muted);font-variant-numeric:tabular-nums;font-weight:600}

/* sections */
.sec{break-before:page}
.sh{display:flex;align-items:center;gap:3mm;padding-bottom:3mm;margin-bottom:4mm;border-bottom:2px solid var(--world)}
.sh .num{flex:none;width:9mm;height:9mm;border-radius:50%;background:var(--hero);color:var(--gold);display:grid;place-items:center;font:700 13pt/1 var(--f-body)}
.sh h2{font-size:17pt;color:var(--hero)}
.l-te .sh h2,.l-hi .sh h2{font-size:15pt}
.intro{color:var(--muted);margin:-1mm 0 4mm}

/* quick start: three phones in a row */
.steps{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,1fr);gap:4mm}
.step{display:flex;flex-direction:column;gap:1.6mm;font-size:9pt;line-height:1.45;position:relative}
.step h3{font-size:10pt;margin-top:1mm}
.badge{position:absolute;top:-2mm;left:-2mm;z-index:2;width:8mm;height:8mm;border-radius:50%;background:var(--hero);color:var(--gold);display:grid;place-items:center;font:700 12pt/1 var(--f-body)}
.step .fig figcaption{font-size:7pt}

/* phone frame: real screenshots and drawn pictures share it */
.fig{margin:0;display:flex;flex-direction:column;gap:1.2mm;align-items:center}
.fig figcaption{color:var(--muted);font-size:7.5pt;line-height:1.3;text-align:center}
.phone{width:100%;aspect-ratio:390/844;border-radius:5mm;padding:1.4mm;background:#1E2A1F}
.phone .scr{width:100%;height:100%;border-radius:3.8mm;overflow:hidden;background:var(--bg);position:relative}
.phone img{display:block;width:100%;height:100%;object-fit:cover;object-position:top}
.fig.wide img{width:100%;border-radius:2mm;box-shadow:0 0 0 1px var(--rule)}

/* drawn pictures */
.art .scr{font:600 7pt/1.3 "Noto Sans",sans-serif;color:#202124;background:#fff;display:flex;flex-direction:column}
.art .bar{display:flex;align-items:center;gap:2mm;padding:2mm;background:#F1F3F4}
.art .url{flex:1;background:#fff;border-radius:6mm;padding:1mm 2mm;color:#5f6368;font-weight:400}
.art .dots{width:5mm;height:5mm;display:grid;place-items:center;font-size:10pt}
.hlb{border-radius:50%;box-shadow:0 0 0 1.2px var(--flame)}
.art .menu{list-style:none;margin:1mm 1.5mm 0 auto;padding:1mm 0;width:72%;background:#fff;border-radius:1.5mm;box-shadow:0 1mm 3mm rgba(0,0,0,.25)}
.art .menu li{padding:1.6mm 2.5mm;position:relative}
.art .menu li.hl{background:color-mix(in srgb,var(--gold) 28%,#fff);font-weight:700}
.tap{position:absolute;right:2mm;top:50%;width:5mm;height:5mm;margin-top:-2.5mm;border-radius:50%;background:color-mix(in srgb,var(--flame) 45%,transparent);box-shadow:0 0 0 1.2mm color-mix(in srgb,var(--flame) 20%,transparent)}
.art .home{margin-top:auto;padding:4mm;background:linear-gradient(#2F6F78,#1D3A25);display:flex;justify-content:center}
.art .app{display:flex;flex-direction:column;align-items:center;gap:.8mm;color:#fff;font-weight:400}
.phone img.kicon{width:9mm;height:9mm;border-radius:2.4mm;object-fit:contain}
.art .dlg2{margin:5mm 2mm;padding:3mm;border-radius:2mm;box-shadow:0 .5mm 2.5mm rgba(0,0,0,.25);display:flex;flex-direction:column;gap:2mm;font-weight:400}
.art .dlg2 b{font-size:8.5pt}
.gbtn{align-self:flex-end;position:relative;background:#1A73E8;color:#fff;font-weight:700;border-radius:4mm;padding:1.4mm 6mm 1.4mm 3mm}
.gbtn .tap{right:.5mm}
.art .row{display:flex;justify-content:flex-end;align-items:center;gap:3mm;color:#1A73E8}
.art .file{display:flex;align-items:center;gap:2mm;margin:3mm 2mm 0;padding:2mm;border-radius:1.5mm;background:#F1F3F4}
.tg .scr{background:#DCE8D2}
.tg-head{display:flex;flex-wrap:wrap;align-items:center;gap:0 2mm;padding:2mm;background:#fff}
.tg-head small{flex-basis:100%;padding-left:8mm;color:#707579;font-weight:400}
.av{width:6mm;height:6mm;border-radius:50%;background:var(--hero);color:var(--gold);display:grid;place-items:center}
.bubble{margin:2mm 2mm 0;padding:1.6mm 2mm;background:#fff;border-radius:2mm;font-weight:400}
.join{margin-top:auto;position:relative;background:#fff;color:#3390EC;font-weight:700;text-align:center;padding:3mm}

/* screen-by-screen items */
.item{display:grid;grid-template-columns:34mm 1fr;gap:5mm;align-items:start;break-inside:avoid;margin-bottom:5mm}
.item.wide{grid-template-columns:1fr;gap:3mm}
.item.nofig{grid-template-columns:1fr}
.txt{display:flex;flex-direction:column;gap:2mm}
.txt h3{color:var(--hero);font-size:12pt}
.txt ul{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:1.6mm}
.txt li{padding-left:4mm;position:relative}
.txt li::before{content:"";position:absolute;left:0;top:.62em;width:1.8mm;height:1.8mm;border-radius:50%;background:var(--world)}
.tickl li{padding-left:7mm}
.tickl li::before{display:none}
.box{position:absolute;left:0;top:.2em;width:4mm;height:4mm;border:1.4px solid var(--hero);border-radius:1mm}
.sec-routine .item,.sec-help .item.nofig{background:var(--panel);border-radius:3mm;padding:4mm;box-shadow:0 0 0 1px var(--rule)}

/* FAQ */
.qa{break-inside:avoid;padding:3mm 0;border-bottom:1px solid var(--rule);display:flex;flex-direction:column;gap:1.4mm}
.qa h3{display:flex;gap:2.5mm;align-items:flex-start;color:var(--hero)}
.q{flex:none;width:6mm;height:6mm;border-radius:50%;background:var(--gold);color:#fff;display:grid;place-items:center;font-size:9pt}
.qa p{padding-left:8.5mm}

/* last page */
.honest{margin-top:8mm;padding:4mm;border-radius:3mm;background:var(--soft);font-size:9pt;color:var(--muted);break-inside:avoid;display:flex;flex-direction:column;gap:2mm}
.udyam{font-size:8pt}
"""

FOOTER = ('<div style="width:100%;font:8px Helvetica,Arial,sans-serif;color:#5A6152;padding:0 12mm;display:flex;justify-content:space-between">'
          '<span>Kalpa Labs</span><span class="pageNumber"></span></div>')


def assets(out):
    shutil.copy2(ROOT / "00-hq" / "design" / "tokens.css", out / "tokens.css")
    shutil.copy2(TRACKER / "web" / "icon.svg", out / "icon.svg")
    (out / "manual.css").write_text(CSS, encoding="utf-8")
    f = out / "fonts"; f.mkdir(exist_ok=True)
    for src in (HERE / "fonts").glob("*.woff"):
        shutil.copy2(src, f / src.name)
    if (out / "img").resolve() != IMG.resolve():
        if (out / "img").exists():
            shutil.rmtree(out / "img")
        shutil.copytree(IMG, out / "img")


def section_pages(pdf):
    """{section id: page number} from the invisible markers."""
    from pypdf import PdfReader
    pages = {}
    for n, p in enumerate(PdfReader(str(pdf)).pages, 1):
        for sid in re.findall(MARK + r"(\w+)", (p.extract_text() or "").replace(" ", "")):
            pages.setdefault(sid, n)
    return pages


def make_pdf(page, src, pdf):
    page.goto(src.as_uri()); page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready")
    page.pdf(path=str(pdf), prefer_css_page_size=True, print_background=True, display_header_footer=True,
             header_template="<span></span>", footer_template=FOOTER)


def build(out=DIST, reuse_img=False, preview=True):
    from playwright.sync_api import sync_playwright
    C, L = content(), labels()
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        if not (reuse_img and IMG.exists()):
            if IMG.exists():
                shutil.rmtree(IMG)
            IMG.mkdir(parents=True)
            tracker_shots(pw, IMG)
            sheet_shots(IMG)
        assets(out)
        b = pw.chromium.launch(); page = b.new_page()
        results = {}
        for lang in LANGS:
            M = filled(C[lang], contact())
            src = out / f"manual-{lang}.html"; pdf = out / f"Kalpa-How-to-use-{lang}.pdf"
            src.write_text(page_html(lang, M, L[lang]), encoding="utf-8"); make_pdf(page, src, pdf)
            pages = section_pages(pdf)                                    # second pass: page numbers in the contents list
            missing = [s["id"] for s in M["sections"] if s["id"] not in pages]
            if missing:
                raise SystemExit(f"{lang}: section marker not found for {missing}")
            src.write_text(page_html(lang, M, L[lang], pages), encoding="utf-8"); make_pdf(page, src, pdf)
            results[lang] = (pdf, pages)
        b.close()
    if not preview:
        return results
    PREVIEW.mkdir(exist_ok=True)
    for old in PREVIEW.glob("*.png"):
        old.unlink()
    for lang, (pdf, pages) in results.items():
        n = pages[PREVIEW_PAGES[lang]]
        stem = PREVIEW / f"{lang}-page-{n}"
        subprocess.run(["pdftoppm", "-r", "110", "-png", "-f", str(n), "-l", str(n), "-singlefile", str(pdf), str(stem)], check=True, timeout=60)
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the How-to-use manual PDFs (en, te, hi).")
    ap.add_argument("--out", default=str(DIST))
    ap.add_argument("--reuse-img", action="store_true", help="keep the pictures in img/ (faster when only words changed)")
    a = ap.parse_args(argv)
    for lang, (pdf, pages) in build(a.out, a.reuse_img).items():
        from pypdf import PdfReader
        print(f"OK {lang}: {pdf.name} · {len(PdfReader(str(pdf)).pages)} pages · {pdf.stat().st_size // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
