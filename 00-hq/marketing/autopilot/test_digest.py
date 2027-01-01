#!/usr/bin/env python3
"""Tests for digest.py: one approval card for several posts. python3 00-hq/marketing/autopilot/test_digest.py"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import digest  # noqa: E402

ITEMS = [{"id": f"2026122{d}-tg-{s}", "due": f"2026-12-2{d}T{h}:00:00+00:00", "text": f"Post {d}{s}"}
         for d, s, h in (("6", "study", "03"), ("6", "evening", "14"), ("7", "study", "03"))]
BLOCK = lambda it: f"When: {it['due']}\nWhere: Telegram\n────────\n{it['text']}\n────────"  # noqa: E731


class Digest(unittest.TestCase):
    def test_one_card_holds_every_post_with_one_row_each_and_a_row_per_day(self):
        out = digest.cards(ITEMS, BLOCK)
        self.assertEqual(len(out), 1)
        text, kb, posts = out[0]
        self.assertTrue(all(it["text"] in text for it in ITEMS) and "Nothing goes out unless you tap" in text)
        self.assertEqual([n for n, _ in posts], [1, 2, 3])
        datas = [b["callback_data"] for row in kb["inline_keyboard"] for b in row]
        for d in ("ap:y:20261226-tg-study", "ap:r:20261227-tg-study", "ap:Y:20261226", "ap:N:20261227"):
            self.assertIn(d, datas)
        self.assertEqual(len(kb["inline_keyboard"]), 3 + 2)

    def test_every_post_is_shown_whole_even_when_it_needs_more_messages(self):
        many = [{"id": f"20261226-tg-p{i}", "due": "2026-12-26T03:00:00+00:00", "text": f"start{i} " + "x" * 1500 + f" end{i}"} for i in range(6)]
        out = digest.cards(many, BLOCK)
        self.assertGreater(len(out), 1)
        self.assertTrue(all(len(t) <= digest.LIMIT for t, _, _ in out))
        alltext = "".join(t for t, _, _ in out)
        for it in many:
            self.assertIn(it["text"], alltext)
        self.assertNotIn("…", alltext)
        self.assertEqual(sum(len(p) for _, _, p in out), 6)

    def test_a_post_longer_than_one_message_keeps_every_word(self):
        words = "\n".join(f"line {i} " + "y" * 90 for i in range(80))  # about 8,000 characters
        out = digest.cards([{"id": "20261226-tg-long", "due": "2026-12-26T03:00:00+00:00", "text": words}], BLOCK)
        self.assertGreater(len(out), 1)
        self.assertTrue(all(len(t) <= digest.LIMIT for t, _, _ in out))
        self.assertIsNone(out[0][1])  # the start has no buttons; the last part carries them
        self.assertIsNotNone(out[-1][1])
        joined = "".join(t.replace(digest.HEAD, "").replace("\n(continued below)", "\n") for t, _, _ in out)
        for i in range(80):
            self.assertIn(f"line {i} " + "y" * 90, joined)

    def test_a_tap_counts_only_for_the_words_on_the_card(self):
        it = dict(ITEMS[0], card_fp=digest.fingerprint(ITEMS[0]))
        self.assertEqual(digest.decide(it, "approved"), "approved")
        it["text"] = "Changed after the card went out"
        self.assertEqual(digest.decide(it, "approved"), "draft")
        self.assertEqual(digest.decide(it, "skipped"), "skipped")
        it2 = dict(ITEMS[1], card_fp=digest.fingerprint(ITEMS[1]), image="m.png")
        self.assertEqual(digest.decide(it2, "approved"), "draft", "a new picture also needs a new card")

    def test_a_tap_removes_only_that_post_and_a_day_tap_removes_the_day(self):
        _, kb, _ = digest.cards(ITEMS, BLOCK)[0]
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
        _, kb, _ = digest.cards(ITEMS[:1], BLOCK)[0]
        after = digest.after_tap(kb, "ap:n:20261226-tg-study", "Skipped")
        self.assertEqual([[b["text"] for b in r] for r in after["inline_keyboard"]], [["☑ Skipped"]])


if __name__ == "__main__":
    unittest.main()
