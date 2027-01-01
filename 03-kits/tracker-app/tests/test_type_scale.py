import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

CSS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web", "app.css")
ALLOWED_SIZES = {12, 13, 14, 16, 18, 20, 24, 30, 36}


def font_sizes(css):
    sizes = []
    # Match font-size: 16px;
    for match in re.finditer(r"font-size\s*:\s*(\d+)px", css):
        sizes.append(int(match.group(1)))
    # Match font: 400 16px/1.5 var(--f-body);
    for match in re.finditer(r"font\s*:\s*[^;]*?(\d+)px", css):
        sizes.append(int(match.group(1)))
    return sizes


class TestTypeScale(unittest.TestCase):
    def test_css_file_exists(self):
        self.assertTrue(os.path.exists(CSS_PATH), f"missing stylesheet: {CSS_PATH}")

    def test_only_allowed_type_scale_sizes(self):
        with open(CSS_PATH, encoding="utf-8") as handle:
            css = handle.read()
        sizes = font_sizes(css)
        bad = sorted({size for size in sizes if size not in ALLOWED_SIZES})
        self.assertEqual(
            bad,
            [],
            f"font sizes outside the type scale: {bad}; found: {sorted(set(sizes))}",
        )


if __name__ == "__main__":
    unittest.main()
