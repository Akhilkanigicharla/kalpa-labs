#!/usr/bin/env python3
"""Offline tests for the daily scorecard. python3 00-hq/marketing/scorecard/test_scorecard.py"""
import json
import pathlib
import sys
import tempfile
import unittest
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import scorecard as sc  # noqa: E402

NOW = datetime(2026, 12, 23, 16, 0, tzinfo=timezone.utc)
ENV = {"NETLIFY_AUTH_TOKEN": "n" * 20, "TELEGRAM_BOT_TOKEN": "1:abc", "CEO_CHAT_ID": "1905524851"}


class Fake:
    def __init__(self):
        self.calls = []

    def __call__(self, method, url, body=None, headers=None, timeout=25):
        self.calls.append((method, url, body, headers))
        if "observability/query/topk" in url:
            return json.dumps({"data": [{"attributes": {"items": [
                {"key": "Mozilla/5.0 (Windows NT 10.0) Chrome/131", "count": 12},
                {"key": "Mozilla/5.0 (X11; Linux) HeadlessChrome/131", "count": 400},
                {"key": "Mozilla/5.0 (Linux; Android 11; moto g power (2022)) Chrome/158", "count": 167},
                {"key": "Mozilla/5.0 (Macintosh) Chrome/158", "count": 167},
                {"key": "Mozilla/5.0 (iPhone) Safari", "count": 5}]}}]})
        if "chromewebstore.google.com" in url:
            return "<div>Extension</div><div>1,234 users</div>"
        if "/tab-lifeboat/api/stats" in url:
            return json.dumps({"days": [{"day": "2026-12-23", "view": 9, "store": 3,
                                         "sources": {"telegram": {"view": 2, "store": 1}, "direct": {"view": 7, "store": 2}}}]})
        if "getChatMemberCount" in url:
            return json.dumps({"ok": True, "result": 7})
        if "sendMessage" in url:
            return json.dumps({"ok": True})
        raise AssertionError(url)


class Card(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        sc.HTTP = self.fake

    def test_visits_leave_out_our_headless_test_robots(self):
        v = sc.visits(ENV, NOW)
        self.assertEqual((v["pages"], v["test_robots"]), (17, 734))
        method, url, body, headers = self.fake.calls[0]
        self.assertEqual(method, "POST")
        self.assertIn("from_ts=1798035600000".replace("1798035600000", str(int(NOW.timestamp() * 1000) - 86_400_000)), url)
        self.assertEqual(body["data"][0]["attributes"]["queries"][0]["filters"][1]["value"], "text/html")

    def test_missing_keys_say_why_instead_of_guessing(self):
        self.assertEqual(sc.visits({}, NOW), {"ok": False, "why": "no Netlify token in GitHub"})
        self.assertEqual(sc.members({})["why"], "no Telegram bot token")
        self.assertEqual(sc.checkouts(None)["why"], "no Razorpay key in GitHub secrets")

    def test_store_users_with_thousands_separator(self):
        self.assertEqual(sc.installs(NOW), {"ok": True, "users": 1234})

    def test_store_users_split_by_tags_and_comments(self):
        for html in ("<span>4</span><!-- -->users", "<div>4<!-- --> users</div>", "<b>12\u202fusers</b>", "1&nbsp;user"):
            self.assertIsNotNone(sc.users_in(html), html)
        self.assertEqual(sc.users_in("<span>4</span><!-- -->users").group(1), "4")
        self.assertIsNone(sc.users_in("v2.6.0 for power users"))

    def test_tab_lifeboat_counter_line(self):
        t = sc.tl_visits()
        self.assertEqual((t["views"], t["store"]), (9, 3))
        self.assertEqual(t["sources"][0], ["direct", 7, 2])
        card = sc.build(ENV, NOW)
        self.assertIn("Tab Lifeboat page visits: 9, store button clicks: 3 (from: direct 7, telegram 2)", sc.text(card, None))

    def test_store_page_without_count_says_what_came_back(self):
        sc.HTTP = lambda *a, **k: "<html>consent.google.com</html>"
        self.assertEqual(sc.installs(NOW)["why"], "store page gave a consent page")
        sc.HTTP = lambda *a, **k: "<html>5\u00a0users</html>"
        self.assertEqual(sc.installs(NOW), {"ok": True, "users": 5})

    def test_sales_only_last_24h_and_paid(self):
        doc = {"ok": True, "sales": [
            {"at": "2026-12-23T10:00:00Z", "amount": 19900, "currency": "INR", "state": "paid"},
            {"at": "2026-12-23T11:00:00Z", "amount": 400, "currency": "USD", "state": "paid"},
            {"at": "2026-12-21T10:00:00Z", "amount": 19900, "currency": "INR", "state": "paid"},
            {"at": "2026-12-23T12:00:00Z", "amount": 19900, "currency": "INR", "state": "refunded"}]}
        s = sc.sales(doc, NOW)
        self.assertEqual(s["count"], 2)
        self.assertEqual(s["money"], {"INR": 19900, "USD": 400})
        self.assertEqual(sc.fmt_money(s["money"]), "₹199.00, $4.00")

    def test_text_shows_change_against_yesterday(self):
        card = sc.build(ENV, NOW, {"ok": True, "sales": []}, None)
        prev = {"visits": {"ok": True, "pages": 10}, "installs": {"ok": True, "users": 1230},
                "members": {"ok": True, "channels": {"Kalpa Labs channel": 5, "Telugu Deals": 7}}}
        t = sc.text(card, prev)
        self.assertIn("Site visits (pages opened by people, about): 17 (+7 vs yesterday)", t)
        self.assertIn("Tab Lifeboat users (Chrome Web Store): 1234 (+4 vs yesterday)", t)
        self.assertIn("Kalpa Labs channel members: 7 (+2)", t)
        self.assertIn("Checkouts opened: not read (no Razorpay key in GitHub secrets)", t)
        self.assertIn("Sales: 0 (₹0)", t)

    def test_send_goes_only_to_the_private_chat_and_saves_history(self):
        tmp = pathlib.Path(tempfile.mkdtemp()) / "scorecard.json"
        keep = sc.HISTORY
        sc.HISTORY = tmp
        try:
            sc.main(["--send", "--now", NOW.isoformat()], env=ENV)
            sent = [c for c in self.fake.calls if "sendMessage" in c[1]]
            self.assertEqual(sent[0][2]["chat_id"], "1905524851")
            self.assertNotIn("n" * 20, json.dumps(sent))
            hist = json.loads(tmp.read_text())
            self.assertEqual(hist["days"][0]["day"], "2026-12-23")
            sc.main(["--send", "--now", NOW.isoformat()], env=ENV)
            self.assertEqual(len(json.loads(tmp.read_text())["days"]), 1, "same day is replaced, not added twice")
        finally:
            sc.HISTORY = keep

    def test_story_pages_counted_apart_from_tab_lifeboat(self):
        stats = {"days": [{"day": "2027-01-01", "view": 10, "store": 3, "sources": {"direct": {"view": 10, "store": 3}},
                           "pages": {"home": {"view": 6, "store": 1}, "map-story": {"view": 4, "store": 2}}}]}
        old = sc.HTTP
        sc.HTTP = lambda *a, **k: json.dumps(stats)
        try:
            t = sc.tl_visits()
        finally:
            sc.HTTP = old
        self.assertEqual((t["views"], t["store"]), (6, 1))
        self.assertEqual(t["stories"]["map-story"], {"view": 4, "store": 2})
        self.assertEqual(t["stories"]["chart-story"], {"view": 0, "store": 0})

    def test_posts_line_counts_our_queue_and_replies_say_not_read(self):
        card = {"day": "2026-12-26", "visits": {"ok": False, "why": "x"}, "installs": {"ok": True, "users": 4},
                "members": {"ok": True, "channels": {}}, "checkouts": {"ok": False, "why": "x"}, "sales": {"ok": True, "count": 0, "money": {}},
                "posts": {"ok": True, "posted": 2, "expired": 1, "waiting": 0, "skipped": 1}}
        t = sc.text(card, None)
        self.assertIn("Posts out: 2 (expired without a tap 1, waiting 0, skipped 1)", t)
        self.assertIn("Replies to our posts: not read", t)
        self.assertFalse(sc.posts("1999-01-01")["ok"])

    def test_offline_reads_nothing_from_the_network(self):
        sc.build(ENV, NOW, None, None, offline=True)
        self.assertEqual(self.fake.calls, [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
