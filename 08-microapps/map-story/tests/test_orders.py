#!/usr/bin/env python3
"""Paid video orders that got stuck, failed after a change or must be deleted (check round of 25 Dec 2026).
Run: python3 08-microapps/map-story/tests/test_orders.py"""
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(os.path.dirname(HERE), "service"), HERE]
import orders  # noqa: E402
import worker  # noqa: E402
from test_service import BRIEF, ENV, FakeBlobs, failing_render, fake_render  # noqa: E402

NOW = datetime(2026, 12, 25, 6, 0, tzinfo=timezone.utc)


def QUIET(*_):
    pass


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

    def test_an_order_that_keeps_killing_its_run_goes_to_a_person(self):
        blobs, told = FakeBlobs({"order:pay_LOOP": {"state": "queued", "at": 1, "brief": BRIEF}}), []

        def killed(*_a, **_k):
            raise KeyboardInterrupt   # the run is stopped: no "except" of ours sees it
        for n in range(worker.MAX_ATTEMPTS):
            now = NOW + timedelta(hours=2 * n)
            (key, o, etag), = orders.queue(blobs, now)
            with self.assertRaises(KeyboardInterrupt):
                worker.process(key, o, etag, blobs, ENV, None, now=now, log=QUIET, draft_fn=killed)
        now = NOW + timedelta(hours=9)
        (key, o, etag), = orders.queue(blobs, now)
        self.assertEqual(worker.process(key, o, etag, blobs, ENV, None, post=lambda *a: told.append(a[2]["text"]), now=now, log=QUIET), "needs_help")
        self.assertEqual(orders.queue(blobs, NOW + timedelta(days=2)), [])
        self.assertIn("needs a person after 3 tries", told[0])

    def test_money_that_went_back_is_never_drawn(self):
        blobs = FakeBlobs({"order:pay_BACK": {"state": "queued", "at": 1, "brief": BRIEF}})
        blobs.sales["pay_BACK"] = "refunded"
        (key, o, etag), = orders.queue(blobs, NOW)
        self.assertEqual(worker.process(key, o, etag, blobs, ENV, None, now=NOW, log=QUIET, draft_fn=None, render_fn=None), "refunded")
        left = blobs.get("order:pay_BACK")[0]
        self.assertEqual((left["state"], "brief" in left), ("refunded", False))

    def test_no_model_key_still_deletes_what_we_promised(self):
        blobs = FakeBlobs({"order:pay_OLD": {"state": "ready", "at": 1, "video_key": "video:pay_OLD", "expires_at": "2026-01-01T00:00:00Z"}})
        for env in ({}, {"CLOUDFLARE_API_TOKEN": "c"}):   # Cloudflare needs its account too
            self.assertEqual(worker.main(["--no-skill"], env={"NETLIFY_AUTH_TOKEN": "x", "NETLIFY_SITE_ID": "y", **env}, blobs=blobs), 1)
        self.assertEqual(blobs.get("order:pay_OLD")[0]["state"], "expired")


class Change(unittest.TestCase):
    def setUp(self):
        self.old = {"title": "v1", "scenes": []}
        self.blobs = FakeBlobs({"order:pay_CH": {"state": "revise", "at": 1, "brief": BRIEF, "change": "shorter", "attempts": 0, "story": self.old,
                                                 "script": ["v1"], "video_key": "video:pay_CH", "ready_at": ago(days=29), "expires_at": orders.iso(NOW + timedelta(days=1))}})
        self.given = []

    def go(self, render_fn, now=NOW):
        (key, o, etag), = orders.queue(self.blobs, now)

        def draft(brief, env, world, post, change=None, prev=None, log=print):
            self.given.append(prev["title"])
            return {"title": prev["title"] + "+", "scenes": []}, "m"
        return worker.process(key, o, etag, self.blobs, ENV, None, post=lambda *a: None, now=now, log=QUIET, draft_fn=draft, render_fn=render_fn)

    def test_a_retried_change_starts_from_the_delivered_story(self):
        self.go(failing_render)
        now = self.blobs.get("order:pay_CH")[0]
        self.assertEqual((now["story"], now["script"]), (self.old, ["v1"]), "the page shows the words of the video that is there")
        self.assertEqual(self.go(fake_render), "ready")
        self.assertEqual(self.given, ["v1", "v1"])
        done = self.blobs.get("order:pay_CH")[0]
        self.assertEqual((done["story"]["title"], done["attempts"]), ("v1+", 0))

    def test_a_change_we_still_owe_is_not_deleted_the_next_day(self):
        for _ in range(3):
            state = self.go(failing_render)
        self.assertEqual(state, "needs_help")
        orders.cleanup(self.blobs, NOW + timedelta(days=2), log=QUIET)
        self.assertEqual(self.blobs.get("order:pay_CH")[0]["change"], "shorter")
        orders.cleanup(self.blobs, NOW + timedelta(days=31), log=QUIET)
        self.assertEqual(self.blobs.get("order:pay_CH")[0]["state"], "expired")


class Render(unittest.TestCase):
    def test_all_sizes_of_one_video_share_one_time_limit(self):
        limits = []

        def fake_run(cmd, **kw):
            limits.append(kw["timeout"])
            with open(cmd[cmd.index("-o") + 1], "wb") as fh:
                fh.truncate(worker.MAX_BYTES + 1)
            return subprocess.CompletedProcess(cmd, 0, "", "")
        clock = iter(range(0, 9000, 600))
        with mock.patch.object(worker.subprocess, "run", fake_run), mock.patch.object(worker.time, "monotonic", lambda: next(clock)), \
                tempfile.TemporaryDirectory() as d, self.assertRaises(worker.Retry):
            worker.render({"scenes": []}, d, log=QUIET, timeout=1800)
        self.assertEqual(limits, [1200, 600, 1, 1])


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
            "order:pay_PAIDBACK": {"state": "needs_help", "at": 1, "brief": {"topic": "refunded by hand"}},
        })
        blobs.sales["pay_PAIDBACK"] = "refunded"
        orders.cleanup(blobs, NOW, log=lambda *_: None)
        old, never = blobs.get("order:pay_OLD")[0], blobs.get("order:pay_NEVER")[0]
        self.assertEqual(old["state"], "expired")
        self.assertNotIn("brief", old)
        self.assertEqual(never["state"], "needs_help", "a video we still owe keeps its brief")
        self.assertNotIn("brief", blobs.get("order:pay_PAIDBACK")[0], "a refunded one does not")


if __name__ == "__main__":
    unittest.main()
