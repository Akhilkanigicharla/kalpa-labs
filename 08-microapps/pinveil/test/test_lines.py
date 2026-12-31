import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
CSS_PATH = os.path.join(HERE, "..", "styles.css")


class TestFineLines(unittest.TestCase):
    def test_fine_rule_max_width_and_text_wrap(self):
        with open(CSS_PATH, "r", encoding="utf-8") as fh:
            css = fh.read()

        match = re.search(r"\.fine\{[^}]*\}", css)
        self.assertIsNotNone(match, ".fine rule not found in styles.css")
        rule = match.group(0)

        mw = re.search(r"max-width:\s*(\d+)ch", rule)
        self.assertIsNotNone(mw, "max-width in ch not found in .fine rule")
        self.assertLessEqual(int(mw.group(1)), 66, "max-width in ch is over 66")

        self.assertIn("text-wrap:pretty", rule, "text-wrap:pretty missing from .fine rule")


if __name__ == "__main__":
    unittest.main()
