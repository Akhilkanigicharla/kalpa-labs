"""A118 tests for social/hfvideo.py (HyperFrames videos). Fast tests need no network or Node.
KL_RENDER=1 also renders both samples with HyperFrames and checks the frames (Node 22 + FFmpeg; CI does this).
Run: python3 social/test_hfvideo.py"""
import json
import os
import pathlib
import re
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from social import hfvideo, shots  # noqa: E402

SAMPLES = pathlib.Path(__file__).parent / "video-samples"
OFFER = json.loads((SAMPLES / "offer-salon.json").read_text(encoding="utf-8"))
PROD = json.loads((SAMPLES / "product-tracker.json").read_text(encoding="utf-8"))
EXPL = json.loads((SAMPLES / "explainer-te.json").read_text(encoding="utf-8"))


def bad(template, data, word):
    try:
        hfvideo.validate(template, data)
    except hfvideo.VideoDataError as e:
        assert word in str(e), (word, str(e))
        return
    raise AssertionError(f"accepted bad data, expected error about {word}")


def test_samples_fill_every_placeholder():
    for tpl, data in (("offer", OFFER), ("explainer", EXPL)):
        page = hfvideo.fill(tpl, data)
        assert not re.search(r"\{\{\w+\}\}", page), tpl
        assert 'data-composition-id="main"' in page and 'data-duration="12"' in page
        assert "+91 98765 43210" in page
    page = hfvideo.fill("product", PROD)
    assert not re.search(r"\{\{\w+\}\}", page) and 'data-duration="15"' in page


def test_no_network_no_paid_api():
    # every asset is local: no http(s) URL, no GSAP/CDN script, no external font
    for tpl in ("offer", "explainer", "product"):
        raw = (hfvideo.TEMPLATES / f"{tpl}.html").read_text(encoding="utf-8")
        assert not re.search(r"https?://|//cdn|<script", raw), tpl


def test_html_is_escaped():
    d = {**OFFER, "business": '<img src=x onerror="alert(1)">', "headline": "A & B <b>"}
    page = hfvideo.fill("offer", d)
    assert "<img" not in page and "&lt;img" in page and "A &amp; B &lt;b&gt;" in page


def test_worst_case_lengths_shrink_font():
    long = {**OFFER, "business": "B" * 40, "headline": "W" * 60, "lines": ["x" * 48] * 3, "cta": "c" * 40}
    page = hfvideo.fill("offer", long)
    assert ".head{font-family:Anton,NotoTe,sans-serif;font-size:96px" in page
    assert hfvideo._size("short", 150, 96) == 150 and hfvideo._size("y" * 32, 150, 96) == 123


def test_emoji_and_rupee_cleaned():
    v = hfvideo.validate("offer", {**OFFER, "headline": "Diwali 🎉 offer", "price": "₹999"})
    assert v["headline"] == "Diwali offer" and v["price"] == "Rs 999"


def test_bad_data_refused():
    bad("offer", {**OFFER, "business": ""}, "business")
    bad("offer", {**OFFER, "headline": "x" * 61}, "max 60")
    bad("offer", {**OFFER, "whatsapp": "12345"}, "whatsapp")
    bad("offer", {**OFFER, "whatsapp": "+91 58765 43210"}, "whatsapp")
    bad("offer", {**OFFER, "lines": []}, "lines")
    bad("offer", {**OFFER, "lines": ["a", "b", "c", "d"]}, "lines")
    bad("offer", {**OFFER, "lines": "one line"}, "lines")
    bad("offer", {**OFFER, "headline": 42}, "text")
    bad("offer", {**OFFER, "lang": "fr"}, "lang")
    bad("offer", {**OFFER, "headline": "दिवाली ऑफर"}, "fonts")  # no Devanagari font yet
    bad("offer", {**OFFER, "headline": "a‮b"}, "fonts")  # bidi override refused
    bad("explainer", {**EXPL, "problem": None}, "text")
    bad("tour", OFFER, "template")
    bad("offer", ["not", "a", "dict"], "object")


def test_whatsapp_formats():
    for raw in ("9876543210", "+91 98765 43210", "91-98765-43210", "98765-43210"):
        assert hfvideo._whatsapp(raw) == "+91 98765 43210", raw


def test_build_copies_fonts():
    with tempfile.TemporaryDirectory() as d:
        out = pathlib.Path(d) / "proj"
        idx = hfvideo.build("explainer", EXPL, out)
        assert idx.exists() and "కాల్స్" in idx.read_text(encoding="utf-8")
        for f in hfvideo.FONT_FILES:
            assert (out / "fonts" / f).stat().st_size > 1000
            assert f"url(fonts/{f})" in idx.read_text(encoding="utf-8")


def test_cli_reports_bad_data():
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "bad.json"
        p.write_text(json.dumps({**OFFER, "whatsapp": "1"}), encoding="utf-8")
        assert hfvideo.main(["build", "--template", "offer", "--data", str(p), "--out", d + "/o"]) == 2
        p.write_text("{not json", encoding="utf-8")
        assert hfvideo.main(["build", "--template", "offer", "--data", str(p), "--out", d + "/o"]) == 2


def test_product_video_refuses_bad_data():
    bad("product", {**PROD, "key": "tomorrow"}, "word of the hook")
    bad("product", {**PROD, "url": "github.com/x/y"}, "url")          # never the code repository
    bad("product", {**PROD, "url": "evil.example/kits"}, "url")
    bad("product", {**PROD, "screen": "../../etc/passwd"}, "picture inside")
    bad("product", {**PROD, "screen": "README.md"}, "picture inside")
    bad("product", {**PROD, "screen": "04-extensions/site/shots/popup-light.png"}, "sharp")  # 358 px wide
    bad("product", {**PROD, "targets": PROD["targets"][:1]}, "2 or 3")
    bad("product", {**PROD, "targets": [{**PROD["targets"][0], "x": 700}] * 2}, "outside")
    bad("product", {**PROD, "targets": [{**PROD["targets"][0], "y": True}] * 2}, "number")
    bad("product", {**PROD, "lines": ["one"]}, "2 or 3")
    page = hfvideo.fill("product", {**PROD, "hook": "<b>Today</b> what?", "key": "today"})
    # a later scene must not be drawn before its time (24 Dec 2026: scene 2 hid the hook for 3.8 seconds)
    for tpl, data in (("product", PROD), ("offer", OFFER), ("explainer", EXPL)):
        for name, delay, fill in re.findall(r"\.s[23]\{animation:(\w+) [\d.]+s linear ([\d.]+)s (\w+)\}", hfvideo.fill(tpl, data)):
            first = re.search(rf"@keyframes {name}\{{(.*?)\}}", hfvideo.fill(tpl, data)).group(1)
            assert fill == "forwards" or not first.startswith("0%,") and "0%{opacity:1" not in first, (tpl, name)
    assert "<b>Today" not in page and '<span class="key">Today' in page


def test_shots():
    # a bracket snaps on only after the scan line has passed the place, in order, never two at once
    t = [{"x": 0, "y": 500, "w": 90, "h": 50, "label": "B"}, {"x": 0, "y": 100, "w": 90, "h": 50, "label": "A & a"},
         {"x": 100, "y": 100, "w": 90, "h": 50, "label": "C"}]
    out, says = shots.focus(t, 1, 1000, 4, 4)
    at = [float(x) for x in re.findall(r"--at:([\d.]+)s", out)]
    assert at == sorted(at) and all(b - a >= .5 for a, b in zip(at, at[1:]))
    assert at[0] >= shots.scan_time(150, 1000, 4, 4) - .01 and "A &amp; a" in says and "A &" not in out
    assert says.count("gone ") == 2 and says.index("A &amp; a") < says.index("B<")  # one caption at a time, the last stays
    # each landing presses the cards already there: 3 cards = 2 + 1 + 0 presses
    assert shots.stack(["a", "b", "c"], 1).count("press ") == 3
    assert shots.underline("No key here", "zebra", 1) == "No key here"
    assert not re.search(r"(?<![-\w])(?:width|height|top|left)\s*:[^;}]*;?[^{}]*\}\s*to", shots.CSS)


def test_render_and_frames():
    if os.environ.get("KL_RENDER") != "1":
        print("  (render skipped: set KL_RENDER=1)")
        return
    with tempfile.TemporaryDirectory() as d:
        for tpl, data in (("offer", OFFER), ("explainer", EXPL), ("product", PROD)):
            proj, mp4 = pathlib.Path(d) / tpl, pathlib.Path(d) / f"{tpl}.mp4"
            hfvideo.build(tpl, data, proj)
            hfvideo.render(proj, mp4)
            assert hfvideo.check(mp4) == [], (tpl, hfvideo.check(mp4))


if __name__ == "__main__":
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("ok", t.__name__)
    print(f"{len(tests)} hfvideo tests passed")
