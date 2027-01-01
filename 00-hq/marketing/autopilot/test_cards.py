#!/usr/bin/env python3
"""The one approval card end to end (digest.py through autopilot.py), on the fake Telegram of test_autopilot.py.
Kept apart because test_autopilot.py may only shrink (file_size_check). python3 00-hq/marketing/autopilot/test_cards.py"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import test_autopilot as T  # noqa: E402

ap = T.ap


class Cards(T.Approvals):
    def test_a_tap_on_words_that_changed_after_the_card_does_not_count(self):
        ap.ask_cards()
        qf, q, it = next((qf, q, it) for qf, q, it in ap.waiting_items() if it["status"] == "waiting")
        it["text"] = "Edited after the card went out"
        ap.save(qf, q)
        rep = self.tap(f"ap:y:{it['id']}")
        self.assertEqual(rep["approved"], [])
        now = {i["id"]: i for i in self.items()}[it["id"]]
        self.assertEqual(now["status"], "draft", "back to draft, so the next plan run sends a new card")
        before = len([1 for m, u, kw in self.fake.calls if u.endswith("sendMessage")])
        ap.ask_cards()
        cards = [kw["body"]["text"] for m, u, kw in self.fake.calls if u.endswith("sendMessage")][before:]
        self.assertTrue(any("Edited after the card went out" in c for c in cards))
        self.tap(f"ap:y:{it['id']}")
        self.assertEqual({i["id"]: i for i in self.items()}[it["id"]]["status"], "approved")

    def test_a_post_with_a_picture_sends_the_picture_numbered_under_the_card(self):
        qf, q, it = next(iter(ap.waiting_items()))
        it["image"] = "00-hq/marketing/autopilot/media/x.png"
        ap.save(qf, q)
        ap.ask_cards()
        photos = [kw["body"] for m, u, kw in self.fake.calls if u.endswith("sendPhoto")]
        self.assertEqual(len(photos), 1)
        self.assertTrue(photos[0]["photo"].endswith("media/x.png"))
        self.assertRegex(photos[0]["caption"], r"^Picture for post \d$")


    def test_an_old_untapped_card_is_renewed_and_only_the_new_card_counts(self):
        import os
        ap.ask_cards()
        it = next(i for i in self.items() if i["status"] == "waiting")
        old_card = it["card"]
        os.environ["KL_NOW"] = "2026-12-13T21:30:00+00:00"  # 20.5 h after the card, the post still due next morning
        ap.ask_cards()
        now = {i["id"]: i for i in self.items()}[it["id"]]
        self.assertNotEqual(now["card"], old_card, "a fresh card went out")
        self.fake.updates.append({"update_id": 900, "callback_query": {"id": "cq", "from": {"id": int(T.BOSS)}, "data": f"ap:y:{it['id']}",
                                  "message": {"message_id": old_card, "chat": {"id": int(T.BOSS)}}}})
        ap.poll()
        self.assertEqual({i["id"]: i for i in self.items()}[it["id"]]["status"], "waiting", "a tap on the old card changes nothing")
        self.tap(f"ap:y:{it['id']}")
        self.assertEqual({i["id"]: i for i in self.items()}[it["id"]]["status"], "approved")

for _name in [n for n in dir(T.Approvals) if n.startswith("test_") and n not in vars(Cards)]:
    setattr(Cards, _name, None)  # inherited tests already run in test_autopilot.py

if __name__ == "__main__":
    unittest.main()
