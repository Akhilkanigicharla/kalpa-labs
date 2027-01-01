import unittest
import os
import sys

class TestButtonFont(unittest.TestCase):
    def setUp(self):
        self.file_path = os.path.join(os.path.dirname(__file__), "index.src.html")
        with open(self.file_path, "r", encoding="utf-8") as f:
            self.content = f.read()

    def test_font_inherit_rule_exists(self):
        rule = "button,input,select,textarea{font-family:inherit}"
        self.assertIn(rule, self.content, f"Rule '{rule}' not found in style block")

    def test_font_inherit_rule_position(self):
        rule = "button,input,select,textarea{font-family:inherit}"
        inherit_pos = self.content.find(rule)
        self.assertNotEqual(inherit_pos, -1, "Inherit rule not found")

        # Find the first rule that sets a button's own font.
        # We must skip the inherit rule itself.
        first_button_font_pos = len(self.content)
        
        search_pos = 0
        while True:
            btn_pos = self.content.find("button", search_pos)
            if btn_pos == -1:
                break
            
            # Skip the inherit rule if we found it
            if self.content.startswith(rule, btn_pos):
                search_pos = btn_pos + 1
                continue
            
            end_brace = self.content.find("}", btn_pos)
            if end_brace == -1:
                break
                
            rule_content = self.content[btn_pos:end_brace]
            if "font" in rule_content:
                first_button_font_pos = btn_pos
                break
            
            search_pos = btn_pos + 1

        self.assertLess(inherit_pos, first_button_font_pos, 
                        "The inherit rule must appear before any specific button font rules")

if __name__ == "__main__":
    unittest.main()
