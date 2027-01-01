"""Ledger Peaks in a real browser, like a customer on a phone (390 x 844, light and dark), against the built page
(06-finops/site/build.py -> _dist) served with the same strict CSP the company site sends under /ledger-peaks/.

Covers: sample data flow, every export format at once, bad files, remove + Undo, autosaved settings, live price swap,
the paid pack (locked, unlocked, refunded), restore by payment ID, keyboard use of the chart, tap targets >= 44 px,
no sideways scroll, no console or CSP errors, and that no request ever carries file contents.
CI: quality.yml job python-worlds (b6) installs Playwright Chromium. Skips only when Chromium itself is missing."""
import json, re, subprocess, threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FIX = ROOT / "06-finops/tests/fixtures/usage"
SECRET = "SECRET PROMPT TEXT"   # in litellm_spendlogs.csv: must never leave the page

pw = pytest.importorskip("playwright.sync_api")
# Waits use expect() and locators, never page.wait_for_function: its polling evaluates a string with eval, which the strict
# /ledger-peaks/ CSP (script-src 'self', no 'unsafe-eval') rightly refuses, so those waits failed with EvalError in CI.
expect = pw.expect


def _dist():
    import importlib.util
    spec = importlib.util.spec_from_file_location("lp_site", ROOT / "06-finops/site/build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(), mod.CSP


DIST, CSP = _dist()


class Handler(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json"}

    def end_headers(self):
        self.send_header("Content-Security-Policy", CSP)
        self.send_header("X-Content-Type-Options", "nosniff")
        super().end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def base():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(DIST)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


@pytest.fixture(scope="module")
def browser():
    with pw.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception as e:  # a failing check must fail; only a missing browser skips
            pytest.skip(f"Playwright Chromium not available: {e}")
        yield b
        b.close()


PACK = json.loads(subprocess.run(["node", "-e", "import('./06-finops/src/pack/content.mjs').then(m=>console.log(JSON.stringify(m.pack())))"],
                                 cwd=ROOT, capture_output=True, text=True, check=True).stdout)
UNLOCK = {"item": "ledgerpeaks", "pid": "pay_TEST123456", "exp": 0, "sig": "a" * 64}


def open_page(browser, base, scheme="light", api=None, storage=None):
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                              color_scheme=scheme, timezone_id="Europe/London")
    if storage:
        ctx.add_init_script(f"for (const [k, v] of Object.entries({json.dumps(storage)})) localStorage.setItem(k, v);")
    page = ctx.new_page()
    page.errors, page.sent, page.failed_on_purpose = [], [], set()
    # Chromium logs every 4xx/5xx response as a console error ("Failed to load resource"). The API answers below that are
    # errors on purpose (prices down, pack locked, unknown payment ID) are remembered by URL and left out of no_problems;
    # any other failed resource, script error or CSP violation still fails the test.
    page.on("console", lambda m: m.type == "error" and not (m.text.startswith("Failed to load resource") and (m.location or {}).get("url") in page.failed_on_purpose)
            and page.errors.append(m.text))
    page.on("pageerror", lambda e: page.errors.append(str(e)))
    page.on("request", lambda r: page.sent.append((r.method, r.url, r.post_data or "")))
    api = api or {}

    def answer(name, default):
        def handle(route):
            spec = api.get(name, default)
            if spec["status"] >= 400:
                page.failed_on_purpose.add(route.request.url)
            route.fulfill(**spec)
        return handle

    page.route("**/ledger-peaks/api/prices", answer("prices", {"status": 503, "body": '{"error":"down"}', "content_type": "application/json"}))
    page.route("**/ledger-peaks/api/pack", answer("pack", {"status": 403, "body": '{"ok":false}', "content_type": "application/json"}))
    page.route("**/apps/api/restore", answer("restore", {"status": 404, "body": '{"error":"We could not find that payment ID."}', "content_type": "application/json"}))
    # region.js (shared site script) asks the company site's /api/region function; the static test server has no functions
    page.route("**/api/region", answer("region", {"status": 200, "body": '{"region":"intl","country":"GB","hold":false}', "content_type": "application/json"}))
    page.goto(f"{base}/ledger-peaks/")
    page.wait_for_selector("#asof .dot")
    if scheme == "dark":
        page.click("#theme")
    return page


def no_problems(page, base):
    assert page.errors == [], page.errors
    for method, url, body in page.sent:
        assert url.startswith(base) or url.startswith("blob:") or url.startswith("data:"), f"request left the site: {url}"
        assert SECRET not in body, "file contents were sent"
        assert "cust_00" not in body, "sample customer ids were sent"


def tap_sweep(page):
    """Every visible control >= 44 px tall and wide (inline text links excepted), no sideways scroll."""
    bad = page.evaluate("""() => [...document.querySelectorAll('button, a.btn, select, input:not([type=file]):not([type=range]):not([type=checkbox]), summary, .nav a, .foot a')]
      .filter(e => e.offsetParent !== null).map(e => [e, e.getBoundingClientRect()])
      .filter(([e, r]) => r.width > 0 && (r.height < 43.5 || r.width < 43.5)).map(([e, r]) => `${e.tagName}.${e.className} ${e.textContent.trim().slice(0, 30)} ${Math.round(r.width)}x${Math.round(r.height)}`)""")
    assert bad == [], bad
    assert page.evaluate("document.documentElement.scrollWidth") <= 391, "page scrolls sideways at 390 px"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_sample_flow_on_a_phone(browser, base, scheme):
    page = open_page(browser, base, scheme)
    assert page.locator("h1").count() == 1
    assert page.get_attribute("html", "data-theme") == scheme
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#dash:not([hidden]) .kpi")
    kpis = page.locator(".kpi").all_inner_texts()
    assert len(kpis) == 4 and "Total AI cost" in kpis[0] and "$" in kpis[0]
    assert page.locator("#chart svg path.line").count() == 1
    assert "3 Dec 2026" in page.inner_text("#anom"), "the planted runaway day is flagged"
    assert page.locator("#t-model tbody tr").count() >= 4
    assert page.locator("#wi-sw li").count() >= 3
    assert "less" in page.inner_text("#wi-b")
    assert "No personal-data" in page.inner_text("#pii")
    assert page.locator("#file-list .file.done").count() == 1
    tap_sweep(page)
    page.screenshot(path=f"/tmp/lp-{scheme}-sample.png", full_page=True)
    no_problems(page, base)
    page.context.close()


def test_every_export_format_at_once(browser, base):
    page = open_page(browser, base)
    files = sorted(p for p in FIX.iterdir() if p.name != "prices_test.json")
    page.set_input_files("#files", [str(p) for p in files])
    expect(page.locator("#file-list .file.done")).to_have_count(len(files), timeout=20000)
    labels = page.inner_text("#file-list")
    for label in ("OpenAI usage", "Anthropic Console CSV", "Azure OpenAI", "Bedrock", "Vertex", "OpenRouter", "LiteLLM", "Langfuse", "Generic"):
        assert label in labels, label
    assert "skipped" in page.inner_text("#dq")
    assert "Unpriced models" in page.inner_text("#dq")
    assert "E-mail" in page.inner_text("#pii"), "the e-mail in the Bedrock log prompt is counted"
    assert "@" not in page.inner_text("#pii"), "but never shown"
    no_problems(page, base)
    page.context.close()


def test_bad_files_say_what_to_do(browser, base, tmp_path):
    (tmp_path / "empty.csv").write_text("")
    (tmp_path / "doc.pdf").write_bytes(b"%PDF-1.4")
    (tmp_path / "junk.json").write_text("{not json")
    page = open_page(browser, base)
    page.set_input_files("#files", [str(tmp_path / n) for n in ("empty.csv", "doc.pdf", "junk.json")])
    expect(page.locator("#file-list .file.error")).to_have_count(3)
    t = page.inner_text("#file-list")
    assert "empty" in t and "CSV, JSON or JSON Lines" in t and "Could not read" in t
    assert page.is_hidden("#dash")
    no_problems(page, base)
    page.context.close()


def test_remove_has_undo_and_clear_all(browser, base):
    page = open_page(browser, base)
    page.set_input_files("#files", [str(FIX / "openai_usage.json"), str(FIX / "generic.csv")])
    expect(page.locator("#file-list .file.done")).to_have_count(2)
    page.click("#file-list .file >> nth=0 >> button")
    assert page.locator("#file-list .file").count() == 1
    page.click("#toast button")
    assert page.locator("#file-list .file").count() == 2
    page.click("#clear")
    assert page.locator("#file-list .file").count() == 0
    assert page.is_visible("#xray-empty")
    page.wait_for_timeout(6500)
    assert page.locator("#file-list .file").count() == 0
    page.context.close()


def test_settings_autosave_and_filters(browser, base):
    page = open_page(browser, base)
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#dash:not([hidden]) .kpi")
    all_total = page.inner_text(".kpi >> nth=0")
    page.select_option("#f-prov", "openai")
    expect(page.locator(".kpi").first).not_to_contain_text(all_total.split("\n")[1])
    page.select_option("#f-cur", "INR")
    expect(page.locator(".kpi").first).to_contain_text("₹")
    assert page.evaluate("JSON.parse(localStorage.getItem('lp-settings')).currency") == "INR"
    page.reload()
    page.wait_for_selector("#asof .dot")
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#dash:not([hidden]) .kpi")
    assert "₹" in page.inner_text(".kpi >> nth=0") and page.input_value("#f-prov") == "openai"
    page.context.close()


def test_live_prices_replace_the_dated_copy(browser, base):
    t = json.loads((DIST / "ledger-peaks/data/prices.json").read_text())
    t["as_of"] = "2099-01-01T00:00:00.000Z"
    page = open_page(browser, base, api={"prices": {"status": 200, "body": json.dumps(t), "content_type": "application/json"}})
    expect(page.locator("#asof")).to_have_text(re.compile(r"^\s*Live"))
    assert page.locator("#asof .dot.ok").count() == 1
    page.context.close()


def test_pack_locked_then_open_with_a_valid_unlock(browser, base):
    page = open_page(browser, base)
    assert page.is_visible("#pack-buy") and page.is_hidden("#pack-open")
    page.context.close()
    page = open_page(browser, base, api={"pack": {"status": 200, "body": json.dumps({"ok": True, "pack": PACK}), "content_type": "application/json"}},
                     storage={"kalpa-unlock:ledgerpeaks": json.dumps(UNLOCK)})
    page.wait_for_selector("#pack-doc .notice")
    assert page.is_hidden("#pack-buy")
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#dash:not([hidden]) .kpi")
    page.fill(".pack-form input >> nth=0", "Acme AI")
    expect(page.locator("#pack-doc")).to_contain_text("Acme AI")
    doc = page.inner_text("#pack-doc")
    assert "models across" in doc and "not a certification" in doc and "{{" not in doc
    assert not re.search(r"\bcompliant\b|\bcertified\b", doc, re.I)
    with page.expect_download() as d:
        page.click("text=Download pack (Markdown)")
    assert d.value.suggested_filename.endswith(".md")
    tap_sweep(page)
    no_problems(page, base)
    page.context.close()


def test_pack_refunded_says_so(browser, base):
    page = open_page(browser, base, api={"pack": {"status": 403, "body": '{"ok":false,"refunded":true,"error":"This payment was refunded."}', "content_type": "application/json"}},
                     storage={"kalpa-unlock:ledgerpeaks": json.dumps(UNLOCK)})
    page.wait_for_selector("#pack-open .alert")
    assert "refunded" in page.inner_text("#pack-open")
    page.context.close()


def test_restore_checks_the_id_then_opens_the_pack(browser, base):
    page = open_page(browser, base, api={"restore": {"status": 200, "body": json.dumps({"paid": True, "unlock": UNLOCK}), "content_type": "application/json"},
                                         "pack": {"status": 200, "body": json.dumps({"ok": True, "pack": PACK}), "content_type": "application/json"}})
    page.fill("#pid", "hello")
    page.click("#restore button")
    assert "starts with pay_" in page.inner_text("#pid-err")
    assert page.get_attribute("#pid", "aria-invalid") == "true"
    page.fill("#pid", "pay_TEST123456")
    page.click("#restore button")
    page.wait_for_selector("#pack-doc .notice")
    page.context.close()


def test_keyboard_reads_the_chart(browser, base):
    page = open_page(browser, base)
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#chart svg")
    page.focus("#chart svg")
    page.keyboard.press("End")
    last = page.inner_text("#chart-read")
    page.keyboard.press("ArrowLeft")
    assert page.inner_text("#chart-read") != last and "2026" in last
    page.context.close()


def test_export_downloads(browser, base):
    page = open_page(browser, base)
    page.locator("[data-sample]").first.click()
    page.wait_for_selector("#dash:not([hidden]) .kpi")
    with page.expect_download() as d:
        page.click("text=Usage CSV (FOCUS columns)")
    text = Path(d.value.path()).read_text()
    assert text.startswith("ChargePeriodStart,") and "cust_00" not in text, "customer ids masked by default"
    page.context.close()
