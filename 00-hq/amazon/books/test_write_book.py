"""Tests for the code-side checks in write_book.py (no model calls). Run: python3 00-hq/amazon/books/test_write_book.py"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import write_book as W

FACTS = [{"id": "S1", "claim": "Practice testing had an effect size of 0.74 across 242 studies."}]


class T(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(W.code_check("Testing works well, with an effect of 0.74 [S1].", FACTS), [])

    def test_unknown_id(self):
        self.assertTrue(any("unknown source" in p for p in W.code_check("Claim [S9].", FACTS)))

    def test_uncited_number(self):
        self.assertTrue(any("0.91" in p for p in W.code_check("The effect was 0.91 [S1].", FACTS)))

    def test_example_numbers_allowed(self):
        self.assertEqual(W.code_check("Worked example: Priya studies 45.5% of 1,200 cards.", FACTS), [])

    def test_banned(self):
        self.assertTrue(any("guarantee" in p for p in W.code_check("We guarantee a pass.", FACTS)))


if __name__ == "__main__":
    unittest.main()
