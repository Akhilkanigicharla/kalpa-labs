import os
import sys
import re
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class TestInboxType(unittest.TestCase):
    def setUp(self):
        self.file_path = os.path.join(os.path.dirname(__file__), "inbox.html")
        with open(self.file_path, "r", encoding="utf-8") as f:
            self.content = f.read()

    def test_font_sizes_in_style_block(self):
        style_match = re.search(r'<style>(.*?)</style>', self.content, re.DOTALL)
        self.assertIsNotNone(style_match, "Style block not found")
        style_content = style_match.group(1)

        # Find all font-size or font declarations
        declarations = re.findall(r'(font(?:-size)?)\s*:\s*([^;}]*)', style_content)
        
        found_sizes = []
        for prop, value in declarations:
            # Extract all px values from the property value
            sizes = re.findall(r'(\d+(?:\.\d+)?)px', value)
            found_sizes.extend(sizes)

        allowed_sizes = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}
        invalid_sizes = [s for s in found_sizes if float(s) not in allowed_sizes]

        if invalid_sizes:
            self.fail(f"Found invalid font sizes in style block: {invalid_sizes}")

    def test_specific_updates(self):
        style_match = re.search(r'<style>(.*?)</style>', self.content, re.DOTALL)
        style_content = style_match.group(1)
        
        forbidden = ['10.5px', '11px', '11.5px', '12.5px', '13.5px', '14.5px', '15px', '19px']
        for size in forbidden:
            self.assertNotIn(size, style_content, f"Old size {size} still present")

if __name__ == "__main__":
    unittest.main()
