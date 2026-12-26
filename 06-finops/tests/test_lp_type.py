import os
import sys
import re

# Ensure we import the file under test from the correct directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

def extract_px_sizes(content):
    """Extract all px values from font-size and font shorthand in the CSS."""
    sizes = set()
    # Match font-size: Xpx or font: Y Z Xpx/...
    # Handles 'font: 400 16px/1.5 var(--f-body)' and 'font-size: 16px'
    pattern = r'font[-]?size:\s*([\d.]+)px'
    matches = re.findall(pattern, content)
    for m in matches:
        sizes.add(float(m))
    # Match font: weight size/line family
    font_pattern = r'font:\s*\d+\s+([\d.]+)px'
    font_matches = re.findall(font_pattern, content)
    for m in font_matches:
        sizes.add(float(m))
    return sizes

def test_lp_css_sizes():
    """Test that all px sizes in lp.css are from the allowed set."""
    # Read the CSS file
    css_path = os.path.join(os.path.dirname(__file__), '..', 'design', 'lp.css')
    with open(css_path, 'r', encoding='utf-8') as f:
        content = f.read()

    allowed_sizes = {12, 13, 14, 16, 18, 20, 24, 30, 36, 48}
    sizes = extract_px_sizes(content)

    # Check that every found size is in the allowed set
    for size in sizes:
        if size not in allowed_sizes:
            raise AssertionError(f"Found disallowed font size: {size}px")

    # Check that 48px only appears in h1 (big headline)
    # We check if h1 has clamp(30px,8vw,48px) which contains 48
    if 48 in sizes:
        # Verify 48 is only in h1
        h1_section = content[content.find('h1'):content.find('h1') + 200]
        if 'clamp(30px,8vw,48px)' not in h1_section:
            raise AssertionError("48px found but not in h1")

if __name__ == '__main__':
    test_lp_css_sizes()
    print("All tests passed.")
