import unittest
import re
import os
import sys

class TestTapSize(unittest.TestCase):
    def setUp(self):
        self.css_path = os.path.join(os.path.dirname(__file__), '../entrypoints/options/options.css')
        with open(self.css_path, 'r', encoding='utf-8') as f:
            self.css = f.read()

    def parse_css(self, css):
        rules = []
        i = 0
        while i < len(css):
            if css[i] == '{':
                start_brace = i
                count = 1
                i += 1
                while i < len(css) and count > 0:
                    if css[i] == '{': count += 1
                    elif css[i] == '}': count -= 1
                    i += 1
                
                selector = css[:start_brace].split('}')[-1].strip()
                content = css[start_brace+1:i-1].strip()
                
                if '{' in content:
                    rules.extend(self.parse_css(content))
                else:
                    rules.append((selector, content))
            else:
                i += 1
        return rules

    def test_tap_targets(self):
        rules = self.parse_css(self.css)
        
        plain_summary_found = False
        plain_summary_min_height = 0

        for selector, content in rules:
            # Target selectors
            is_target = any(s in selector for s in ['button', 'summary', '.btn', '.jump a'])
            
            # Extract height values
            min_h = re.search(r'min-height:\s*(\d+)px', content)
            h = re.search(r'height:\s*(\d+)px', content)
            
            if is_target:
                if min_h:
                    val = int(min_h.group(1))
                    if 1 <= val < 44:
                        self.fail(f"Selector '{selector}' has too small min-height: {val}px")
                if h:
                    val = int(h.group(1))
                    if 1 <= val < 44:
                        self.fail(f"Selector '{selector}' has too small height: {val}px")

            # Check for plain summary rule (details > summary or summary)
            if selector == 'summary' or selector == 'details > summary':
                plain_summary_found = True
                if min_h:
                    plain_summary_min_height = int(min_h.group(1))

        self.assertTrue(plain_summary_found, "No rule for plain summary found")
        self.assertGreaterEqual(plain_summary_min_height, 44, "Plain summary min-height must be 44px or more")

if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    unittest.main()
