"""Tests for kdp_lint.py (run: python3 00-hq/amazon/books/test_kdp_lint.py)."""
import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kdp_lint as K

GOOD = {"title": "Remember What You Study", "subtitle": "A Spaced Repetition System", "author": "Kalpa Labs",
        "keywords": ["spaced repetition study method"], "description": "x" * 300,
        "ai_disclosure": {"text": "yes", "images": "yes", "translations": "no"}, "prices": {"USD": 4.99}}


class T(unittest.TestCase):
    def test_good_listing(self):
        self.assertEqual(K.lint_listing(GOOD), [])

    def test_long_title(self):
        self.assertTrue(any("under 200" in p for p in K.lint_listing({**GOOD, "subtitle": "y" * 190})))

    def test_banned_and_long_keywords(self):
        bad = K.lint_listing({**GOOD, "keywords": ["free study guide", "z" * 51] + ["a"] * 6})
        self.assertTrue(any("max 7" in p for p in bad))
        self.assertTrue(any("over 50" in p for p in bad))
        self.assertTrue(any(": free" in p for p in bad))

    def test_word_inside_other_word_ok(self):
        self.assertEqual(K.lint_listing({**GOOD, "keywords": ["freedom from forgetting"]}), [])

    def test_description_contact(self):
        self.assertTrue(K.lint_listing({**GOOD, "description": "mail me at a@b.com " + "x" * 300}))

    def test_disclosure_required(self):
        self.assertTrue(K.lint_listing({**GOOD, "ai_disclosure": {"text": "yes"}}))

    def test_price_band_warn(self):
        self.assertTrue(K.lint_listing({**GOOD, "prices": {"USD": 1.99}})[0].startswith("WARN"))

    def test_manuscript(self):
        self.assertTrue(any("email" in p for p in K.lint_manuscript("contact x@y.com")))
        self.assertTrue(any("link" in p for p in K.lint_manuscript("see https://a.b\n# Sources\n")))
        self.assertFalse(any("link" in p for p in K.lint_manuscript("text [S1]\n# Sources\nhttps://a.b")))

    def test_weekly_cap_sunday_reset(self):
        sat, sun = dt.date(2026, 12, 26), dt.date(2026, 12, 27)
        led = [{"format": "ebook", "date": "2026-12-21"}, {"format": "ebook", "date": "2026-12-22"}]
        self.assertTrue(K.lint_ledger(led, "ebook", sat))
        self.assertEqual(K.lint_ledger(led, "ebook", sun), [])
        self.assertEqual(K.lint_ledger(led, "paperback", sat), [])


if __name__ == "__main__":
    unittest.main()
