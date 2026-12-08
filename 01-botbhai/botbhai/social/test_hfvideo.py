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
from social import hfvideo  # noqa: E402

SAMPLES = pathlib.Path(__file__).parent / "video-samples"
OFFER = json.loads((SAMPLES / "offer-salon.json").read_text(encoding="utf-8"))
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


def test_no_network_no_paid_api():
    # every asset is local: no http(s) URL, no GSAP/CDN script, no external font
    for tpl in ("offer", "explainer"):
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


def test_render_and_frames():
    if os.environ.get("KL_RENDER") != "1":
        print("  (render skipped: set KL_RENDER=1)")
        return
    with tempfile.TemporaryDirectory() as d:
        for tpl, data in (("offer", OFFER), ("explainer", EXPL)):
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
