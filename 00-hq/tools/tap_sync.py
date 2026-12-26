"""Kalpa tap feedback everywhere (Akhil, 12 Dec 2026: "wherever anyone touch the page we need to provide some animation").

One source, 00-hq/design/tap.css + tap.js. This script:
  1. copies both files, unchanged, next to each site's own tokens.css copy (COPIES);
  2. adds <link rel="stylesheet" href="…tap.css"> and <script src="…tap.js" defer></script> to every hand-written page
     (PAGES), with the same path prefix the page already uses for tokens.css, and lets a page's own CSP meta tag load them;
  3. lists the pages that generators write (GENERATED), so the check covers those too;
  4. inlines both files, between data-kl-tap markers, into Akhil's single-document owner dashboards (INLINE): claude.ai
     artifacts published as one HTML file, where a second file can't be served (dashboards audit, 17 Dec 2026).

    python3 00-hq/tools/tap_sync.py            # write copies and tags
    python3 00-hq/tools/tap_sync.py --check    # exit 1 if any copy drifted or a page lacks the tags (CI: 00-hq/design/test_tap.py)

A new page: add it to PAGES (or make its generator emit the two tags), run this script, and the test passes.
"""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "00-hq/design"
FILES = ("tap.css", "tap.js")

# folders that serve their own copy (each sits beside that site's tokens.css, or at the site root)
COPIES = [
    "00-hq/site",                       # kalpalabs.dpdns.org root: /tap.css, /tap.js
    "02-jobcard/apps/photo-studio",
    "02-jobcard/apps/jyotish",
    "02-jobcard/apps/bhasha-kids/vendor",
    "08-microapps/qr",
    "08-microapps/pinveil",
    "03-kits/tracker-app/web",          # build.py ships it into every /kits/app/<exam>/
    "01-botbhai/botbhai/web",           # build.py copies it into web/dist
    "05-deals/site/public",             # Astro serves public/ at the site root
    "03-kits/shop/dist", "00-hq/site/kits",  # build_shop.py copies them in; listed so a stale build is caught
    "04-extensions/src/public",         # Tab Lifeboat extension pages (WXT ships public/ at the extension root)
]

# hand-written pages: path -> prefix ("" or None = take the prefix the page uses for tokens.css)
PAGES = {
    "00-hq/site/index.html": "/", "00-hq/site/404.html": "/", "00-hq/site/privacy.html": "/",
    "00-hq/site/terms.html": "/", "00-hq/site/refunds.html": "/", "00-hq/site/shipping.html": "/", "00-hq/site/cookies.html": "/",
    "00-hq/site/guides/restore-closed-chrome-tabs/index.html": "/",  # SEO guide, 23 Dec 2026
    "06-finops/app/index.html": "/",  # Ledger Peaks app, served at /ledger-peaks/ in the company site (24 Dec 2026)
    "02-jobcard/apps/photo-studio/index.html": None, "02-jobcard/apps/photo-studio/404.html": None,
    "02-jobcard/apps/jyotish/index.html": None, "02-jobcard/apps/jyotish/404.html": None,
    "02-jobcard/apps/bhasha-kids/index.html": None, "02-jobcard/apps/bhasha-kids/404.html": None,
    "08-microapps/qr/index.html": None, "08-microapps/qr/404.html": None, "08-microapps/qr/privacy.html": None, "08-microapps/qr/dynamic.html": None,
    "08-microapps/pinveil/index.html": None, "08-microapps/pinveil/404.html": "/", "08-microapps/pinveil/privacy.html": None, "08-microapps/pinveil/phone.html": None,
    "08-microapps/pinveil/dashboard/index.html": None, "08-microapps/pinveil/status/index.html": None,
    **{f"08-microapps/pinveil/docs/{n}.html": None for n in ("index", "concepts", "api", "security", "accessibility", "ai", "changelog")},
    "03-kits/tracker-app/web/index.html": None, "03-kits/tracker-app/web/404.html": None,
    "04-extensions/src/entrypoints/popup/index.html": "/", "04-extensions/src/entrypoints/options/index.html": "/",
    "04-extensions/src/entrypoints/feedback/index.html": "/", "04-extensions/src/entrypoints/welcome/index.html": "/", "04-extensions/src/entrypoints/thanks/index.html": "/",
    "04-extensions/site/index.html": None, "04-extensions/site/404.html": None,
    "04-extensions/site/privacy.html": None, "04-extensions/site/privacy-ro.html": None,
    "04-extensions/site/switch-onetab.html": None, "04-extensions/site/switch-session-buddy.html": None,
    "04-extensions/site/terms.html": None, "04-extensions/site/uninstall.html": None,
    "01-botbhai/botbhai/web/index.src.html": "/", "01-botbhai/botbhai/web/404.html": "/",
    "01-botbhai/botbhai/web/admin.html": "/", "01-botbhai/botbhai/web/billing.html": "/",
    "01-botbhai/botbhai/web/dashboard.html": "/", "01-botbhai/botbhai/web/inbox.html": "/",
    "01-botbhai/botbhai/web/onboard.html": "/",
    "02-jobcard/web/index.html": None,  # tap files land in web/vendor/ via web/build.mjs (vendor/ is built, not committed)
    "06-finops/design/landing.html": None, "06-finops/design/xray.html": None, "06-finops/design/dashboard.html": None,
    "00-hq/design/ceo-room-dashboard.html": "",  # CEO Room artifact (published from files: tap.css + tap.js sit beside it)
}

# owner dashboards published as ONE html document (Kingdom control room, HQ office template -> hq_office.py output)
INLINE = ["00-hq/design/kingdom-control-room.html", "00-hq/design/hq-office-template.html"]
INLINE_CSS = re.compile(r"<style data-kl-tap>.*?</style>", re.S)
INLINE_JS = re.compile(r"<script data-kl-tap>.*?</script>", re.S)

# pages a generator writes (its template carries the tags; this list only feeds --check)
GENERATED = {
    "00-hq/site/kits": "03-kits/shop/build_shop.py https://kalpalabs.dpdns.org/kits, copied from 03-kits/shop/dist",
    "03-kits/shop/dist": "03-kits/shop/build_shop.py https://kalpalabs.dpdns.org/kits",
    "00-hq/site/botbhai/add-ons": "01-botbhai/botbhai/tools/addon_pages.py",
    "01-botbhai/botbhai/web/legal": "01-botbhai/botbhai/tools/legal_pack.js",
}
OTHER = {"05-deals/site/src/layouts/Base.astro": "every Deals page uses this layout"}

TOKENS_LINK = re.compile(r'<link rel="stylesheet" href="([^"]*?)tokens\.css">')
CSP_META = re.compile(r'(<meta http-equiv="Content-Security-Policy" content=")([^"]*)(")')


def tags(prefix):
    return (f'<link rel="stylesheet" href="{prefix}tap.css">', f'<script src="{prefix}tap.js" defer></script>')


def has_tags(text):
    return bool(re.search(r'href="[^"]*tap\.css"', text)) and bool(re.search(r'src="[^"]*tap\.js"[^>]*\bdefer\b', text))


def allow_self(csp):
    """A page's own CSP meta must let it load its own tap.css and tap.js (same origin only, never inline)."""
    parts = [p.strip() for p in csp.split(";") if p.strip()]
    names = [p.split()[0] for p in parts]
    for d in ("style-src", "script-src"):
        if d in names:
            i = names.index(d)
            vals = parts[i].split()[1:]
            if "'self'" not in vals:
                vals = [v for v in vals if v != "'none'"] + ["'self'"]
                parts[i] = d + " " + " ".join(vals)
        else:
            dflt = parts[names.index("default-src")].split()[1:] if "default-src" in names else []
            if "'self'" not in dflt:
                parts.append(f"{d} 'self'")
    return "; ".join(parts)


def add_tags(text, prefix):
    if prefix is None:
        m = TOKENS_LINK.search(text)
        if not m:
            raise SystemExit("no tokens.css link to take the prefix from; give the page an explicit prefix in PAGES")
        prefix = m.group(1)
    css, js = tags(prefix)
    if not re.search(r'href="[^"]*tap\.css"', text):
        m = TOKENS_LINK.search(text) or re.search(r'<link rel="stylesheet" href="[^"]*fonts\.css">', text)
        if m:
            text = text[:m.end()] + "\n" + css + text[m.end():]
        elif "</head>" in text:
            text = text.replace("</head>", css + "\n</head>", 1)
        else:
            text = css + "\n" + text
    if not re.search(r'src="[^"]*tap\.js"', text):
        if "</head>" in text:
            text = text.replace("</head>", js + "\n</head>", 1)
        else:  # a body fragment (BotBhai's index.src.html): right after the stylesheet tag
            i = text.index("tap.css") + text[text.index("tap.css"):].index(">") + 1
            text = text[:i] + "\n" + js + text[i:]
    return CSP_META.sub(lambda m: m.group(1) + allow_self(m.group(2)) + m.group(3), text, count=1)


def inline_blocks():
    css, js = ((SRC / f).read_text(encoding="utf-8") for f in FILES)
    assert "</" not in js and "</" not in css, "tap.css/tap.js must not contain '</' (they are inlined in <style>/<script>)"
    return f"<style data-kl-tap>\n{css}</style>", f"<script data-kl-tap>\n{js}</script>"


def add_inline(text):
    """Write (or refresh) the inlined copies: CSS after the page's first </style>, JS before </body> or at the end."""
    css, js = inline_blocks()
    if INLINE_CSS.search(text):
        text = INLINE_CSS.sub(lambda m: css, text, count=1)
    else:
        i = text.index("</style>") + len("</style>")
        text = text[:i] + "\n" + css + text[i:]
    if INLINE_JS.search(text):
        text = INLINE_JS.sub(lambda m: js, text, count=1)
    elif "</body>" in text:
        text = text.replace("</body>", js + "\n</body>", 1)
    else:
        text = text.rstrip("\n") + "\n" + js + "\n"
    return text


def problems():
    out = []
    for d in COPIES:
        for f in FILES:
            p = ROOT / d / f
            if not p.exists() or p.read_bytes() != (SRC / f).read_bytes():
                out.append(f"{d}/{f}: missing or differs from 00-hq/design/{f} (run python3 00-hq/tools/tap_sync.py)")
    pages = [ROOT / p for p in PAGES] + [h for d in GENERATED for h in sorted((ROOT / d).rglob("*.html"))]
    for p in pages + [ROOT / p for p in OTHER]:
        t = p.read_text(encoding="utf-8")
        if not has_tags(t):
            out.append(f"{p.relative_to(ROOT)}: lacks the tap.css link or the deferred tap.js script")
        m = CSP_META.search(t)
        if m and allow_self(m.group(2)) != m.group(2):
            out.append(f"{p.relative_to(ROOT)}: its CSP meta tag blocks tap.css or tap.js")
    css, js = inline_blocks()
    for rel in INLINE:
        t = (ROOT / rel).read_text(encoding="utf-8")
        a, b = INLINE_CSS.findall(t), INLINE_JS.findall(t)
        if a != [css] or b != [js]:
            out.append(f"{rel}: inlined tap.css/tap.js missing or differs from 00-hq/design (run python3 00-hq/tools/tap_sync.py)")
    return out


def main(argv):
    if "--check" not in argv:
        for d in COPIES:
            for f in FILES:
                (ROOT / d).mkdir(parents=True, exist_ok=True)
                (ROOT / d / f).write_bytes((SRC / f).read_bytes())
        for rel, prefix in PAGES.items():
            p = ROOT / rel
            t = p.read_text(encoding="utf-8")
            n = add_tags(t, prefix)
            if n != t:
                p.write_text(n, encoding="utf-8")
                print("tagged", rel)
        for rel in INLINE:
            p = ROOT / rel
            t = p.read_text(encoding="utf-8")
            n = add_inline(t)
            if n != t:
                p.write_text(n, encoding="utf-8")
                print("inlined", rel)
    bad = problems()
    for b in bad:
        print("FAIL", b)
    print(f"tap feedback: {len(COPIES)} copies, {len(PAGES)} pages, {len(INLINE)} inlined, {len(GENERATED)} generated folders, {len(bad)} problems")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
