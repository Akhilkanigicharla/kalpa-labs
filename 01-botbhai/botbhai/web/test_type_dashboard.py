import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HTML_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dashboard.html")

ALLOWED_SIZES = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}


def style_block(html):
    start = html.find("<style>")
    end = html.find("</style>", start)
    return html[start + len("<style>"):end]


def font_sizes(css):
    sizes = []
    patterns = (
        r"font-size\s*:\s*([0-9]+(?:\.[0-9]+)?)px",
        r"\bfont\s*:\s*[^;]*?\b([0-9]+(?:\.[0-9]+)?)px",
    )
    for pattern in patterns:
        for match in re.finditer(pattern, css):
            sizes.append(float(match.group(1)))
    return sizes


class DashboardTypeScaleTest(unittest.TestCase):
    def test_style_block_uses_only_allowed_font_sizes(self):
        with open(HTML_PATH, encoding="utf-8") as handle:
            html = handle.read()
        self.assertIn("<style>", html, "dashboard.html has no style block")
        css = style_block(html)
        sizes = font_sizes(css)
        self.assertGreater(len(sizes), 0, "expected font sizes in the style block")
        off_scale = [size for size in sizes if size not in ALLOWED_SIZES]
        self.assertEqual(
            off_scale,
            [],
            "font sizes outside the scale in the style block: %s"
            % sorted({size for size in off_scale}),
        )


if __name__ == "__main__":
    unittest.main()
