import os
import re
import unittest

CSS_PATH = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "styles.css"))

FORBIDDEN = ("6px", "16px", "28px", "32px")


def border_radius_values(text):
    return re.findall(r"border-radius\s*:\s*([^;}]+)", text)


class CornersTest(unittest.TestCase):
    def test_no_forbidden_corner_values(self):
        with open(CSS_PATH, encoding="utf-8") as f:
            css = f.read()
        values = border_radius_values(css)
        self.assertTrue(values, "no border-radius declarations found in styles.css")
        for value in values:
            for token in FORBIDDEN:
                self.assertNotRegex(
                    value,
                    r"\b" + re.escape(token) + r"\b",
                    f"border-radius {value!r} still uses {token}",
                )


if __name__ == "__main__":
    unittest.main()
