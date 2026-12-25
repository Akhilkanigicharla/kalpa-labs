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
    return S.build(tmp_path_factory.mktemp("shop") / "dist", BASE)   # (out, pages)


def html(site, p):
    return (site[0] / p).read_text(encoding="utf-8")


def test_every_kit_has_a_page(site):
    ids = {d["id"] for d in S.on_sale()} | ({S.TAX_ID} if S.tax_on_sale() else set())
    assert {p.split("/")[0] for p in site[1] if p != "index.html"} == ids
    for i in ids:
        assert f'href="/{i}/"' in html(site, "index.html")


def test_pitch_on_every_kit_page(site):
    for p in site[1]:
        h = html(site, p)
        assert "One payment, no expiry" in h
        if p in ("index.html", f"{S.TAX_ID}/index.html"):
            continue
        for word in ("Study planner", "Tracker", "Exam-date alerts", "Telegram", "We do not sell mock tests"):
            assert word in h, (p, word)
        assert "₹199" in h and "₹499" in h and "₹99 a copy, at least 30" in h  # Akhil's prices, 11 Nov 2026


def test_telugu_on_telangana_kits_only(site):
    for d in S.on_sale():
        h = html(site, f"{d['id']}/index.html")
        assert (S.TE["once"] in h) == ("te" in d["languages"]), d["id"]


def test_mock_links_are_listed_https_and_open_in_new_tab(site):
    for d in S.on_sale():
        m = S.CFG["mocks"].get(d["id"])
        if not m:   # UPSC: no mock partner; the page links the official previous papers instead
            assert f'href="{d["official_site"]}"' in html(site, f"{d['id']}/index.html")
            continue
        assert m["url"].startswith("https://")
        assert f'href="{m["url"]}" rel="noopener" target="_blank"' in html(site, f"{d['id']}/index.html")


def test_no_dead_buttons_while_links_are_empty(site):
    for p in site[1]:
        h = html(site, p)
        assert not re.search(r'href="(#|)"', h), p
        if S.CFG["checkout"]:
            assert 'class="btn pay" href="/pay/' in h, p   # 24 Dec 2026: checkout on, a Buy button on every page
        elif not any(S.CFG["pay_url"].values()):
            assert "Payment page opens soon" in h, p   # checkout off: no dead Buy button
        assert "Telegram channel opens soon" not in h and ('href="https://t.me/kalpalabs"' in h or p == f"{S.TAX_ID}/index.html"), p   # the notes channel


def test_pay_and_telegram_links_appear_once_set(monkeypatch, tmp_path):
    monkeypatch.setitem(S.CFG, "checkout", False); monkeypatch.setitem(S.CFG, "pay_url", {"kit": "https://rzp.example/kit", "bundle": "https://rzp.example/b", "institute": "https://rzp.example/i"})
    monkeypatch.setitem(S.CFG, "telegram_url", "https://t.me/example")
    out, _ = S.build(tmp_path / "d", BASE)
    h = (out / "tgpsc-group2" / "index.html").read_text(encoding="utf-8")
    assert 'href="https://rzp.example/kit"' in h and 'href="https://t.me/example"' in h and "opens soon" not in h


def test_no_promises_and_no_script(site):
    for p in site[1]:
        h = html(site, p).lower()
        text = re.sub(r"<style>.*?</style>|<[^>]+>", " ", h, flags=re.S)
        assert not re.search(r"guarantee|100%|sure success|only today|hurry", text), p
        # the only scripts are the shared Kalpa tap feedback file (Akhil, 12 Dec 2026) reviews.js (22 Dec) and grove.js (24 Dec 2026), never inline code
        rest = re.sub(r'<script src="[^"]*(tap|reviews|grove)\.js" defer></script>', "", h.replace('<script type="application/ld+json">', ""))
        assert "<script>" not in h and "<script " not in rest, p
        assert "default-src 'none'" in h


def test_support_email_on_every_page(site):
    """A customer with a payment or file problem finds the support address on every shop page, the same one the pay page shows."""
    core = (ROOT / "00-hq/site/netlify/functions/_kits/pay-core.mjs").read_text(encoding="utf-8")
    assert f'SUPPORT = "{S.SUPPORT}"' in core
    for p in site[1]:
        assert f'<a href="mailto:{S.SUPPORT}">{S.SUPPORT}</a>' in html(site, p), p


def test_dist_is_fresh_and_the_deployed_copy_matches(tmp_path):
    """The HQ deploy ships 00-hq/site/kits (git archive of 00-hq/site), not dist: a stale copy once shipped pages without the
    delivery line or the Telugu font. dist must equal a fresh build, and the site copy must equal dist byte for byte."""
    out, pages = S.build(tmp_path / "dist")
    site = ROOT / "00-hq" / "site" / "kits"
    for p in pages + ["tap.css", "tap.js", "reviews.js", *S.ICONS, *(f"img/{f.name}" for f in (S.HERE / "img").iterdir())] + [f"fonts/{f.name}" for f in (out / "fonts").iterdir()]:
        fresh = (out / p).read_bytes()
        assert (S.DIST / p).read_bytes() == fresh, f"{p}: dist is stale, run python3 03-kits/shop/build_shop.py"
        assert (site / p).read_bytes() == fresh, f"{p}: copy 03-kits/shop/dist/{p} to 00-hq/site/kits/{p}"


def test_hostile_text_is_escaped():
    assert S._h('<img src=x onerror=alert(1)>"') == "&lt;img src=x onerror=alert(1)&gt;&quot;"


def test_seo_checks_pass(site):
    r = subprocess.run([sys.executable, str(ROOT / "00-hq/site/tests/test_seo.py"), str(site[0]), BASE, "--elsewhere=/app/,/pay/"], capture_output=True, text=True)   # tracker + pay functions: not in dist
    assert r.returncode == 0, r.stdout[-800:]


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
                for path in site[1]:
                    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
                    errs = []
                    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    # the shared site skin (/v2/, 22 Dec 2026) and the Kalpa UI type system (/kui/, 23 Dec 2026) live on the HQ site
                    pg.route(re.compile(r".*/(v2|kui)/[^/]+$"), lambda r: r.fulfill(path=str(ROOT / "00-hq" / "site" / r.request.url.rsplit("/", 2)[1] / r.request.url.rsplit("/", 1)[1])))
                    # This static server has no Netlify functions: answer the public reviews call the way reviews.mjs does
                    # before any review exists (200, empty list), so the page is swept as a buyer sees it today.
                    pg.route("**/reviews/api/**", lambda r: r.fulfill(status=200, content_type="application/json",
                                                                       body='{"count":0,"average":null,"reviews":[]}'))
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


def test_only_checked_kits_are_on_sale(site):
    out, _ = site
    home = (out / "index.html").read_text(encoding="utf-8")
    checked = S.CFG.get("official_checked", [])
    for kid in ("tgpsc-group2", "tgpsc-group3", "gate-2027-cs", "ssc-cgl", "rrb-ntpc"):
        page = out / kid / "index.html"
        if kid in checked:
            assert "built from the official syllabus" in page.read_text(encoding="utf-8"), kid
            assert f"/{kid}/" in home, kid
        else:
            assert not page.exists() and f"/{kid}/" not in home, kid
    assert "rrb-ntpc" not in checked  # held back until its syllabus is checked (11 Dec 2026)


def test_shop_under_a_sub_path_keeps_its_links_inside_it(tmp_path):
    out = tmp_path / "kits"; S.build(out, "https://example.org/kits")
    assert S._pre("https://example.org") == "" and S._pre("https://example.org/kits/") == "/kits"
    home = (out / "index.html").read_text(encoding="utf-8"); kit = (out / "tgpsc-group2" / "index.html").read_text(encoding="utf-8")
    assert 'href="/kits/tgpsc-group2/"' in home and 'href="/kits/"' in kit and 'href="/"' not in kit and 'href="/tgpsc-group2/"' not in home
    assert '<link rel="canonical" href="https://example.org/kits/tgpsc-group2/">' in kit



def test_a175_age_tick_before_every_pay_link_and_privacy_line(monkeypatch, tmp_path, site):
    for p in site[1]:  # every page, even before payment links exist: under-18 line + privacy link, no trackers
        h = html(site, p)
        assert "A parent or guardian buys for you" in h and 'href="https://kits.example.org/privacy#kits"' in h, p
        assert not re.search(r"gtag|googletagmanager|umami|plausible|facebook\.net|clarity\.ms", h, re.I), p
    monkeypatch.setitem(S.CFG, "checkout", False); monkeypatch.setitem(S.CFG, "pay_url", {"kit": "https://rzp.example/kit", "bundle": "https://rzp.example/b", "institute": "https://rzp.example/i"})
    out, pages = S.build(tmp_path / "d", "https://example.org/kits")
    for p in pages:
        h = (out / p).read_text(encoding="utf-8")
        assert 'href="https://example.org/privacy#kits"' in h, p
        for m in re.finditer(r'<a class="btn pay" href="https://rzp\.example/', h):  # each pay link sits right after its own unticked box
            before = h[:m.start()]
            box = before.rfind('<input type="checkbox" class="agechk"')
            assert box != -1 and "checked" not in before[box:before.find(">", box)] and S.AGE_LINE in before[box:], p
    assert ".agechk:not(:checked)~.pay{opacity:.5;pointer-events:none}" in h


def test_a126_hero_text_contrast_4_5_light_and_dark(site):
    """A126 (Lighthouse audit 8 Dec): hero badge + Telugu line were 3.87 and 1.93; WCAG AA needs 4.5 for body text."""
    from playwright.sync_api import sync_playwright
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(site[0]))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    js = """sel => [...document.querySelectorAll(sel)].map(e => {
      const lum = c => { const v = c.match(/[\\d.]+/g).slice(0, 3).map(x => { x /= 255; return x <= .03928 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4 });
                         return .2126 * v[0] + .7152 * v[1] + .0722 * v[2] };
      let b = e, bg; do { bg = getComputedStyle(b).backgroundColor; b = b.parentElement } while (b && /rgba\\(0, 0, 0, 0\\)|transparent/.test(bg));
      const [x, y] = [lum(getComputedStyle(e).color), lum(bg)].sort((p, q) => q - p);
      return (x + .05) / (y + .05) })"""
    low = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                for path in site[1]:
                    pg = b.new_page(viewport={"width": 390, "height": 844}, color_scheme=scheme)
                    pg.goto(url + path.removesuffix("index.html"), wait_until="load")
                    low += [f"[{scheme}] {path} {s}: {r:.2f}" for s in (".hero .once", ".hero .te") for r in pg.evaluate(js, s) if r < 4.5]
                    pg.close()
            b.close()
    finally:
        srv.shutdown()
    assert not low, low[:6]


def test_a126_csp_lets_same_origin_fetch_robots(site):
    """Lighthouse fetches /robots.txt from the page; default-src 'none' blocked it (SEO 92 -> must stay >= 95)."""
    for p in site[1]:
        assert "connect-src 'self'" in html(site, p)


def test_telugu_uses_the_approved_noto_font_and_it_loads(site):
    """Akhil, 5 Dec 2026: the machine-looking Telugu font was replaced by Noto Sans Telugu. The shop ships that font itself
    (OFL licence beside it) and its CSP lets it load; without font-src each phone fell back to its own Telugu font."""
    out = site[0]
    for f in [*S.TE_FONTS.values(), "OFL-noto.txt"]:
        assert (out / "fonts" / f).stat().st_size > 1000, f
    for p in site[1]:
        h = html(site, p)
        assert "font-src 'self'" in h and '[lang=te]{font-family:"Noto Sans Telugu"' in h
        assert '.te{font-family:"Noto Sans Telugu"' in h and "/fonts/noto-sans-telugu-telugu-400-normal.woff2" in h


def test_each_kit_can_have_its_own_payment_page(monkeypatch, tmp_path):
    monkeypatch.setitem(S.CFG, "checkout", False); monkeypatch.setitem(S.CFG, "pay_url", {"kit:tgpsc-group2": "https://rzp.example/g2", "kit:ssc-cgl": "https://rzp.example/cgl", "bundle": "", "institute": ""})
    out, _ = S.build(tmp_path / "d", BASE)
    g2, cgl, g3 = ((out / k / "index.html").read_text(encoding="utf-8") for k in ("tgpsc-group2", "ssc-cgl", "tgpsc-group3"))
    assert 'href="https://rzp.example/g2"' in g2 and "rzp.example/cgl" not in g2
    assert 'href="https://rzp.example/cgl"' in cgl and "rzp.example/g2" not in cgl
    assert "rzp.example" not in g3 and "Payment page opens soon" in g3      # a kit without a page never borrows another kit's link


def test_buyers_are_told_the_kit_comes_by_email(site):
    """Akhil chose email delivery (10 Dec 2026): every page with a price says where and when the kit arrives."""
    for p in site[1]:
        assert "the kit comes to the email you give on the payment page within 24 hours" in html(site, p), p


def test_checkout_on_links_to_our_razorpay_pay_page(monkeypatch, tmp_path):
    """With shop.json "checkout": true (Razorpay keys set in Netlify), kit and bundle buttons open /kits/pay/<id>/."""
    monkeypatch.setitem(S.CFG, "checkout", True)
    out, _ = S.build(tmp_path / "d", "https://kalpalabs.dpdns.org/kits")
    g2, home = (out / "tgpsc-group2" / "index.html").read_text(encoding="utf-8"), (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/kits/pay/tgpsc-group2/"' in g2 and 'href="/kits/pay/bundle/"' in g2 and 'href="/kits/pay/bundle/"' in home and 'href="/kits/app/"' in home
    assert "Payment page opens soon" in g2   # the institute card has no checkout yet
    if S.tax_on_sale():
        tax = (out / S.TAX_ID / "index.html").read_text(encoding="utf-8")
        assert f'href="/kits/pay/{S.TAX_ID}/"' in tax and "/pay/None/" not in tax


def test_checkout_price_list_matches_the_shop():
    """The order function charges only what this file says; it must equal the shop's own kits and approved prices."""
    got = json.loads(S.CATALOG.read_text(encoding="utf-8"))
    assert got == S.catalog(S.on_sale(), S.CFG["base"].rstrip("/")), "run python3 03-kits/shop/build_shop.py"
    assert got["items"]["bundle"]["paise"] == 49900 and {v["paise"] for k, v in got["items"].items() if k != "bundle"} == {19900}


def test_razorpay_pay_page_at_390_light_and_dark(tmp_path):
    """The checkout page the kit buttons open (00-hq/site/netlify/functions/_kits/pay-core.mjs), as a buyer's phone shows it:
    no sideways scroll, taps >= 44 px, Pay stays off until a real email is typed and the 18+ box is ticked.
    Razorpay's script is blocked here. (Test buy 13 Dec 2026: Razorpay's window asked no email, so our page asks.)"""
    from playwright.sync_api import sync_playwright
    core = ROOT / "00-hq" / "site" / "netlify" / "functions" / "_kits" / "pay-core.mjs"
    js = (f"import {{ payPage }} from {json.dumps(core.as_uri())};"
          "const r = payPage('tgpsc-group2', { env: { RAZORPAY_KEY_ID: 'rzp_test_X1', RAZORPAY_KEY_SECRET: 's' } });"
          "process.stdout.write(await r.text());")
    html = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=True).stdout
    assert "Pay ₹199 with Razorpay" in html
    bad = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
            pg.route("**/*", lambda r: r.abort() if "razorpay.com" in r.request.url else r.continue_())
            pg.set_content(html, wait_until="load")
            if pg.evaluate("document.documentElement.scrollWidth") > 390:
                bad.append(f"[{scheme}] sideways scroll")
            for sel in ("#email", "label[for=age], label:has(#age)", "#pay", "a.back"):
                h = pg.eval_on_selector(sel, "e => e.getBoundingClientRect().height")
                if h < 44:
                    bad.append(f"[{scheme}] {sel} is {h}px tall")
            if not pg.is_disabled("#pay"):
                bad.append(f"[{scheme}] Pay works before the 18+ tick")
            pg.tap("#age")
            if not pg.is_disabled("#pay"):
                bad.append(f"[{scheme}] Pay works with no email")
            pg.fill("#email", "name@gmail")
            pg.eval_on_selector("#email", "e => e.blur()")
            if not pg.is_disabled("#pay") or "incomplete" not in pg.inner_text("#emhint"):
                bad.append(f"[{scheme}] a half-typed email is not caught")
            pg.fill("#email", "name@gmail.com")
            if pg.is_disabled("#pay"):
                bad.append(f"[{scheme}] Pay still off after the tick")
            pg.tap("#pay")          # Razorpay's script is blocked, so the buyer must get a plain message, not a dead button
            if "did not load" not in pg.inner_text("#msg"):
                bad.append(f"[{scheme}] no message when the payment window can't load: {pg.inner_text('#msg')!r}")
            pg.close()
        b.close()
    assert not bad, bad

def test_upsc_and_tax_planner_on_sale(site):
    """Akhil, 12 Dec 2026: yes to selling UPSC CSE 2027 and the Salary Tax + SIP Planner at the kit price."""
    home = html(site, "index.html")
    assert 'href="/upsc-cse-2027/"' in home and f'href="/{S.TAX_ID}/"' in home
    u = html(site, "upsc-cse-2027/index.html")
    assert "2027-05-23" in u and "CONFIRMED" in u and "₹199" in u
    t = html(site, f"{S.TAX_ID}/index.html")
    assert "₹199" in t and "₹499" in t and "not tax, investment or legal advice" in t and "surcharge" in t
    assert "Hyderabad" in t and "12 lakh" in t
    llms = (site[0] / "llms.txt").read_text(encoding="utf-8")
    assert "UPSC CSE 2027" in llms and "Tax and SIP Planner" in llms


def test_reviews_block_is_empty_hidden_and_honest(site):
    """Verified buyer reviews (22 Dec 2026): each kit page, the tax planner and the home page (bundle) carry one hidden, empty
    block that reviews.js fills only with reviews buyers agreed to show. No placeholder, no made-up review, no rating markup."""
    for p in site[1]:
        h = html(site, p)
        assert h.count('data-reviews="') == 1, p
        block = re.search(r'<section class="rv" id="reviews" data-reviews="kits/([a-z0-9-]+)" aria-labelledby="[^"]+" hidden>(.*?)</section>', h, re.S)
        assert block, p
        want = "bundle" if p == "index.html" else p.split("/")[0]
        assert block.group(1) == want, p
        assert '<p class="rv-sum"></p><ul class="rv-l"></ul>' in block.group(2), "starts empty"
        assert "/reviews-policy" in block.group(2) and '<script src="' in h and 'reviews.js" defer></script>' in h
        assert not re.search(r"aggregaterating|\u2605|★|be the first", h, re.I), p
    js = (S.HERE / "reviews.js").read_text(encoding="utf-8")
    assert "innerHTML" not in js and "insertAdjacentHTML" not in js and "textContent" in js
    assert "if (!list.length) return;" in js, "zero shown reviews: the block stays hidden"
    assert (site[0] / "reviews.js").read_bytes() == (S.HERE / "reviews.js").read_bytes()
