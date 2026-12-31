import pathlib
"""Book-list pages and the kit link to them: python3 -m pytest -q 03-kits/shop/test_books.py

Rules checked: Amazon.in allows affiliate links only on a public website (never in the kit files), links go straight to
amazon.in (no redirects), every affiliate link says "Ad" up front with rel="sponsored", the Associates sentence is on the
page before the list, nothing links to the pages while live=false, and live=true needs every book VERIFIED."""
import copy, importlib.util, json, pathlib, re, sys
import pytest

HERE = pathlib.Path(__file__).resolve().parent
_b = importlib.util.spec_from_file_location("build_books", HERE / "build_books.py")
B = importlib.util.module_from_spec(_b); _b.loader.exec_module(B)
_k = importlib.util.spec_from_file_location("kit_build", HERE.parent / "exam-kits" / "build.py")
K = importlib.util.module_from_spec(_k); _k.loader.exec_module(K)
BASE = "https://kits.example.org"
LINK = re.compile(r'<a [^>]*href="([^"]+)"[^>]*>')


def build(tmp, tag=""):
    old = B.CFG["affiliate_tag"]; B.CFG["affiliate_tag"] = tag
    try: return B.build(tmp / "dist", BASE)
    finally: B.CFG["affiliate_tag"] = old


def test_data_is_valid_and_not_live():
    assert B.validate() == []
    assert B.CFG["live"] is False and B.CFG["affiliate_tag"] == "kalpalabs21-21"   # Akhil's go + ASIN check come first


def test_every_shop_kit_has_a_book_list():
    assert set(B.S.CFG["official_checked"]) <= set(B.CFG["exams"])


def test_untagged_pages_have_no_ad_and_plain_links(tmp_path):
    out, pages = build(tmp_path)
    assert len(pages) == 1 + len(B.CFG["exams"])
    for p in pages:
        t = (out / p).read_text(encoding="utf-8")
        assert ">Ad<" not in t and "tag=" not in t and "Associate" not in t
        for u in LINK.findall(t):
            assert u.startswith(("/", "#", "https://www.amazon.in/dp/", BASE, "mailto:hustlerlobo29@gmail.com")) or u.startswith("https://kits.example.org"), u


def test_tagged_pages_disclose_upfront(tmp_path):
    out, _ = build(tmp_path, "kalpalabs21-21")
    for x, ex in B.CFG["exams"].items():
        t = (out / f"books/{x}/index.html").read_text(encoding="utf-8")
        first_amazon = t.index("https://www.amazon.in/dp/")
        assert t.index("As an Amazon Associate I earn from qualifying purchases") < first_amazon   # before the list
        amazon = [m for m in re.finditer(r'<a [^>]*href="https://www\.amazon\.in/dp/([0-9A-Z]{10})\?tag=kalpalabs21-21"[^>]*>', t)]
        assert len(amazon) == len(ex["books"])
        for m in amazon:
            assert 'rel="sponsored noopener"' in m.group(0)
            assert t[:m.start()].rstrip().endswith('<span class="ad">Ad</span>')                    # label right before each link
        assert "amzn.to" not in t and "/go/" not in t


def test_bad_tag_and_live_without_checks_are_refused():
    c = copy.deepcopy(B.CFG); c["affiliate_tag"] = "evil\" onclick=x"
    assert any("affiliate_tag" in e for e in B.validate(c))
    c = copy.deepcopy(B.CFG); c["live"] = True
    assert any("VERIFIED" in e for e in B.validate(c))
    c["exams"]["ssc-cgl"]["books"][0]["asin"] = "javascript:"
    assert any("asin" in e for e in B.validate(c))


def test_kit_link_only_when_live(tmp_path):
    assert B.kit_link("tgpsc-group-2") is None and K.books_link("tgpsc-group-2") is None
    c = copy.deepcopy(B.CFG); c["live"] = True
    p = tmp_path / "books.json"; p.write_text(json.dumps(c), encoding="utf-8")
    want = "https://kalpalabs.dpdns.org/kits/books/tgpsc-group2/"
    assert B.kit_link("tgpsc-group-2", c) == want and K.books_link("tgpsc-group-2", p) == want
    assert K.books_link("upsc-cse", p).endswith("/books/upsc-cse-2027/") and K.books_link("ap-tet", p).endswith("/books/ap-tet/") and K.books_link("nonexistent-exam", p) is None


def test_live_link_lands_in_the_kit_resources_sheet(tmp_path, monkeypatch):
    monkeypatch.setattr(K, "books_link", lambda i, path=None: "https://kalpalabs.dpdns.org/kits/books/ssc-cgl/")
    ex = K.load_exams("ssc-cgl")[0]
    f = K.build(ex, tmp_path / "k.xlsx")
    from openpyxl import load_workbook
    vals = [str(c.value) for row in load_workbook(f)["Resources"].iter_rows() for c in row if c.value]
    link = [v for v in vals if "books/ssc-cgl" in v]
    assert link and link[0].startswith('=HYPERLINK("https://kalpalabs.dpdns.org/kits/books/ssc-cgl/"')
    assert not any("amazon" in v.lower() or "tag=" in v for v in vals)                          # no Amazon link in the file


def test_tap_sweep_390_light_and_dark(tmp_path):
    """Every book page at phone size, light and dark, with the Ad labels on (the busiest version)."""
    import functools, http.server, os, threading
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        if os.environ.get("CI"): raise
        pytest.skip("needs Playwright Chromium (runs in CI)")
    _t = importlib.util.spec_from_file_location("tap", HERE.parents[1] / "00-hq" / "site" / "tests" / "test_tap_sweep.py")
    TAP = importlib.util.module_from_spec(_t); _t.loader.exec_module(TAP)
    out, pages = build(tmp_path, "kalpalabs21-21")
    h = functools.partial(type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None}), directory=str(out))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url, bad = f"http://127.0.0.1:{srv.server_address[1]}/", []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            for scheme in ("light", "dark"):
                for path in pages:
                    pg = b.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, color_scheme=scheme)
                    errs = []
                    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    # the shared site skin lives at /v2/ on the HQ site, not in dist (22 Dec 2026): serve it from 00-hq/site/v2
                    v2 = pathlib.Path(__file__).resolve().parents[2] / "00-hq" / "site" / "v2"
                    pg.route("**/v2/*", lambda r: r.fulfill(path=str(v2 / r.request.url.rsplit("/", 1)[1])))
                    # and the Kalpa UI type system at /kui/ (UI pass 23 Dec 2026)
                    kui = v2.parent / "kui"
                    pg.route("**/kui/*", lambda r: r.fulfill(path=str(kui / r.request.url.rsplit("/", 1)[1])))
                    pg.goto(url + path.removesuffix("index.html"), wait_until="load")
                    bad += [f"[{scheme}] {path}: {x}" for x in TAP.sweep(pg) + errs]
                    if pg.evaluate("document.documentElement.scrollWidth") > 390: bad.append(f"[{scheme}] {path}: wider than 390px")
                    pg.close()
            b.close()
    finally:
        srv.shutdown()
    assert not bad, bad[:8]
