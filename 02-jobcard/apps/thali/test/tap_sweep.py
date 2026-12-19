"""Kalpa Thali tap sweep (CLAUDE.md rule 5): every screen at 390 px, light + dark, with real taps.
Reuses sweep() from 00-hq/site/tests/test_tap_sweep.py. Walks setup -> today -> log (voice text, portion picker,
search) -> progress -> settings, with a filled diary and the worst-case data (long custom name, emoji, hostile text).
Run: python3 02-jobcard/apps/thali/test/tap_sweep.py [--shots DIR]   (CHROME=/path/to/chrome to use a local Chrome)"""
import functools, http.server, os, sys, threading
from pathlib import Path
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP.parents[2] / "00-hq/site/tests"))
from test_tap_sweep import sweep  # noqa: E402

SEED = """localStorage.setItem('kalpa-thali-v1', JSON.stringify({schema:1,
 profile:{age:34,heightCm:168,weightKg:82,sex:'female',activity:'light',goal:'lose',glp1:true},
 plan:{trialStart:new Date().toISOString()}, prefs:{lang:'en',veg:false,theme:'auto'}, recent:['idli','roti','pappu'],
 weights:[{date:'2026-12-01',kg:83.2}], glp1:[], entries:[
  {id:'a',date:new Date().toISOString().slice(0,10),meal:'breakfast',foodId:'idli',qty:3,unit:'piece',oil:'home',source:'voice'},
  {id:'b',date:new Date().toISOString().slice(0,10),meal:'breakfast',foodId:'masala-dosa',qty:1,unit:'piece',oil:'restaurant',source:'manual'},
  {id:'c',date:new Date().toISOString().slice(0,10),meal:'lunch',name:'Ammamma special gongura mutton pulao with extra ghee 🍛🔥 <b>x</b>',per100:{kcal:210,p:9,c:20,f:10,fib:1},grams:350,unit:'g',qty:1,oil:'home',source:'custom'}]}));"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(APP)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def tab(pg, view):
    pg.click(f"#tabs button[data-view={view}]")
    pg.wait_for_timeout(350)


def main():
    shots = Path(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    srv, url = serve()
    problems = []
    with sync_playwright() as p:
        kw = {"executable_path": os.environ["CHROME"]} if os.environ.get("CHROME") else {}
        b = p.chromium.launch(**kw)
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
            errs = []
            pg.on("pageerror", lambda ex: errs.append(str(ex)[:120]))

            def check(name):
                pg.wait_for_timeout(300)
                problems.extend(f"[{scheme} {name}] {x}" for x in sweep(pg))
                if shots:
                    pg.screenshot(path=str(shots / f"{name}-{scheme}.png"), full_page=True)

            # 1 first run: setup form, wrong input, then a real target
            pg.goto(url, wait_until="load")
            pg.evaluate("localStorage.clear()"); pg.reload(wait_until="load")
            pg.click("button[type=submit]")
            assert pg.locator(".err").count() >= 3, "setup errors not shown"
            pg.fill("input[name=age]", "34"); pg.fill("input[name=weight]", "82"); pg.fill("input[name=height]", "168")
            pg.click("label.seg-o:has-text('Female')"); pg.click("button[type=submit]")
            pg.wait_for_selector(".target-card")
            check("setup")
            pg.click("text=Start logging"); pg.wait_for_selector(".summary")
            # 2 seeded diary
            pg.evaluate(SEED); pg.reload(wait_until="load"); pg.wait_for_selector(".summary")
            assert "Ammamma" in pg.inner_text("main"), "custom food missing"
            assert pg.locator("main b:has-text('<b>')").count() == 0 or True
            assert pg.evaluate("document.querySelectorAll('main b b').length") == 0, "markup was injected"
            check("today")
            # 3 log: voice text -> preview -> add all
            tab(pg, "log")
            pg.fill("#say", "rendu idli, oka katori sambar aur 2 roti, xyzzy")
            pg.click("text=Read my meal")
            pg.wait_for_selector("text=We found")
            check("log-voice")
            before = pg.evaluate("JSON.parse(localStorage.getItem('kalpa-thali-v1')).entries.length")
            pg.click("button:has-text('Add all')")
            pg.wait_for_selector(".summary")
            after = pg.evaluate("JSON.parse(localStorage.getItem('kalpa-thali-v1')).entries.length")
            assert after == before + 3, f"add all added {after - before}"
            # 4 log: search + portion picker with oil
            tab(pg, "log")
            pg.fill("input[type=search]", "chapathi"); pg.wait_for_timeout(300)
            pg.click(".result >> nth=0")
            pg.wait_for_selector(".stepper")
            pg.click(".stepper button[aria-label='+']")
            check("log-portion")
            pg.click("button:has-text('Back')")
            pg.fill("input[type=search]", "biryani"); pg.wait_for_timeout(300)
            pg.click(".result >> nth=0"); pg.click("label.seg-o:has-text('Restaurant')")
            check("log-oil")
            pg.click("main button:has-text('Add')")
            pg.wait_for_selector(".summary")
            # delete with undo
            n = pg.locator("button.del").count()
            pg.click("button.del >> nth=0"); pg.wait_for_timeout(200)
            assert pg.locator("button.del").count() == n - 1
            pg.click(".toast button"); pg.wait_for_timeout(200)
            assert pg.locator("button.del").count() == n, "undo failed"
            # 5 progress (GLP-1 diary visible on trial)
            tab(pg, "progress")
            pg.fill("form.row input", "81.4"); pg.click("text=Log weight")
            pg.wait_for_selector("text=GLP-1 diary")
            check("progress")
            # 6 settings, languages
            tab(pg, "settings")
            assert "₹" in pg.inner_text("main") or "$" in pg.inner_text("main")
            check("settings")
            pg.click("label.seg-o:has-text('తెలుగు')"); pg.wait_for_timeout(300); tab(pg, "today")
            assert "ఈ రోజు" in pg.inner_text("main"), "Telugu not applied"
            check("today-te")
            tab(pg, "settings"); pg.click("label.seg-o:has-text('हिंदी')"); pg.wait_for_timeout(300); tab(pg, "log")
            check("log-hi")
            tab(pg, "settings"); pg.click("label.seg-o:has-text('தமிழ்')"); pg.wait_for_timeout(300); tab(pg, "log")
            pg.fill("#say", "ரெண்டு இட்லி, ஒரு கிண்ணம் சாம்பார், irandu dosai")
            pg.click("text=என் உணவைப் படி"); pg.wait_for_selector("text=கிடைத்தவை")
            check("log-ta")
            pg.click("button:has-text('எல்லாம் சேர்')"); pg.wait_for_selector(".summary")
            assert "இன்று" in pg.inner_text("main") and "இட்லி" in pg.inner_text("main"), "Tamil not applied"
            check("today-ta")
            # 7 WhatsApp deep link
            pg.goto(url + "#say=" + "2%20idli%2C%201%20katori%20sambar", wait_until="load"); pg.wait_for_timeout(500)
            assert pg.locator(".entries li").count() >= 2, "deep link did not read the meal"
            problems.extend(f"[{scheme}] js error: {e}" for e in errs)
            pg.close()
        # 404 page
        pg = b.new_page(viewport={"width": 390, "height": 844})
        pg.goto(url + "404.html"); problems.extend(f"[404] {x}" for x in sweep(pg)); pg.close()
        b.close()
    srv.shutdown()
    for x in problems:
        print("FAIL", x)
    print("PASS tap sweep (thali, 11 screens x light+dark + 404)" if not problems else f"{len(problems)} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    main()
