"""UI audit of every customer page in every Kalpa world, the way a customer sees it: a 390 px phone with touch,
light and dark. Saves a first-screen and a full-page picture of each page and scores it on the Kalpa UI standard
(UX-PATTERNS 18, DESIGN-POLISH 2/5/10/12/13/15, SEO-CHECKS 4-6, the tap-animation rule). Nothing is deployed:
every world is served from its built folder on 127.0.0.1.

  python3 00-hq/design/ui_audit.py --out /tmp/ui                 # every world (build the worlds first, see ui-audit.yml)
  python3 00-hq/design/ui_audit.py --out /tmp/ui --only site      # one world by its key

Writes <out>/ui-audit.md (score table, worst first), <out>/ui-audit.json and <out>/shots/<world>/<page>-<light|dark|full>.jpg.
Exit code is always 0: this is a scorecard, the gates stay in quality.yml.
"""
import argparse, functools, http.server, json, re, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
# key, label, built folder, pages a customer opens
WORLDS = [
    ("site", "Kalpa Labs site", "00-hq/site", ["/", "/privacy.html", "/404.html"]),
    ("kits", "Exam kits shop + notes", "00-hq/site", ["/kits/", "/kits/ssc-cgl/", "/kits/notes/", "/kits/notes/ssc-cgl/", "/kits/notes/tgpsc-group2/"]),
    # 22 Dec 2026 quality pass: every live sales and policy page gets a picture and a score, not only the home page
    ("mapstory", "Map Story pages", "00-hq/site", ["/map-story/", "/map-story/order/", "/map-story/download/"]),
    ("legal", "Policy pages", "00-hq/site", ["/terms.html", "/refunds.html", "/shipping.html", "/cookies.html"]),
    ("pinveil", "PinVeil", "08-microapps/pinveil", ["/", "/privacy.html"]),
    ("botbhai-addons", "BotBhai add-on pages", "00-hq/site", ["/botbhai/add-ons/", "/botbhai/add-ons/win-back/"]),
    ("botbhai", "BotBhai salon page + chat", "01-botbhai/botbhai/web/dist", ["/", "/legal/"]),
    ("botbhai-owner", "BotBhai owner screens", "01-botbhai/botbhai/web/dist", ["/dashboard.html", "/inbox.html"]),
    ("jobcard", "JobCard my-customers app", "02-jobcard/web", ["/"]),
    ("deals", "Telugu Deals calculators", "05-deals/site/dist", ["/", "/te/", "/sip/", "/te/emi/", "/kits/", "/404.html"]),
    ("tracker", "Exam tracker app", "_build/trk", ["/ssc-cgl/"]),
    # served under /kalpa-labs/ like GitHub Pages, so its absolute /kalpa-labs/... links resolve
    ("tablifeboat", "Tab Lifeboat site", "04-extensions/site/_dist@kalpa-labs",
     ["/kalpa-labs/index.html", "/kalpa-labs/privacy.html", "/kalpa-labs/switch-onetab.html", "/kalpa-labs/404.html"]),
    ("ledger", "Ledger Peaks", "06-finops/site/_dist", ["/ledger-peaks/"]),
    ("photo", "Photo Studio app", "02-jobcard/apps/photo-studio", ["/"]),
    ("jyotish", "Jyotish naming app", "02-jobcard/apps/jyotish", ["/"]),
    ("bhasha", "Bhasha Kids app", "02-jobcard/apps/bhasha-kids", ["/"]),
    ("qr", "Kalpa QR", "08-microapps/qr", ["/", "/privacy.html"]),
    # server-rendered checkout pages, written as static files first by 00-hq/design/render_pay_pages.mjs (CI only)
    ("pay", "Kit + app pay pages", "00-hq/site", ["/kits/pay/ssc-cgl/", "/kits/pay/ssc-cgl-closed/", "/apps/pay/photo-in/", "/apps/pay/naming-kit/", "/apps/stand/"]),
]

PROBE = r"""() => {
 const vw = innerWidth, out = {};
 out.sideways = document.documentElement.scrollWidth - vw;
 out.tap = !!document.querySelector('script[src*="tap.js"]') || !!document.querySelector('script[src*="tap"]');
 const fam = el => el ? getComputedStyle(el).fontFamily.split(',')[0].replace(/["']/g,'').trim() : '';
 const generic = /^(serif|sans-serif|system-ui|-apple-system|ui-sans-serif|monospace|Arial|Helvetica|Times New Roman|Georgia|Segoe UI|Roboto)$/i;
 out.fonts = [];
 for (const sel of ['h1','body']) { const f = fam(document.querySelector(sel));
   if (!f) continue; const ok = !generic.test(f) && document.fonts.check(`16px "${f}"`) &&
     [...document.fonts].some(ff => ff.family.replace(/["']/g,'') === f && ff.status === 'loaded');
   out.fonts.push({sel, f, ok}); }
 // buttons whose label wraps to two lines (polish tip 5)
 out.wrapped = []; out.small = [];
 for (const el of document.querySelectorAll('button, .btn, [class*="btn"], a[role=button], input[type=submit]')) {
   const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
   const cs = getComputedStyle(el); if (cs.visibility !== 'visible' || cs.display === 'none') continue;
   const txt = (el.innerText || el.value || '').trim(); if (!txt || txt.includes('\n')) continue;
   // text line boxes only (not icons): a second line starts at least 0.8 em below the first
   const fs = parseFloat(cs.fontSize), tops = [];
   const tw = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
   for (let n; (n = tw.nextNode());) { if (!n.textContent.trim()) continue; const r2 = document.createRange();
     r2.selectNodeContents(n); for (const x of r2.getClientRects()) if (x.width > 1) tops.push(x.top); }
   tops.sort((a, b) => a - b);
   if (tops.length && tops[tops.length - 1] - tops[0] > fs * 0.8) out.wrapped.push(txt.slice(0, 40));
   if (r.height < 44 && !el.closest('p,li')) out.small.push(`${txt.slice(0, 30)} ${Math.round(r.width)}x${Math.round(r.height)}`);
 }
 // fields a person types in: under 16 px the phone zooms in (skip hidden honeypots, file pickers, off-screen boxes)
 out.zoomInputs = [...document.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]):not([type=file]):not([type=range]):not([type=color]),select,textarea')]
   .filter(e => { const r = e.getBoundingClientRect(); return r.width && r.right > 0 && e.tabIndex !== -1 && !e.closest('[aria-hidden=true]')
     && parseFloat(getComputedStyle(e).fontSize) < 16; })
   .map(e => `${e.tagName.toLowerCase()}#${e.id || e.name || '?'} ${getComputedStyle(e).fontSize}`);
 const m = n => document.querySelector(`meta[name="${n}"],meta[property="${n}"]`);
 out.meta = { title: !!document.title.trim(), description: !!m('description'), ogImage: !!m('og:image'),
   canonical: !!document.querySelector('link[rel=canonical]'), viewport: !!m('viewport'),
   lang: !!document.documentElement.lang, h1: document.querySelectorAll('h1').length,
   noindex: /noindex/i.test((m('robots') || {}).content || '') };
 out.noAlt = [...document.images].filter(i => !i.hasAttribute('alt')).length;
 out.brokenImg = [...document.images].filter(i => i.complete && i.naturalWidth === 0 && i.getBoundingClientRect().width).length;
 const bg = getComputedStyle(document.body).backgroundColor, html = getComputedStyle(document.documentElement).backgroundColor;
 out.bg = bg === 'rgba(0, 0, 0, 0)' ? html : bg;
 out.textCol = getComputedStyle(document.body).color;
 out.lightByChoice = document.documentElement.dataset.theme === 'light';  // e.g. the site's cream theme (Akhil, 31 Oct)
 out.height = document.documentElement.scrollHeight;
 return out; }"""


def serve(folder):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def slug(p):
    p = p.replace("/kalpa-labs/", "/")
    return re.sub(r"[^a-z0-9]+", "-", p.strip("/").lower()).strip("-") or "home"


def score(r):
    """Problems a customer would notice, most serious first. Each is one line in plain words."""
    out = []
    lt, dk = r.get("light", {}), r.get("dark", {})
    if r.get("error"):
        return [f"page did not open: {r['error']}"]
    for s, d in (("light", lt), ("dark", dk)):
        if d.get("sideways", 0) > 1:
            out.append(f"scrolls sideways by {d['sideways']}px ({s})")
    if lt.get("console"):
        out.append(f"{len(lt['console'])} script error(s): {lt['console'][0][:80]}")
    if not lt.get("tap"):
        out.append("no tap animation (tap.js missing)")
    bad = [f"{x['sel']}: {x['f']}" for x in lt.get("fonts", []) if not x["ok"]]
    if bad:
        out.append("Kalpa font not loaded (" + ", ".join(bad) + ")")
    if lt.get("wrapped"):
        out.append("button text on two lines: " + "; ".join(lt["wrapped"][:3]))
    if lt.get("small"):
        out.append(f"{len(lt['small'])} button(s) under 44px: " + "; ".join(lt["small"][:2]))
    if lt.get("zoomInputs"):
        out.append(f"{len(lt['zoomInputs'])} field(s) under 16px text, phone zooms in: " + ", ".join(lt["zoomInputs"][:3]))
    if lt.get("brokenImg"):
        out.append(f"{lt['brokenImg']} broken image(s)")
    if lt.get("noAlt"):
        out.append(f"{lt['noAlt']} image(s) without alt text")
    m = lt.get("meta", {})
    miss = [k for k in ("title", "description", "ogImage", "canonical", "viewport", "lang") if not m.get(k)]
    if not r["path"].endswith("404.html") and not m.get("noindex") and miss:  # app screens kept out of search skip SEO
        out.append("missing " + ", ".join(miss))
    if m and m.get("h1") != 1:
        out.append(f"{m.get('h1')} H1 headings (want 1)")
    if (lt.get("bg") and lt.get("bg") == dk.get("bg") and lt.get("textCol") == dk.get("textCol")
            and not lt.get("lightByChoice")):
        out.append("no dark mode (same colours in dark)")
    return out


def run(out, only):
    shots = out / "shots"
    results = []
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for key, label, folder, pages in WORLDS:
            if only and key not in only:
                continue
            folder, _, mount = folder.partition("@")
            base = ROOT / folder
            if base.exists() and mount:  # serve the folder under /<mount>/, as its host does
                import tempfile
                tmp = Path(tempfile.mkdtemp())
                (tmp / mount).symlink_to(base.resolve())
                base = tmp
            if not (ROOT / folder).exists():
                results.append({"world": key, "label": label, "path": "-", "error": f"not built ({folder})"})
                continue
            srv, url = serve(base)
            for p in pages:
                r = {"world": key, "label": label, "path": p}
                for scheme in ("light", "dark"):
                    ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                                         is_mobile=True, has_touch=True, color_scheme=scheme)
                    pg = ctx.new_page()
                    errs = []
                    pg.on("pageerror", lambda e: errs.append(str(e)))
                    # console "Failed to load resource" lines carry no address; the response listener names it instead.
                    # Calls to /.netlify/functions/ need the live server and are not page faults here.
                    pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text
                          and errs.append(m.text))
                    pg.on("response", lambda rs: rs.status >= 400 and "/.netlify/functions/" not in rs.url
                          and not rs.url.endswith("favicon.ico") and not rs.url.endswith(p)
                          and errs.append(f"HTTP {rs.status} {rs.url.split('127.0.0.1', 1)[-1][6:]}"))
                    try:
                        resp = pg.goto(url + p, wait_until="networkidle", timeout=20000)
                        if resp and resp.status >= 400 and not p.endswith("404.html"):
                            r["error"] = f"HTTP {resp.status}"
                        pg.wait_for_timeout(600)
                        d = pg.evaluate(PROBE)
                        d["console"] = [e for e in errs if "favicon" not in e]
                        r[scheme] = d
                        dest = shots / key
                        dest.mkdir(parents=True, exist_ok=True)
                        pg.screenshot(path=str(dest / f"{slug(p)}-{scheme}.jpg"), type="jpeg", quality=72)
                        if scheme == "light":
                            # sections with content-visibility:auto stay blank in a full-page shot unless drawn first (17 Dec 2026 site audit, F7)
                            try:
                                pg.add_style_tag(content="*{content-visibility:visible!important}")
                            except Exception:
                                pass  # a page whose CSP blocks inline styles keeps its own drawing
                            pg.screenshot(path=str(dest / f"{slug(p)}-full.jpg"), full_page=True, type="jpeg", quality=60,
                                          clip={"x": 0, "y": 0, "width": 390, "height": min(d["height"], 6000)})
                    except Exception as e:  # a page that won't open is itself a finding
                        r["error"] = str(e).splitlines()[0][:120]
                    ctx.close()
                r["problems"] = score(r)
                results.append(r)
            srv.shutdown()
        br.close()
    results.sort(key=lambda r: (-len(r.get("problems", [r.get("error")])), r["world"]))
    (out / "ui-audit.json").write_text(json.dumps(results, indent=1))
    lines = ["# UI audit at 390 px (light + dark)", "", "| World | Page | Result | What a customer would notice |",
             "|---|---|---|---|"]
    for r in results:
        probs = r.get("problems") or ([r["error"]] if r.get("error") else [])
        lines.append(f"| {r['label']} | `{r['path']}` | {'PASS' if not probs else f'{len(probs)} gap(s)'} | "
                     + ("; ".join(probs) or "nothing found").replace("|", "/") + " |")
    (out / "ui-audit.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/ui")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    run(o, set(a.only or []))
    sys.exit(0)
