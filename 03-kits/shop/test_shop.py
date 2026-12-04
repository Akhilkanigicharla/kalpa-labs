"""A212 kit shop: content, prices, safety and a 390 px tap sweep (light + dark) on every page.

    python3 -m pytest 03-kits/shop/test_shop.py -q
"""
import functools, http.server, importlib.util, json, pathlib, re, subprocess, sys, threading
import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_s = importlib.util.spec_from_file_location("build_shop", HERE / "build_shop.py")
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)
_t = importlib.util.spec_from_file_location("tap", ROOT / "00-hq" / "site" / "tests" / "test_tap_sweep.py")
TAP = importlib.util.module_from_spec(_t); _t.loader.exec_module(TAP)
BASE = "https://kits.example.org"


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out, pages = S.build(tmp_path_factory.mktemp("shop") / "dist", BASE)
    return out, pages


def html(site, p):
    return (site[0] / p).read_text(encoding="utf-8")


LEGAL = {"legal/index.html", "refunds/index.html", "privacy/index.html"}
sales = lambda site: [p for p in site[1] if p not in LEGAL]


def test_every_kit_has_a_page(site):
    ids = {d["id"] for d in S.exams()}
    assert {p.split("/")[0] for p in sales(site) if p != "index.html"} == ids
    for i in ids:
        assert f'href="/{i}/"' in html(site, "index.html")


def test_pitch_on_every_kit_page(site):
    for p in sales(site):
        h = html(site, p)
        assert "One payment, no expiry" in h
        if p == "index.html":
            continue
        for word in ("Study planner", "Tracker", "Exam-date alerts", "mini-kit", "We do not sell mock tests"):
            assert word in h, (p, word)
        assert "₹199" in h and "₹499" in h and "₹99 a copy, at least 30" in h  # Akhil's prices, 11 Nov 2026


def test_telugu_on_telangana_kits_only(site):
    for d in S.exams():
        h = html(site, f"{d['id']}/index.html")
        assert (S.TE["once"] in h) == ("te" in d["languages"]), d["id"]


def test_mock_links_are_listed_https_and_open_in_new_tab(site):
    for d in S.exams():
        m = S.CFG["mocks"][d["id"]]
        assert m["url"].startswith("https://")
        assert f'href="{m["url"]}" rel="noopener" target="_blank"' in html(site, f"{d['id']}/index.html")


def test_no_dead_buttons_while_links_are_empty(site):
    for p in site[1]:
        assert not re.search(r'href="(#|)"', html(site, p)), p
    for p in sales(site):
        h = html(site, p)
        if not S.CFG["pay_url"]["kit"]:
            assert "Payment page opens soon" in h
        if not S.CFG["telegram_url"]:
            assert "Telegram channel opens soon" in h


def test_pay_and_telegram_links_appear_once_set(monkeypatch, tmp_path):
    monkeypatch.setitem(S.CFG, "pay_url", {"kit": "https://rzp.example/kit", "bundle": "https://rzp.example/b", "institute": "https://rzp.example/i"})
    monkeypatch.setitem(S.CFG, "telegram_url", "https://t.me/example")
    out, _ = S.build(tmp_path / "d", BASE)
    h = (out / "tgpsc-group2" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://rzp.example/kit"' in h and 'href="https://t.me/example"' in h and "opens soon" not in h


# ---------- A371: honest price cards, A175 consent tick, legal pages, headers ----------
def test_price_cards_honest_with_notify_me_that_collects_nothing(site, monkeypatch, tmp_path):
    for p in sales(site):
        h = html(site, p)
        assert "Payment page opens soon. Nothing to pay yet." in h and 'href="#free"' in h and 'id="free"' in h, p
        assert "<form" not in h and "<input" not in h, p          # no field ever asks for a phone or email
    monkeypatch.setitem(S.CFG, "telegram_url", "https://t.me/example")
    out, _ = S.build(tmp_path / "n", BASE)
    h = (out / "ssc-cgl" / "index.html").read_text(encoding="utf-8")
    assert h.count('href="https://t.me/example" rel="noopener">Tell me on Telegram when it opens') >= 2


def test_consent_tick_guards_every_pay_button(monkeypatch, tmp_path):
    monkeypatch.setitem(S.CFG, "pay_url", {"kit": "https://rzp.example/kit", "bundle": "https://rzp.example/b", "institute": "https://rzp.example/i"})
    out, pages = S.build(tmp_path / "c", BASE)
    for p in pages:
        h = (out / p).read_text(encoding="utf-8")
        for m in re.finditer(r'<a class="btn" href="https://rzp\.example/[^"]+"', h):
            before = h[max(0, m.start() - 400):m.start()]
            assert 'class="tick" type="checkbox"' in before and S.CONSENT_TEXT in before, p
    assert ".buy .btn{display:none}" in S.CSS and ".buy .tick:checked~.btn{display:flex}" in S.CSS


def test_legal_pages_meet_ecommerce_rules(site):
    email = S.CONTACT["support_email"]
    assert email == "hustlerlobo29@gmail.com"
    lg, rf, pv = (html(site, p) for p in ("legal/index.html", "refunds/index.html", "privacy/index.html"))
    for word in ("Legal name", "Address", "Customer care", "Grievance officer", "Designation", "48 hours", "one month", "ticket number", email, "UDYAM-"):
        assert word in lg, word
    for word in ("7 days", "48 hours", "refund the full amount", "pay_", "5 to 7 working days", "Cancellation", "Charge-backs"):
        assert word in rf, word
    for word in ("under 18", "3 years", "no tracking", "Data Protection Board", "delete"):
        assert word in pv, word
    for p in site[1]:  # every page links to all three and to the support email
        h = html(site, p)
        assert all(f'href="/{x}/"' in h for x in ("legal", "refunds", "privacy")) and f"mailto:{email}" in h, p


def test_launch_blockers_listed_until_akhil_fills_them(monkeypatch):
    b = S.blockers()
    assert any("address" in x for x in b) and any("grievance_officer" in x for x in b) and any("pay_url.kit" in x for x in b)
    monkeypatch.setitem(S.CFG, "pay_url", {"kit": "https://a", "bundle": "https://b", "institute": "https://c"})
    monkeypatch.setitem(S.CFG, "telegram_url", "https://t.me/x")
    monkeypatch.setitem(S.CFG, "seller", {"legal_name": "Kalpa Labs", "address": "Hyderabad 500001", "grievance_officer": {"name": "A", "designation": "Grievance Officer"}})
    assert S.blockers() == []


def headers_file(site):
    rules, cur = {}, None
    for line in (site[0] / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if not line.startswith(" "):
            cur = line.strip(); rules[cur] = []
        else:
            rules[cur].append(line.strip())
    return rules


def test_security_headers_and_csp_match_the_pages(site):
    r = headers_file(site)["/*"]
    names = {x.split(":")[0] for x in r}
    for h in ("Strict-Transport-Security", "X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy", "Permissions-Policy",
              "Content-Security-Policy", "Cross-Origin-Opener-Policy"):
        assert h in names, h
    hdr_csp = next(x for x in r if x.startswith("Content-Security-Policy")).split(": ", 1)[1]
    assert "frame-ancestors 'none'" in hdr_csp and "script-src 'none'" in hdr_csp and "unsafe-inline" not in hdr_csp
    assert "includeSubDomains" in next(x for x in r if x.startswith("Strict"))
    for p in site[1] + ["404.html"]:
        h = html(site, p)
        meta = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', h).group(1)
        assert hdr_csp.startswith(meta), p                            # header = meta + header-only parts
        sty = re.search(r"<style>(.*?)</style>", h, re.S).group(1)    # the hash really matches the inline stylesheet
        import base64, hashlib
        assert "'sha256-" + base64.b64encode(hashlib.sha256(sty.encode()).digest()).decode() + "'" in meta, p
        assert not re.search(r'\sstyle="', h) and not re.search(r"\son\w+=", h), p   # no style= / on*= the CSP would block
    assert len(r) < 100 and all(len(x) < 2000 for x in r)            # Cloudflare limits: 100 rules, 2,000 chars a line


def test_no_promises_and_no_script(site):
    for p in site[1]:
        h = html(site, p).lower()
        text = re.sub(r"<style>.*?</style>|<[^>]+>", " ", h, flags=re.S)
        assert not re.search(r"guarantee|100%|sure success|only today|hurry", text), p
        assert "<script>" not in h and "<script " not in h.replace('<script type="application/ld+json">', ""), p
        assert "default-src 'none'" in h


def test_hostile_text_is_escaped():
    assert S._h('<img src=x onerror=alert(1)>"') == "&lt;img src=x onerror=alert(1)&gt;&quot;"


def test_seo_checks_pass(site):
    r = subprocess.run([sys.executable, str(ROOT / "00-hq/site/tests/test_seo.py"), str(site[0]), BASE], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-800:]


@pytest.fixture(scope="module")
def site_with_pay(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setitem(S.CFG, "pay_url", {"kit": "https://rzp.example/kit", "bundle": "https://rzp.example/b", "institute": "https://rzp.example/i"})
    mp.setitem(S.CFG, "telegram_url", "https://t.me/example")
    try:
        yield S.build(tmp_path_factory.mktemp("shop-pay") / "dist", BASE)
    finally:
        mp.undo()


def serve(folder):
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(folder))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def test_consent_tick_flow_on_a_phone(site_with_pay):
    """Real taps at 390 px: the pay button is hidden until the 18+/guardian label is tapped; tapping again hides it."""
    from playwright.sync_api import sync_playwright
    srv, url = serve(site_with_pay[0])
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
                pg.goto(url + "tgpsc-group2/", wait_until="load")
                btn = pg.locator('a.btn[href="https://rzp.example/kit"]')
                assert not btn.is_visible()
                pg.locator('label[for="consent-kit"]').tap()
                assert btn.is_visible() and btn.bounding_box()["height"] >= 44
                assert not pg.locator(".buy .hint").first.is_visible()
                pg.locator('label[for="consent-kit"]').tap()
                assert not btn.is_visible()
                pg.close()
            b.close()
    finally:
        srv.shutdown()


def test_tap_sweep_390_light_and_dark_with_pay_links(site_with_pay):
    """Same sweep once payment links exist (ticks checked so every button is visible)."""
    from playwright.sync_api import sync_playwright
    srv, url = serve(site_with_pay[0])
    bad = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                for path in site_with_pay[1]:
                    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
                    pg.goto(url + path.removesuffix("index.html"), wait_until="load")
                    for lab in pg.locator("label.consent").all():
                        lab.tap()
                    bad += [f"[{scheme}] {path}: {x}" for x in TAP.sweep(pg)]
                    if pg.evaluate("document.documentElement.scrollWidth") > 390:
                        bad.append(f"[{scheme}] {path}: sideways scroll")
                    pg.close()
            b.close()
    finally:
        srv.shutdown()
    assert not bad, bad[:8]


def test_tap_sweep_390_light_and_dark(site):
    from playwright.sync_api import sync_playwright
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(site[0]))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    bad = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                for path in site[1] + ["404.html"]:
                    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
                    errs = []
                    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    pg.goto(url + path.removesuffix("index.html"), wait_until="load")
                    wide = pg.evaluate("document.documentElement.scrollWidth")
                    bad += [f"[{scheme}] {path}: {x}" for x in TAP.sweep(pg) + errs]
                    if wide > 390:
                        bad.append(f"[{scheme}] {path}: page is {wide}px wide")
                    pg.close()
            b.close()
    finally:
        srv.shutdown()
    assert not bad, bad[:8]
