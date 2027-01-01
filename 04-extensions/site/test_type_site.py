import os
import sys
import re
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class TestTypeSite(unittest.TestCase):
    """
    Validates that all font sizes in site.css are within the allowed set.
    Allowed sizes: 12, 13, 14, 16, 18, 20, 24, 30, 36, 48.
    """
    ALLOWED_SIZES = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}

    def test_font_sizes(self):
        """
        Collects every px size in font-size and in the font shorthand of site.css
        and fails on any that is not one of the allowed sizes.
        """
        css_path = os.path.join(os.path.dirname(__file__), "site.css")
        with open(css_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Find all font-size and font properties
        # This matches the property name and the value until a semicolon or closing brace
        property_pattern = re.compile(r"(font-size|font)\s*:\s*([^;}]*)")
        # Within the value, find all numbers followed by 'px'
        size_pattern = re.compile(r"(\d+)px")

        found_sizes = []
        for prop, value in property_pattern.findall(content):
            for size in size_pattern.findall(value):
                found_sizes.append(int(size))

        invalid_sizes = set(found_sizes) - self.ALLOWED_SIZES

        if invalid_sizes:
            error_msg = (
                f"Found invalid font sizes in site.css: {sorted(invalid_sizes)}. "
                f"Allowed sizes are: {sorted(self.ALLOWED_SIZES)}."
            )
            self.fail(error_msg)

if __name__ == "__main__":
    unittest.main()
