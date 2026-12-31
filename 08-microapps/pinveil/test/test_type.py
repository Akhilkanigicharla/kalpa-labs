import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CSS_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "styles.css")

ALLOWED = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}
BANNED = {9, 11, 21, 32, 60}

FONT_DECL = re.compile(r"(font-size|font)\s*:\s*([^;]*)")
PX = re.compile(r"(\d+)px")
HEADLINE = re.compile(r"(^|\s)h1($|\s)")


def iter_rules(text):
    for chunk in text.split("}"):
        if "{" not in chunk:
            continue
        selector, body = chunk.split("{", 1)
        yield selector.strip(), body


def font_sizes(text):
    out = []
    for selector, body in iter_rules(text):
        for prop, value in FONT_DECL.findall(body):
            for size in PX.findall(value):
                out.append((selector, prop, value.strip(), int(size)))
    return out


class TestTypeScale(unittest.TestCase):
    def test_css_file_exists(self):
        self.assertTrue(os.path.exists(CSS_PATH), f"missing styles.css: {CSS_PATH}")

    def test_all_font_sizes_on_scale(self):
        text = open(CSS_PATH, encoding="utf-8").read()
        bad = [(s, p, v, n) for (s, p, v, n) in font_sizes(text) if n not in ALLOWED]
        self.assertEqual(
            bad,
            [],
            "font sizes outside the scale 12 13 14 16 18 20 24 30 36 48: "
            + ", ".join(f"{s} {p}: {v} -> {n}px" for s, p, v, n in bad),
        )

    def test_48px_only_for_big_headline(self):
        text = open(CSS_PATH, encoding="utf-8").read()
        offenders = [
            (s, p, v) for (s, p, v, n) in font_sizes(text) if n == 48 and not HEADLINE.search(s)
        ]
        self.assertEqual(
            offenders,
            [],
            "48px is only for a big headline: " + ", ".join(f"{s} {p}: {v}" for s, p, v in offenders),
        )

    def test_no_old_off_scale_sizes(self):
        text = open(CSS_PATH, encoding="utf-8").read()
        found = {}
        for s, p, v, n in font_sizes(text):
            if n in BANNED:
                found.setdefault(n, []).append(f"{s} {p}: {v}")
        self.assertEqual(
            found,
            {},
            "old off-scale sizes still present: " + ", ".join(f"{n}px -> {vs}" for n, vs in found.items()),
        )


if __name__ == "__main__":
    unittest.main()
