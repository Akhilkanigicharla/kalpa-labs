#!/usr/bin/env python3
"""A134 check: owner app (dashboard + inbox) as one installable PWA, at 390 px in light + dark.
  · Chrome says installable (Page.getInstallabilityErrors is empty: the check Lighthouse's PWA audit used) on both pages
  · a push delivered to the real service worker (CDP ServiceWorker.deliverPushMessage) shows the alert; tap opens our page only
  · Telugu / English switch: static + dynamic words, remembered after reload, no sideways scroll, every bar button >= 44 px
  · daily summary card; offline banner + the dashboard opens offline from the cache
Serves web/dist on localhost (run build.py first).  python3 tools/test_owner_app.py [--shots]"""
import functools, http.server, json, pathlib, sys, tempfile, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST, DESIGN = ROOT / "web" / "dist", ROOT.parent / "design"
SHOTS = "--shots" in sys.argv
fails = []
def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok: fails.append(msg)

m = json.loads((DIST / "owner.webmanifest").read_text())
check(m["scope"] == "/" and m["start_url"] == "/dashboard.html" and m["display"] == "standalone", "manifest: whole site scope, opens the dashboard, standalone")
check(m["lang"].startswith("te") and "సెలూన్" in m["name"], "manifest: Telugu-first name")
check({s["url"] for s in m["shortcuts"]} == {"/inbox.html", "/dashboard.html"}, "manifest: Inbox + Today shortcuts")
for page in ("dashboard.html", "inbox.html"):
    html = (DIST / page).read_text()
    check('href="owner.webmanifest"' in html and html.index("ownerapp.js") < html.index(page.replace(".html", ".js\"")), f"{page}: links the app manifest, loads ownerapp.js first")

class Quiet(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".webmanifest": "application/manifest+json", ".js": "text/javascript"}
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(DIST)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://localhost:{srv.server_address[1]}"

NOTES = "navigator.serviceWorker.ready.then(r => r.getNotifications()).then(ns => ns.map(n => ({title: n.title, body: n.body, tag: n.tag, url: n.data && n.data.url})))"
def wait_notes(pg, pred, ms=6000):  # wait_for_function does not await promises, so poll
    for _ in range(ms // 200):
        ns = pg.evaluate(NOTES)
        if pred(ns): return ns
        pg.wait_for_timeout(200)
    return pg.evaluate(NOTES)
BAR_OK = """() => [...document.querySelectorAll('#oa-bar button')].filter(b => b.offsetParent).every(b => { const r = b.getBoundingClientRect();
  return r.height >= 44 && r.width >= 44 && r.left >= 0 && r.right <= innerWidth; })"""

with sync_playwright() as p:
    for scheme in ("light", "dark"):
        # new headless + a real profile: the old headless shell denies notifications and incognito is never installable
        ctx = p.chromium.launch_persistent_context(tempfile.mkdtemp(), channel="chromium", viewport={"width": 390, "height": 844}, color_scheme=scheme, has_touch=True, is_mobile=True, locale="en-IN")
        ctx.grant_permissions(["notifications"], origin=BASE)
        pg = ctx.new_page(); errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        cdp = ctx.new_cdp_session(pg)
        regs = {}
        cdp.on("ServiceWorker.workerRegistrationUpdated", lambda ev: [regs.__setitem__(r["scopeURL"], r["registrationId"]) for r in ev["registrations"]])
        cdp.send("ServiceWorker.enable")

        for page, ready_sel in (("inbox.html", ".convo"), ("dashboard.html", "#kpis .kpi")):
            pg.goto(f"{BASE}/{page}?demo=1"); pg.wait_for_selector(ready_sel)
            pg.evaluate("navigator.serviceWorker.ready.then(() => true)")
            errsI = cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]
            check(errsI == [], f"{scheme} {page}: Chrome says installable {[e['errorId'] for e in errsI]}")

        # English first (phone language en-IN), then Telugu
        check(pg.inner_text("#oa-lang") == "తెలుగు" and pg.evaluate("document.documentElement.lang") == "en", f"{scheme}: English by default on an English phone, switch says తెలుగు")
        en_sum = pg.inner_text("#day-sum")
        check(en_sum.startswith("Today's summary: ") and "collected" in en_sum, f"{scheme}: daily summary card ({en_sum[:60]})")
        pg.click("#oa-lang")
        check(pg.evaluate("document.documentElement.lang") == "te", f"{scheme}: html lang=te after the switch")
        check(pg.inner_text("[data-tab=today] span") == "ఈరోజు" and "ఈరోజు బుకింగ్‌లు" in pg.inner_text("#kpis"), f"{scheme}: tabs + KPI words in Telugu")
        check(pg.inner_text("#day-sum").startswith("ఈరోజు లెక్క: బుకింగ్‌లు"), f"{scheme}: summary in Telugu")
        check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"{scheme}: no sideways scroll in Telugu at 390 px")
        check(pg.evaluate(BAR_OK), f"{scheme}: bar buttons >= 44 px and on screen")
        if SHOTS: pg.screenshot(path=str(DESIGN / f"owner-app-390-{scheme}-te.png"))
        pg.reload(); pg.wait_for_selector("#kpis .kpi")
        check(pg.evaluate("document.documentElement.lang") == "te" and pg.inner_text("#oa-lang") == "English", f"{scheme}: Telugu remembered after reload")

        # alerts button (demo shows a sample alert) and a real push into the service worker
        pg.wait_for_selector("#oa-push"); check(pg.inner_text("#oa-push") == "అలర్ట్‌లు ఆన్ చేయండి", f"{scheme}: 'turn on alerts' button in Telugu")
        pg.click("#oa-push"); ns = wait_notes(pg, lambda ns: len(ns) > 0)
        check(ns[:1] and ns[0]["title"] == "BotBhai పని చేస్తోంది", f"{scheme}: demo alert shown")
        rid = next((v for k, v in regs.items() if k == BASE + "/"), None)
        check(rid is not None, f"{scheme}: one service worker for the whole app (scope /)")
        push = {"title": "కస్టమర్ మీ కోసం ఎదురుచూస్తున్నారు", "body": "Ravi: where is my booking", "url": "/inbox.html?open=919811112222", "tag": "handoff:919811112222"}
        cdp.send("ServiceWorker.deliverPushMessage", {"origin": BASE, "registrationId": rid, "data": json.dumps(push)})
        n = [x for x in wait_notes(pg, lambda ns: any(x["tag"] == push["tag"] for x in ns)) if x["tag"] == push["tag"]]
        check(n and n[0]["title"] == push["title"] and n[0]["url"] == push["url"], f"{scheme}: hand-over push received, opens that chat")
        cdp.send("ServiceWorker.deliverPushMessage", {"origin": BASE, "registrationId": rid, "data": json.dumps({"title": "x", "url": "https://evil.example/", "tag": "evil"})})
        ev = [x for x in wait_notes(pg, lambda ns: any(x["tag"] == "evil" for x in ns)) if x["tag"] == "evil"]
        check(ev and ev[0]["url"] == "/dashboard.html", f"{scheme}: a push can't open another site")
        cdp.send("ServiceWorker.deliverPushMessage", {"origin": BASE, "registrationId": rid, "data": "not json"})
        check(any(x["body"] == "not json" for x in wait_notes(pg, lambda ns: any(x["body"] == "not json" for x in ns))), f"{scheme}: a non-JSON push still shows, as text")

        # inbox in Telugu too
        pg.goto(f"{BASE}/inbox.html?demo=1"); pg.wait_for_selector(".convo")
        check(pg.inner_text("[data-f=human]") == "మీ కోసం" and pg.evaluate("document.documentElement.lang") == "te", f"{scheme}: inbox filters in Telugu")
        check(pg.evaluate("document.documentElement.scrollWidth <= innerWidth") and pg.evaluate(BAR_OK), f"{scheme}: inbox in Telugu fits 390 px, bar taps >= 44 px")
        if SHOTS: pg.screenshot(path=str(DESIGN / f"owner-inbox-390-{scheme}-te.png"))

        # offline: banner + the dashboard opens from the cached shell
        pg.goto(f"{BASE}/dashboard.html?demo=1"); pg.wait_for_selector("#kpis .kpi"); pg.wait_for_timeout(300)
        ctx.set_offline(True); pg.evaluate("dispatchEvent(new Event('offline'))")
        check(pg.is_visible("#oa-offline") and "ఇంటర్నెట్ లేదు" in pg.inner_text("#oa-offline"), f"{scheme}: offline banner in Telugu")
        pg.reload(); pg.wait_for_selector("#kpis .kpi", timeout=8000)
        check(pg.is_visible("#oa-offline"), f"{scheme}: dashboard opens offline, banner shown {pg.evaluate('[navigator.onLine, !!document.getElementById("oa-offline"), document.documentElement.lang]')}")
        ctx.set_offline(False); pg.evaluate("dispatchEvent(new Event('online'))")
        check(not pg.is_visible("#oa-offline"), f"{scheme}: banner goes when back online")
        check(not errs, f"{scheme}: no page errors {errs[:1]}")
        ctx.close()
srv.shutdown()
print(f"FAIL: {len(fails)}" if fails else "owner app (A134): ALL PASS")
sys.exit(1 if fails else 0)
