#!/usr/bin/env python3
"""quota_share.py: drafting teams leave part of every free day to the builder, the CEO job and the brain (24 Dec 2026)."""
import io, os, sys, tempfile, unittest, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quota_share as Q  # noqa: E402
import runner as R  # noqa: E402

OR, GQ, CF = "OPENROUTER_API_KEY", "GROQ_API_KEY", "CLOUDFLARE_API_TOKEN"


class Share(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        R.USAGE.clear()

    def full(self, world, key, model, n):
        R.load_usage(world, self.d)
        R.USAGE["calls"][f"{key}|{model}"] = n
        return R.at_cap(key, model)

    def test_teams_stop_at_60_percent_and_the_builder_goes_on(self):
        self.assertFalse(self.full("marketing", OR, "x:free", 29))
        self.assertTrue(self.full("marketing", OR, "x:free", 30))
        for w in ("autoship", "ceo", "brain"):  # 85%: the last 15% is Akhil's (25 Dec 2026)
            self.assertFalse(self.full(w, OR, "x:free", 41))
            self.assertTrue(self.full(w, OR, "x:free", 42))

    def test_marketing_keeps_its_own_part_of_the_teams_share(self):
        self.assertTrue(self.full("b2", OR, "x:free", 22))   # other teams stop at 45% of 50
        self.assertFalse(self.full("marketing", OR, "x:free", 22))
        self.assertTrue(self.full("marketing", OR, "x:free", 30))

    def test_cloudflare_pool_keeps_a_reserve(self):
        self.assertTrue(self.full("b1", CF, "@cf/openai/gpt-oss-120b", 16))
        self.assertFalse(self.full("autoship", CF, "@cf/openai/gpt-oss-120b", 16))

    def test_a_used_up_day_is_asked_once(self):
        seen = []
        def post(url, hdr, pay):
            seen.append(pay["model"])
            raise urllib.error.HTTPError(url, 429, "limit", {}, io.BytesIO(b"you have used up your daily free allocation of 10,000 neurons"))
        env = {CF: "k", "CLOUDFLARE_ACCOUNT_ID": "a", "KL_RETRY_WAIT": "0"}
        R.load_usage("b1", self.d)
        for _ in range(3):
            R.call([(CF, "https://x/{CLOUDFLARE_ACCOUNT_ID}", "m")], [], env, post)
        self.assertEqual(seen, ["m"])  # before: 2 calls and a 30 s wait, every half hour, all day

    def test_a_per_minute_limit_is_still_retried(self):
        seen = []
        def post(url, hdr, pay):
            seen.append(1)
            if len(seen) == 1:
                raise urllib.error.HTTPError(url, 429, "slow", {}, io.BytesIO(b"rate limit: 8000 tokens per minute"))
            return {"choices": [{"message": {"content": "ok"}}]}
        R.load_usage("b1", self.d)
        self.assertEqual(R.call([(GQ, "https://x", "m")], [], {GQ: "k", "KL_RETRY_WAIT": "0"}, post), ("ok", "m"))

    def test_one_busy_model_does_not_close_the_whole_provider(self):
        seen = []
        def post(url, hdr, pay):
            seen.append(pay["model"])
            if pay["model"] == "busy:free":
                raise urllib.error.HTTPError(url, 429, "slow", {}, io.BytesIO(b"busy:free is temporarily rate-limited upstream"))
            return {"choices": [{"message": {"content": "ok"}}]}
        R.load_usage("autoship", self.d)
        R.RUN_SKIP.clear()
        env = {R.OR: "k", "KL_RETRY_WAIT": "0"}
        self.assertEqual(R.call([(R.OR, "https://x", "busy:free"), (R.OR, "https://x", "other:free")], [], env, post), ("ok", "other:free"))
        R.RUN_SKIP.clear()

    def test_gone_today(self):
        self.assertTrue(Q.gone_today(402, "") and Q.gone_today(404, "") and Q.gone_today(429, "GenerateRequestsPerDayPerProject"))
        self.assertFalse(Q.gone_today(429, "per minute") or Q.gone_today(503, "daily"))


class CustomerOrdersFirst(unittest.TestCase):
    """2 Jan 2027: a moving part of each free day is kept for paid Map Story videos (quota_share.PER_ORDER)."""
    def tearDown(self):
        Q.KEPT = Q.SPARE

    def test_room_for_one_video_at_all_times_and_every_open_order_plus_one(self):
        self.assertEqual(Q.orders_kept(0, 10), 1)
        self.assertEqual(Q.orders_kept(3, 10), 4)

    def test_released_in_the_last_hours_before_the_reset(self):
        self.assertEqual(Q.orders_kept(0, 21), 0)
        self.assertEqual(Q.orders_kept(2, 23), 2)   # open orders keep their room to the end of the day

    def test_count_from_the_site_and_no_false_alarm_when_it_cannot_be_read(self):
        import datetime
        ten = datetime.datetime(2027, 1, 2, 10, tzinfo=datetime.timezone.utc)
        self.assertEqual(Q.refresh(fetch=lambda u: b'{"open": 2}', now=ten), 3)
        def down(u):
            raise OSError("down")
        self.assertEqual(Q.refresh(fetch=down, now=ten), 1)

    def test_every_user_stops_short_of_it(self):
        Q.KEPT = 1
        groq, day = "GROQ_API_KEY", 200_000
        keep = 2 * Q.PER_ORDER[f"{groq}|openai/gpt-oss-120b"][1]
        for world in ("b1", "marketing", "autoship", "brain", None):
            self.assertLessEqual(Q.allowed(day, world, groq, "openai/gpt-oss-120b", "tokens"), day - keep, world)
        self.assertEqual(Q.allowed(day, None, groq, "openai/gpt-oss-20b", "tokens"), day)   # a model the videos don't use
        Q.KEPT = 0
        self.assertEqual(Q.allowed(day, None, groq, "openai/gpt-oss-120b", "tokens"), day)


if __name__ == "__main__":
    unittest.main()
