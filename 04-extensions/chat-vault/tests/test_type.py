import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
UI_CSS = os.path.normpath(os.path.join(HERE, "..", "assets", "ui.css"))

ALLOWED = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}


def _sizes(text):
    out = []
    for m in re.finditer(r"font-size\s*:\s*([0-9.]+)px", text):
        out.append((m.group(1), "font-size"))
    for m in re.finditer(r"font\s*:\s*([^;{}]+)", text):
        decl = m.group(1)
        for s in re.finditer(r"([0-9.]+)px", decl):
            out.append((s.group(1), "font"))
    return out


class TypeScaleTest(unittest.TestCase):
    def test_file_exists(self):
        self.assertTrue(os.path.isfile(UI_CSS), UI_CSS)

    def test_only_allowed_sizes(self):
        with open(UI_CSS, encoding="utf-8") as fh:
            text = fh.read()
        bad = []
        for val, kind in _sizes(text):
            try:
                num = float(val)
            except ValueError:
                continue
            if num not in ALLOWED:
                bad.append((val, kind))
        self.assertEqual(bad, [], "disallowed font sizes: %r" % (bad,))

    def test_nothing_under_twelve(self):
        with open(UI_CSS, encoding="utf-8") as fh:
            text = fh.read()
        small = [val for val, _ in _sizes(text) if float(val) < 12]
        self.assertEqual(small, [], "sizes under 12px: %r" % (small,))


if __name__ == "__main__":
    unittest.main()
