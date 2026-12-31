#!/usr/bin/env python3
"""Paid video orders that got stuck, failed after a change or must be deleted (check round of 25 Dec 2026).
Run: python3 08-microapps/map-story/tests/test_orders.py"""
import os
import sys
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "service"), HERE]
import orders  # noqa: E402
import worker  # noqa: E402
from test_service import FakeBlobs  # noqa: E402

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=timezone.utc)


def ago(**kw):
    return orders.iso(NOW - timedelta(**kw))


class Queue(unittest.TestCase):
    def test_an_order_whose_run_was_killed_is_taken_up_again(self):
        blobs = FakeBlobs({
            "order:pay_LOST": {"state": "rendering", "at": 1, "worker_at": ago(hours=3)},
            "order:pay_CHANGE": {"state": "drafting", "at": 2, "worker_at": ago(hours=3), "ready_at": ago(days=1), "change": "shorter"},
            "order:pay_BUSY": {"state": "rendering", "at": 3, "worker_at": ago(minutes=20)},
            "order:pay_DONE": {"state": "ready", "at": 4},
        })
        self.assertEqual([(k, o["state"]) for k, o, _ in orders.queue(blobs, NOW)], [("order:pay_LOST", "queued"), ("order:pay_CHANGE", "revise")])

    def test_no_model_key_touches_no_order(self):
        blobs = FakeBlobs({"order:pay_A": {"state": "queued", "at": 1, "brief": {}}})
        self.assertEqual(worker.main(["--no-skill"], env={"NETLIFY_AUTH_TOKEN": "x", "NETLIFY_SITE_ID": "y"}, blobs=blobs), 1)
        self.assertNotIn("attempts", blobs.get("order:pay_A")[0])


class FactCheck(unittest.TestCase):
    def test_the_checker_sees_the_change_the_customer_asked_for(self):
        seen = []

        def post(_url, _headers, payload):
            seen.append(payload["messages"][1]["content"])
            return {"choices": [{"message": {"content": '{"problems": []}'}}]}
        worker.fact_check(worker.brief_block({"topic": "Godavari"}, "Use 1,465 km", {}), {"scenes": []}, {"GROQ_API_KEY": "k"}, post, "none")
        self.assertIn("Use 1,465 km", seen[0])


class Cleanup(unittest.TestCase):
    def test_a_failed_change_is_deleted_after_30_days_too(self):
        blobs = FakeBlobs({
            "order:pay_OLD": {"state": "needs_help", "at": 1, "brief": {"topic": "x"}, "video_key": "video:pay_OLD", "expires_at": ago(days=1)},
            "order:pay_NEVER": {"state": "needs_help", "at": 1, "brief": {"topic": "still owed"}},
        })
        orders.cleanup(blobs, NOW, log=lambda *_: None)
        old, never = blobs.get("order:pay_OLD")[0], blobs.get("order:pay_NEVER")[0]
        self.assertEqual(old["state"], "expired")
        self.assertNotIn("brief", old)
        self.assertEqual(never["state"], "needs_help", "a video we still owe keeps its brief")


if __name__ == "__main__":
    unittest.main()
