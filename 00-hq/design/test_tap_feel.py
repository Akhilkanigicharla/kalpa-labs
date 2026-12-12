"""Kalpa tap feedback in a real browser: a 390 px phone with touch, light + dark, motion on and reduced.

  python3 00-hq/design/test_tap_feel.py                 # main site + apps + QR (local servers, nothing deployed)
  python3 00-hq/design/test_tap_feel.py --shots DIR      # also save a mid-tap picture of each page
  python3 00-hq/design/test_tap_feel.py --site DIR /path/ ...   # any built folder (tracker, BotBhai dist, Tab Lifeboat, Ledger Peaks, Deals)

On every page: tap.js runs with no console or CSP error; a finger tap on a real control shows the ripple over that control
and still lands on it; a press shows the ripple while held and clears after; a scroll that starts on a control shows nothing;
Enter on a focused control ripples too; nothing shifts the layout; with reduced motion there is no growth and no press-in.
Needs Playwright (pip install playwright==1.56.0 && python -m playwright install chromium).
"""
import functools, http.server, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
DEFAULT = [
    ("00-hq/site", ["/", "/privacy.html", "/404.html", "/kits/", "/kits/ssc-cgl/", "/kits/tax-sip-2026-27/",
                    "/botbhai/add-ons/", "/botbhai/add-ons/win-back/"]),
    ("02-jobcard/apps/photo-studio", ["/"]), ("02-jobcard/apps/jyotish", ["/"]),
    ("02-jobcard/apps/bhasha-kids", ["/"]), ("08-microapps/qr", ["/", "/privacy.html"]),
]
SEL = ("a[href],button,[role=button],[role=tab],summary,input[type=submit],input[type=button],"
       "label:has(input[type=checkbox]),label:has(input[type=radio]),label:has(input[type=file])")

PICK_JS = """sel=>{const vw=innerWidth,vh=innerHeight;
 const ok=(el,m)=>{if(el.closest('[data-no-tap]')||el.matches(':disabled'))return null;
  const r=el.getBoundingClientRect(); if(r.width<m||r.height<m||r.top<0||r.bottom>vh||r.left<0||r.right>vw)return null;
  const cs=getComputedStyle(el); if(cs.visibility!=='visible'||+cs.opacity<.5)return null;
  const x=r.left+r.width/2,y=r.top+r.height/2, top=document.elementFromPoint(x,y);
  if(!top||!(top===el||el.contains(top)))return null;
  el.setAttribute('data-tap-test','1'); return {x,y,w:r.width,h:r.height,tag:el.tagName,txt:(el.innerText||el.value||'').trim().slice(0,30)}};
 const all=[...document.querySelectorAll(sel)];
 for(const m of [24,14]){   // a real button first; a page with only text links gets one of those
  for(const el of all){const o=ok(el,m);if(o)return o}
  for(const el of all){const r=el.getBoundingClientRect();if(r.width<m||r.height<m)continue;   // nothing on the first screen: scroll to it
   el.scrollIntoView({block:'center',behavior:'instant'});const o=ok(el,m);if(o)return o}}
 return null}"""
STATE_JS = """()=>{const b=document.querySelector('.kl-tap'),el=document.querySelector('[data-tap-test]');
 const dot=b&&b.firstElementChild, a=dot&&dot.getAnimations()[0];
 const kf=a?a.effect.getKeyframes().map(k=>Object.keys(k).join(',')).join(' '):'';
 return {layers:document.querySelectorAll('.kl-tap').length, kf,
  press:el?el.getAnimations().filter(x=>x.effect&&x.effect.getKeyframes().some(k=>'scale' in k)).length:0,
  under:el?(()=>{const r=el.getBoundingClientRect(),t=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return !!t&&(t===el||el.contains(t))})():false,
  h:document.documentElement.scrollHeight, shift:window.__cls||0}}"""
INIT = """window.__cls=0;try{new PerformanceObserver(l=>{for(const e of l.getEntries())if(!e.hadRecentInput)window.__cls+=e.value})
 .observe({type:'layout-shift',buffered:true})}catch(e){}
addEventListener('click',e=>{if(e.target.closest&&e.target.closest('[data-tap-test]'))e.preventDefault()},true);"""


def serve(folder):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(folder)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def touch(cdp, kind, x, y):
    pts = [] if kind == "touchEnd" else [{"x": x, "y": y, "radiusX": 4, "radiusY": 4, "id": 1}]
    cdp.send("Input.dispatchTouchEvent", {"type": kind, "touchPoints": pts})


def check_page(ctx, url, scheme, motion, shots):
    errs, out = [], []
    page = ctx.new_page()
    page.on("console", lambda m: m.type == "error" and errs.append(m.text))
    page.on("pageerror", lambda e: errs.append(str(e)))
    page.goto(url, wait_until="load")
    page.wait_for_timeout(400)
    tag = f"{url} [{scheme}, {motion}]"
    if not page.evaluate("document.documentElement.classList.contains('kl-tap-on')"):
        out.append(f"{tag}: tap.js did not run")
    blocked = [e for e in errs if "Content Security Policy" in e and "tap." in e]
    if blocked:
        out.append(f"{tag}: CSP blocks tap files: {blocked[0][:120]}")
    pick = page.evaluate(PICK_JS, SEL)
    if not pick:
        out.append(f"{tag}: no tappable control on the first screen to test")
        page.close()
        return out, None
    cdp = ctx.new_cdp_session(page)
    x, y = pick["x"], pick["y"]
    before = page.evaluate(STATE_JS)
    # 1. press and hold: ripple shows over the control, taps still land on it, the control presses in (unless reduced motion)
    touch(cdp, "touchStart", x, y)
    page.wait_for_timeout(200)
    held = page.evaluate(STATE_JS)
    shot = None
    if shots is not None:
        slug = "".join(c if c.isalnum() else "-" for c in url.split("//", 1)[-1].split("/", 1)[-1]).strip("-") or "home"
        shot = shots / f"{slug}-{scheme}-{motion}.png"
        page.screenshot(path=str(shot), clip={"x": 0, "y": max(0, y - 160), "width": 390, "height": 320})
    touch(cdp, "touchEnd", x, y)
    if held["layers"] != 1:
        out.append(f"{tag}: {held['layers']} ripple layers while holding {pick['tag']} '{pick['txt']}' (want 1)")
    if not held["under"]:
        out.append(f"{tag}: the ripple covers {pick['tag']} '{pick['txt']}' (taps would miss it)")
    if motion == "reduce":
        if "transform" in held["kf"] or held["press"]:
            out.append(f"{tag}: reduced motion still grows or presses ({held['kf']}, press={held['press']})")
    elif "transform" not in held["kf"]:
        out.append(f"{tag}: ripple does not grow ({held['kf']})")
    page.wait_for_timeout(700)
    after = page.evaluate(STATE_JS)
    if after["layers"]:
        out.append(f"{tag}: ripple layer left behind after release")
    if after["h"] != before["h"] or after["shift"] > before["shift"] + 0.001:
        out.append(f"{tag}: layout moved (height {before['h']}->{after['h']}, CLS +{after['shift'] - before['shift']:.3f})")
    # 2. a scroll that starts on the control: no flash
    touch(cdp, "touchStart", x, y)
    for i in range(1, 6):
        page.wait_for_timeout(8)
        touch(cdp, "touchMove", x, y - 25 * i)
    seen = page.evaluate("document.querySelectorAll('.kl-tap').length")
    touch(cdp, "touchEnd", x, y - 125)
    page.wait_for_timeout(150)
    if seen:
        out.append(f"{tag}: a scroll that started on a control flashed a ripple")
    # 3. keyboard: Enter on the focused control
    # (an app may redraw the control after the tap; then only a control that is still there and focusable is checked)
    focused = page.evaluate("()=>{const el=document.querySelector('[data-tap-test]');if(!el)return false;el.focus();return document.activeElement===el}")
    if focused:
        page.keyboard.press("Enter")
        page.wait_for_timeout(30)
    if focused and pick["tag"] in ("A", "BUTTON") and not page.evaluate("document.querySelectorAll('.kl-tap').length"):
        out.append(f"{tag}: Enter on a focused control shows nothing")
    other = [e for e in errs if "favicon" not in e and "net::ERR" not in e and "Failed to load resource" not in e]
    if any("tap.js" in e for e in other):
        out.append(f"{tag}: tap.js error: {[e for e in other if 'tap.js' in e][0][:160]}")
    page.close()
    return out, shot


def run(targets, shots=None):
    fails, n = [], 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        for folder, paths in targets:
            srv, base = serve(ROOT / folder if not Path(folder).is_absolute() else Path(folder))
            for scheme, motion in (("light", "no-preference"), ("dark", "no-preference"), ("light", "reduce")):
                ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                                    has_touch=True, color_scheme=scheme, reduced_motion=motion)
                ctx.add_init_script(INIT)
                for pth in paths:
                    f, _ = check_page(ctx, base + pth, scheme, motion, shots)
                    fails += f
                    n += 1
                ctx.close()
            srv.shutdown()
        b.close()
    for f in fails:
        print("FAIL", f)
    print(f"tap feel: {n} page runs (390 px, light + dark + reduced motion), {len(fails)} problems")
    return 1 if fails else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    shots = None
    if "--shots" in a:
        i = a.index("--shots")
        shots = Path(a[i + 1])
        shots.mkdir(parents=True, exist_ok=True)
        del a[i:i + 2]
    targets = [(a[a.index("--site") + 1], a[a.index("--site") + 2:] or ["/"])] if "--site" in a else DEFAULT
    sys.exit(run(targets, shots))
