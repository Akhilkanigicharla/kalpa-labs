"""A369 how-to-use manual: content checks (fast) + the built PDFs + the in-app "How to use" screen (390 px, light + dark).

  python3 -m pytest 03-kits/manual/tests -q
"""
import functools, http.server, importlib.util, json, pathlib, re, threading

import pytest

HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
TRACKER = HERE.parent / "tracker-app"


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


MB = load("kl_manual_build", HERE / "build.py")
C = json.loads((HERE / "content.json").read_text(encoding="utf-8"))
L = json.loads((TRACKER / "web" / "labels.json").read_text(encoding="utf-8"))
REF = re.compile(r"\{\{(\w+)\}\}")
SCRIPT = {"te": re.compile(r"[ఀ-౿]"), "hi": re.compile(r"[ऀ-ॿ]")}


def texts(M):
    yield M["title"]; yield M["intro"]; yield M["honest"]
    for s in M["sections"]:
        yield s["title"]
        if s.get("intro"):
            yield s["intro"]
        for it in s["items"]:
            yield it["title"]
            yield from it["lines"]


# ---------------------------------------------------------------- content
def test_three_languages_same_shape():
    assert set(C) == {"en", "te", "hi"}
    shape = lambda M: [(s["id"], s["kind"], bool(s["app"]), [(it.get("img"), it.get("icon"), bool(it.get("pdf")), len(it["lines"])) for it in s["items"]])
                       for s in M["sections"]]
    assert shape(C["te"]) == shape(C["en"]) == shape(C["hi"])
    ids = [s["id"] for s in C["en"]["sections"]]
    assert ids == ["quick", "screens", "sheets", "alerts", "routine", "faq", "help"]       # the 7 parts Akhil asked for, in order
    assert len(C["en"]["sections"][0]["items"]) == 3 and len(C["en"]["sections"][5]["items"]) >= 6


def test_every_button_name_comes_from_the_app():
    for lang, M in C.items():
        for t in texts(M):
            for k in REF.findall(t):
                assert k in L[lang], f"{lang}: {{{{{k}}}}} is not an app label"
                assert "{" not in L[lang][k], f"{lang}: {k} has its own placeholders, use [[...]]"
            assert t.count("[[") == t.count("]]"), f"{lang}: unbalanced [[ ]] in {t!r}"
    assert {"help_btn", "help_back", "help_err"} <= set(L["en"]) & set(L["te"]) & set(L["hi"])


def test_every_picture_is_known_and_used():
    known = set(MB.TRACKER_SHOTS) | set(MB.SHEET_SHOTS) | set(MB.ART)
    used = {it["img"] for s in C["en"]["sections"] for it in s["items"] if it.get("img")}
    assert used <= known, used - known
    assert set(MB.SHEET_SHOTS) | set(MB.ART) <= used
    assert set(MB.TRACKER_SHOTS) <= used                                           # every screenshot taken is printed


def test_short_sentences_native_script():
    for lang, M in C.items():
        for t in texts(M):
            for sentence in re.split(r"(?<=[.?!।])\s+", REF.sub("x", t)):
                assert len(sentence.split()) <= 24, f"{lang}: long sentence: {sentence}"
            if lang in SCRIPT and t not in ("[support contact]",) and not re.fullmatch(r"(\{\{\w+\}\}|[\s→.।])+", t):
                assert SCRIPT[lang].search(t), f"{lang}: not written in {lang} script: {t!r}"


def test_honest_claims_and_placeholders():
    banned = re.compile(r"guarantee|assured|sure.?shot|100\s?%|surely|गारंटी|पक्का|गैरंटी|గ్యారంటీ|ఖచ్చితంగా ర్యాంక్", re.I)
    for lang, M in C.items():
        joined = "\n".join(texts(M))
        assert not banned.search(joined), f"{lang}: promise-like word {banned.search(joined).group(0)!r}"
        assert "[support contact]" in joined and "[channel link]" in joined
        assert M["honest"] and M["example"]
    assert "official" in C["en"]["honest"] and "do not promise" in C["en"]["honest"]


# ---------------------------------------------------------------- built PDFs (pictures from the real builds)
@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("manual")
    return out, MB.build(out, reuse_img=False, preview=False)


def test_pdfs_built_with_every_picture(built):
    from pypdf import PdfReader
    out, res = built
    assert set(res) == {"en", "te", "hi"}
    for lang, (pdf, pages) in res.items():
        r = PdfReader(str(pdf))
        assert 10 <= len(r.pages) <= 24, f"{lang}: {len(r.pages)} pages"
        w, h = float(r.pages[0].mediabox.width), float(r.pages[0].mediabox.height)
        assert abs(w - 419.5) < 3 and abs(h - 595.3) < 3, "A5"
        assert pdf.stat().st_size < 5_000_000
        assert set(pages) == {s["id"] for s in C[lang]["sections"]} and list(pages.values()) == sorted(pages.values())
        page = (out / f"manual-{lang}.html").read_text(encoding="utf-8")
        assert "{{" not in page and "[[" not in page
        assert all(f'<span class="p">{n}</span>' in page for n in pages.values()), "contents list has page numbers"
        for src in re.findall(r'src="(img/[^"]+)"', page):
            f = out / src
            assert f.exists() and f.stat().st_size > 10_000, f"{lang}: missing picture {src}"
        fonts = {str(fo.get("/BaseFont", "")) for pg in r.pages for fo in (pg.get("/Resources", {}).get("/Font", {}) or {}).values()
                 for fo in [fo.get_object()]}
        need = {"te": "NotoSansTelugu", "hi": "NotoSansDevanagari", "en": "NotoSans-"}[lang]
        assert any(need in f for f in fonts), f"{lang}: font {need} not embedded: {fonts}"
    for lang in ("en", "te", "hi"):
        for shot in MB.TRACKER_SHOTS:
            from PIL import Image
            with Image.open(out / "img" / lang / f"{shot}.png") as im:
                assert im.size == (780, 1688), (lang, shot, im.size)          # 390 x 844 phone at 2x
    for shot in MB.SHEET_SHOTS:
        assert (out / "img" / f"{shot}.png").stat().st_size > 20_000


# ---------------------------------------------------------------- the in-app "How to use" screen
@pytest.fixture(scope="module")
def site(tmp_path_factory):
    tb = load("kl_tracker_build_t", TRACKER / "build.py")
    out = tmp_path_factory.mktemp("tracker")
    assert tb.main(["--only", "ibps-clerk", "--out", str(out)]) == 0

    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Q, directory=str(out)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield out, f"http://127.0.0.1:{srv.server_address[1]}/ibps-clerk/"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


def test_manual_json_ships_offline(site):
    out, _ = site
    m = json.loads((out / "ibps-clerk" / "manual.json").read_text(encoding="utf-8"))
    assert set(m) == {"en", "te", "hi"}
    assert [s["id"] for s in m["en"]["sections"]] == [s["id"] for s in C["en"]["sections"] if s["app"]]
    assert "'manual.json'" in (out / "ibps-clerk" / "sw.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("lang", ["en", "te", "hi"])
def test_how_to_use_screen_390(site, browser, lang, scheme):
    from playwright.sync_api import expect
    tap = load("tap", ROOT / "00-hq/site/tests/test_tap_sweep.py")
    _, url = site
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
    pg = ctx.new_page(); pg.clock.install(time="2026-12-04T09:00:00")
    errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('kalpa-tracker:ibps-clerk:v2', JSON.stringify({v:2,exam:'ibps-clerk',lang:'%s',theme:'system',welcomed:true,"
                       "start:'2026-12-01',topics:{},days:[],mocks:[],tm:{},mins:{},timer:null}))" % lang)
    pg.goto(url)
    pg.locator(".tab").nth(3).click()
    btn = pg.get_by_role("button", name=L[lang]["help_btn"])
    expect(btn).to_be_visible()                                                   # one tap from More
    btn.click()
    M = C[lang]
    expect(pg.get_by_role("heading", name=M["title"])).to_be_visible()
    app_secs = [s for s in M["sections"] if s["app"]]
    expect(pg.locator(".man section")).to_have_count(len(app_secs))
    body = pg.locator(".man").inner_text()
    assert "{{" not in body and "[[" not in body and L[lang]["nav_more"] in body
    assert all(it["title"] not in body for s in app_secs for it in s["items"] if it.get("pdf")), "print-only lines stay out of the app"
    assert pg.locator(".tab[aria-current=page]").inner_text().strip() == L[lang]["nav_more"]
    faq = pg.locator(".qa").first
    faq.locator("summary").click(); expect(faq).to_have_attribute("open", "")
    assert pg.evaluate("document.scrollingElement.scrollWidth") <= 391, "page scrolls sideways"
    summaries = pg.locator(".qa summary")
    assert all(summaries.nth(i).bounding_box()["height"] >= 44 for i in range(summaries.count()))
    bad = tap.sweep(pg)
    assert not bad, "\n".join(bad)
    pg.get_by_role("button", name=L[lang]["help_back"]).click()
    expect(pg.get_by_role("heading", name=L[lang]["more_title"], exact=True)).to_be_visible()
    assert not errs
    ctx.close()


def test_how_to_use_load_failure_has_retry(site, browser):
    from playwright.sync_api import expect
    _, url = site
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="block")   # route() cannot see SW fetches
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('kalpa-tracker:ibps-clerk:v2', JSON.stringify({v:2,exam:'ibps-clerk',lang:'en',theme:'system',welcomed:true,"
                       "start:'2026-12-01',topics:{},days:[],mocks:[],tm:{},mins:{},timer:null}))")
    pg.route("**/manual.json", lambda r: r.abort())
    pg.goto(url); pg.locator(".tab").nth(3).click(); pg.locator(".help-btn").click()
    expect(pg.get_by_text(L["en"]["help_err"])).to_be_visible()
    pg.unroute("**/manual.json")
    pg.get_by_role("button", name=L["en"]["retry"]).click()
    expect(pg.get_by_role("heading", name=C["en"]["title"])).to_be_visible()
    ctx.close()


def test_how_to_use_works_offline(site, browser):
    from playwright.sync_api import expect
    _, url = site
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, service_workers="allow")
    pg = ctx.new_page()
    pg.add_init_script("localStorage.setItem('kalpa-tracker:ibps-clerk:v2', JSON.stringify({v:2,exam:'ibps-clerk',lang:'hi',theme:'system',welcomed:true,"
                       "start:'2026-12-01',topics:{},days:[],mocks:[],tm:{},mins:{},timer:null}))")
    pg.goto(url); pg.evaluate("navigator.serviceWorker.ready.then(() => true)")
    pg.reload(); pg.wait_for_function("navigator.serviceWorker.controller !== null")
    ctx.set_offline(True)
    pg.reload(); pg.locator(".tab").nth(3).click(); pg.locator(".help-btn").click()       # first open of the guide happens offline
    expect(pg.get_by_role("heading", name=C["hi"]["title"])).to_be_visible()
    ctx.close()


def test_contact_comes_from_one_config(built):
    """contact.json fills [support contact] (a mail link) everywhere; [channel link] prints 'coming soon' until the channel exists."""
    out, _ = built
    c = MB.contact()
    for lang in ("en", "te", "hi"):
        page = (out / f"manual-{lang}.html").read_text(encoding="utf-8")
        assert C[lang]["channel_soon"] in page
        if not c["channel"]:
            assert "[channel link]" not in page
        if c["email"]:
            assert "[support contact]" not in page and f'href="mailto:{c["email"]}"' in page
        else:
            assert '<span class="todo">[support contact]</span>' in page
