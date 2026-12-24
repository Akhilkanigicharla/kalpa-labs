#!/usr/bin/env python3
"""Tests for launch20.py: each row catches the thing it is for, and the real pages pass (0 FAIL)."""
import importlib.util, pathlib, sys, tempfile

HERE = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("launch20", HERE / "launch20.py")
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

GOOD = """<!DOCTYPE html><html><body><a class="skip" href="#main">Skip to content</a><main id="main">
<h1>Kalpa Labs kit</h1><p>₹199. Pay once. The price shown is the full price: no extra charges.</p><a href="/pay">Pay</a>
<img src="a.png" alt="Kit cover"></main><footer>© 2026 Kalpa Labs · <a href="mailto:x@gmail.com">x@gmail.com</a>
<a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/refunds">Refunds</a><a href="/cookies">Cookies</a></footer></body></html>"""


def run(src, name="page.html"):
    d = pathlib.Path(tempfile.mkdtemp(dir=L.R))  # inside the repo, so relative_to(R) works
    p = d / name
    p.write_text(src, encoding="utf-8")
    try:
        return [(lvl, row) for lvl, row, _n, _w in L.check_page(p) if lvl != "PASS"]
    finally:
        p.unlink(); d.rmdir()


def fails(src):
    return {row for lvl, row in run(src) if lvl == "FAIL"}


failed = []
def check(ok, why):
    if not ok:
        failed.append(why)

check(fails(GOOD) == set(), f"a clean page has no FAIL: {fails(GOOD)}")
check(1 in fails(GOOD.replace('<a href="/privacy">Privacy</a>', "")), "no privacy link fails row 1")
check(3 in fails(GOOD.replace('<a href="/refunds">Refunds</a>', "")), "a selling page without a refund link fails row 3")
check(5 in fails(GOOD.replace("</body>", '<script src="https://www.googletagmanager.com/gtag/js"></script></body>')), "a tracker with no banner fails row 5")
check(6 in fails(GOOD.replace("</main>", '<form><input type="email" name="email"><input type="checkbox" name="consent" checked> I agree to offers</form></main>')),
      "a pre-ticked consent box fails row 6")
check(7 in fails(GOOD.replace("</main>", '<form><label>Email <input type="email"></label><label>Aadhaar number <input></label><a href="/privacy">privacy</a></form></main>')),
      "asking for Aadhaar fails row 7")
check(8 in fails(GOOD.replace("</body>", '<script src="https://cdn.evil.example/x.js"></script></body>')), "an unknown outside script fails row 8")
check(9 in fails(GOOD.replace("Pay once.", "Hurry, only 3 left!")), "fake scarcity fails row 9")
check(13 in fails(GOOD.replace(' alt="Kit cover"', "")), "an image without alt fails row 13")
check(15 in fails(GOOD.replace("<a href=\"/pay\">", '<a tabindex="3" href="/pay">')), "a positive tabindex fails row 15")
check(16 in fails(GOOD.replace("</footer>", "Plot no 12, Ameerpet, Hyderabad 500016</footer>")), "a street address fails row 16")
check(16 in fails(GOOD.replace("© 2026 ", "")), "a page with no copyright line fails row 16 (anti-clone item 13)")
check(16 not in fails(GOOD.replace("</footer>", "Udyam UDYAM-TS-02-0382711</footer>")), "an Udyam number is not an address")
own = GOOD.replace('<a href="/privacy">', '<a href="/tab-lifeboat/privacy.html">').replace('<a href="/terms">', '<a href="../terms.html">')
check(not ({1, 2} & {row for _l, row in run(own)}), "a product's own privacy and terms pages count as the legal links (24 Dec 2026)")
check({1, 2} <= {row for _l, row in run(GOOD.replace('<a href="/privacy">', '<a href="/blog/x">').replace('<a href="/terms">', '<a href="/y">'))}, "no legal link at all still fails rows 1 and 2")
warn = run(GOOD.replace("Pay once.", "India's #1 exam kit, 10,000+ students."))
check((("WARN", 12) in warn), "an unsourced claim is a WARN for a person to read")
code = L.main([])
check(code == 0, "the real customer pages have no FAIL (run python3 00-hq/tools/launch20.py)")

if failed:
    print("\n".join("FAIL " + f for f in failed)); sys.exit(1)
print("PASS launch20 tests")
