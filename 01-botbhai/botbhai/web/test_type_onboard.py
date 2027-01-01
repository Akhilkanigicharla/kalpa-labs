import os
import sys
import re
import unittest

class TestTypeOnboard(unittest.TestCase):
    def test_sizes_in_style(self):
        # Read the HTML file
        path = os.path.join(os.path.dirname(__file__), 'onboard.html')
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Find the style block
        style_match = re.search(r'<style>(.*?)</style>', content, re.DOTALL)
        self.assertIsNotNone(style_match, "Style block not found")
        style_block = style_match.group(1)
        
        # Regex to find font-size and font shorthand
        # Matches: font-size: 12px; or font: 600 12px ...;
        size_pattern = re.compile(r'(?:font-size|font):\s*[^;]*?(\d+(?:\.\d+)?)\s*px')
        
        sizes = size_pattern.findall(style_block)
        
        # Valid sizes from the task
        valid_sizes = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}
        
        for size_str in sizes:
            size = float(size_str)
            if size not in valid_sizes:
                self.fail(f"Found invalid font size {size} in style block. Valid sizes: {sorted(valid_sizes)}")

if __name__ == '__main__':
    unittest.main()
