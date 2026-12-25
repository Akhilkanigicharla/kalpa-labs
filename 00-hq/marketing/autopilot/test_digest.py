#!/usr/bin/env python3
"""Tests for digest.py: one approval card for several posts. python3 00-hq/marketing/autopilot/test_digest.py"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import digest  # noqa: E402

ITEMS = [{"id": f"2026122{d}-tg-{s}", "due": f"2026-12-2{d}T{h}:00:00+00:00", "text": f"Post {d}{s}"}
         for d, s, h in (("6", "study", "03"), ("6", "evening", "14"), ("7", "study", "03"))]
ABOUT = lambda it: f"When: {it['due']}\nWhere: Telegram"  # noqa: E731


class Digest(unittest.TestCase):
    def test_one_card_holds_every_post_with_one_row_each_and_a_row_per_day(self):
        out = digest.cards(ITEMS, ABOUT)
        self.assertEqual(len(out), 1)
        text, kb = out[0]
        self.assertTrue(all(it["text"] in text for it in ITEMS) and "Nothing goes out unless you tap" in text)
        datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
        self.assertIn("ap:y:20261226-tg-study", datas)
        self.assertIn("ap:r:20261227-tg-study", datas)
        self.assertIn("ap:Y:20261226", datas)
        self.assertIn("ap:N:20261227", datas)
        self.assertEqual(len(kb["inline_keyboard"]), 3 + 2)

    def test_long_posts_split_across_cards_under_telegram_limit(self):
        many = [{"id": f"20261226-tg-p{i}", "due": "2026-12-26T03:00:00+00:00", "text": "x" * 1200} for i in range(8)]
        out = digest.cards(many, ABOUT)
        self.assertGreater(len(out), 1)
        self.assertTrue(all(len(t) <= digest.LIMIT for t, _ in out))
        self.assertEqual(sum(sum(1 for r in kb["inline_keyboard"] if r[0]["callback_data"].startswith("ap:y:")) for _, kb in out), 8)

    def test_a_tap_removes_only_that_post_and_a_day_tap_removes_the_day(self):
        _, kb = digest.cards(ITEMS, ABOUT)[0]
        after = digest.after_tap(kb, "ap:y:20261226-tg-study", "Approved")
        datas = [b["callback_data"] for row in after["inline_keyboard"] for b in row]
        self.assertNotIn("ap:y:20261226-tg-study", datas)
        self.assertIn("ap:y:20261226-tg-evening", datas)
        self.assertEqual(after["inline_keyboard"][-1][0]["text"], "☑ Approved")
        after2 = digest.after_tap(after, "ap:Y:20261226", "1 approved")
        datas2 = [b["callback_data"] for row in after2["inline_keyboard"] for b in row]
        self.assertFalse(any(d.endswith(("20261226-tg-evening", ":20261226")) for d in datas2))
        self.assertIn("ap:y:20261227-tg-study", datas2)
        self.assertEqual(sum(1 for row in after2["inline_keyboard"] if row[0]["callback_data"] == "x:x:x"), 1)

    def test_a_one_post_card_ends_as_a_single_status_row(self):
        _, kb = digest.cards(ITEMS[:1], ABOUT)[0]
        after = digest.after_tap(kb, "ap:n:20261226-tg-study", "Skipped")
        self.assertEqual([[b["text"] for b in r] for r in after["inline_keyboard"]], [["☑ Skipped"]])


if __name__ == "__main__":
    unittest.main()
