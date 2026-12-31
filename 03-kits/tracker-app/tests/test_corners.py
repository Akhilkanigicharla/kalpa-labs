import sys
import os
import re
import unittest
from pathlib import Path

class TestCorners(unittest.TestCase):
    def test_app_css_corners(self):
        css_path = Path(__file__).parent.parent / "web" / "app.css"
        text = css_path.read_text(encoding="utf-8")

        # Collect every border-radius value from app.css
        radii = re.findall(r'border-radius:\s*([^;}]+)', text)
        self.assertTrue(len(radii) > 0, "No border-radius declarations found in app.css")

        for r in radii:
            val = r.strip()
            # Fail if value is exactly 9px, 8px, 3px, or 2px
            if val in ('9px', '8px', '3px', '2px'):
                self.fail(f"Forbidden border-radius value found: {val}")
            # Fail if value contains 'calc'
            if 'calc' in val:
                self.fail(f"Forbidden calc in border-radius: {val}")

if __name__ == "__main__":
    unittest.main()
