import unittest
import os
import sys
import re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class TestLineLength(unittest.TestCase):
    def test_css_rules(self):
        # Path relative to repo root as the test is run from root
        css_path = os.path.join("04-extensions", "src", "entrypoints", "options", "options.css")
        with open(css_path, "r", encoding="utf-8") as f:
            css = f.read()

        # Rule 1: main p, main li, main .hint { max-width: 68ch; text-wrap: pretty; }
        self.assertIn("main p", css)
        self.assertIn("main li", css)
        self.assertIn("main .hint", css)
        self.assertIn("text-wrap: pretty", css)
        
        mw_match = re.search(r"max-width:\s*(\d+)ch", css)
        self.assertTrue(mw_match, "max-width: Xch not found in CSS")
        mw_val = int(mw_match.group(1))
        self.assertTrue(60 <= mw_val <= 75, f"max-width {mw_val}ch is not between 60 and 75")

        # Rule 2: h1, h2, h3 { text-wrap: balance; }
        self.assertIn("h1", css)
        self.assertIn("h2", css)
        self.assertIn("h3", css)
        self.assertIn("text-wrap: balance", css)

        # Rule 3: .sess-list li, .sessions li, .pt-list li { max-width: none; }
        self.assertIn(".sess-list li", css)
        self.assertIn(".sessions li", css)
        self.assertIn(".pt-list li", css)
        self.assertIn("max-width: none", css)

if __name__ == "__main__":
    unittest.main()
