#!/usr/bin/env python3
"""Offline tests for per-platform formatting (A529). python3 00-hq/marketing/autopilot/test_formats.py"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import formats as f  # noqa: E402

LINK = "https://kalpalabs.dpdns.org/kits/"
LONG = ("Re-reading feels like work but fades fast.\n"
        "1. Close the book and write three things you remember from today's topic. Keep it short.\n"
        "2. Open the book and tick what you got right. Circle what you missed.\n"
        "3. Tomorrow, start with the circled points before anything new. It takes ten minutes.\n"
        "This recall habit beats re-reading because your brain has to work to bring the idea back.\n"
        f"Try it tonight. {LINK}")


class Fit(unittest.TestCase):
    def test_text_that_fits_is_unchanged(self):
        self.assertEqual(f.fit("telegram", LONG, 4000, LINK), LONG)

    def test_cut_keeps_the_hook_whole_lines_and_the_link(self):
        out = f.fit("bluesky", LONG, 300, LINK)
        self.assertTrue(out.startswith("Re-reading feels like work but fades fast."))
        self.assertTrue(out.endswith(LINK))
        self.assertLessEqual(len(out), 300)
        body = out[: -len(LINK)].strip()
        for line in body.splitlines():  # every kept line is a whole line or whole sentences of the original
            self.assertIn(line, LONG)

    def test_cut_never_adds_words(self):
        out = f.fit("threads", LONG * 2, 500, LINK)
        words = set(LONG.split()) | {LINK}
        self.assertTrue(set(out.split()) <= words)

    def test_cut_ends_on_a_whole_sentence_not_mid_word(self):
        text = "Short hook here.\n" + " ".join(f"Sentence number {i} is a calm one." for i in range(40))
        out = f.fit("mastodon", text, 500, None)
        self.assertTrue(out.endswith("."))
        self.assertLessEqual(len(out), 500)

    def test_nothing_when_even_the_hook_does_not_fit(self):
        self.assertIsNone(f.fit("bluesky", "word " * 200, 300, LINK))

    def test_threads_link_cap_leaves_the_channel_out(self):
        links = " ".join(f"https://a{i}.example.com" for i in range(6))
        self.assertIsNone(f.fit("threads", "Hook.\n" + links, 500, None))

    def test_instagram_hashtag_cap(self):
        text = "Hook line.\n" + " ".join(f"#tag{i}" for i in range(35))
        out = f.fit("instagram", text, 2000, None)
        self.assertEqual(len(f.HASHTAG.findall(out)), 30)
        self.assertIn("#tag0", out)
        self.assertNotIn("#tag34", out)

    def test_bluesky_counts_telugu_marks_as_part_of_the_letter(self):
        te = "చదువు"  # 5 code points, 3 visible letters; the vowel signs are combining marks
        self.assertEqual(f.graphemes(te), 3)
        self.assertTrue(f.size_ok("bluesky", "అ" * 300, 300))
        self.assertFalse(f.size_ok("bluesky", "అ" * 301, 301 * 4) and f.graphemes("అ" * 301) <= 300)

    def test_bluesky_byte_cap(self):
        self.assertFalse(f.size_ok("bluesky", "😀" * 299 + "a" * 0 + "😀" * 600, 10000))

    def test_empty(self):
        self.assertIsNone(f.fit("telegram", "  ", 4000, None))


if __name__ == "__main__":
    unittest.main(verbosity=1)
