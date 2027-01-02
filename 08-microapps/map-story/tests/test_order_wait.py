"""b8 Map Story: a paid order waits when the free models have used up their day, instead of using its tries, and a person
is told once it is 18 hours old without a video (so the 24-hour promise can still be kept). No network.
Run: python3 08-microapps/map-story/tests/test_order_wait.py
"""
import os
import sys
import unittest
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_service import BRIEF, ENV, NOW, FakeBlobs, FakeModels, fake_render, worker  # noqa: E402
from orders import due_soon, ms, out_of_models  # noqa: E402

USED_UP = "no free model answered (openai/gpt-oss-120b: HTTP 429; @cf/openai/gpt-oss-120b: HTTP 429)"


def out_of_day(*a, **k):
    raise worker.Retry(USED_UP)


def one_down(*a, **k):
    raise worker.Retry("no free model answered (openai/gpt-oss-120b: HTTP 429; @cf/openai/gpt-oss-120b: HTTP 500)")


class OrderWaits(unittest.TestCase):
    def run_one(self, order, draft_fn, now=NOW):
        b = FakeBlobs({"order:pay_W1": order})
        m = FakeModels([])
        key, o, etag = "order:pay_W1", *b.get("order:pay_W1")
        state = worker.process(key, o, etag, b, ENV, None, m, now=now, log=lambda *a: None, render_fn=fake_render, draft_fn=draft_fn)
        return state, b.get("order:pay_W1")[0], m.sent

    def test_reads_the_reason(self):
        self.assertTrue(out_of_models("Retry: " + USED_UP))
        self.assertFalse(out_of_models("Retry: no free model answered (a: HTTP 429; b: HTTP 500)"))
        self.assertFalse(out_of_models("Retry: render failed: test"))
        self.assertFalse(out_of_models("Retry: no free model answered (no keys)"))

    def test_used_up_day_is_not_a_try(self):
        paid = ms(NOW - timedelta(hours=2))
        state, o, sent = self.run_one({"brief": BRIEF, "state": "queued", "at": paid, "attempts": 2}, out_of_day)
        self.assertEqual(state, "queued")
        self.assertEqual(o["attempts"], 2)        # still two tries left for real failures
        self.assertEqual(sent, [])                # nobody woken at night for a limit that resets at 00:00 UTC

    def test_other_failures_still_count_and_hand_over(self):
        paid = ms(NOW - timedelta(hours=2))
        state, o, sent = self.run_one({"brief": BRIEF, "state": "queued", "at": paid, "attempts": 2}, one_down)
        self.assertEqual(state, "needs_help")
        self.assertEqual(len(sent), 1)

    def test_eighteen_hours_without_a_video_tells_a_person(self):
        paid = ms(NOW - timedelta(hours=19))
        self.assertTrue(due_soon({"at": paid}, NOW))
        self.assertFalse(due_soon({"at": paid, "ready_at": "2026-12-19T09:00:00Z"}, NOW))   # a change to a delivered video
        state, o, sent = self.run_one({"brief": BRIEF, "state": "queued", "at": paid, "attempts": 0}, out_of_day)
        self.assertEqual(state, "needs_help")
        self.assertIn("needs a person", sent[0])


if __name__ == "__main__":
    unittest.main(verbosity=1)
