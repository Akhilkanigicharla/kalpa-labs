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
        Q.KEPT, Q.BASE_NEURONS = Q.SPARE, 0.0
        Q.NOTED.clear()

    def test_room_for_one_order_at_all_times_and_every_open_order_plus_one(self):
        self.assertEqual(Q.orders_kept(0, 10), 1)
        self.assertEqual(Q.orders_kept(3, 10), 4)

    def test_released_in_the_last_hours_before_the_reset(self):
        self.assertEqual(Q.orders_kept(0, 21), 0)
        self.assertEqual(Q.orders_kept(2, 23), 2)   # open orders keep their room to the end of the day

    def test_count_from_the_site_with_the_private_key_and_no_false_alarm_when_it_cannot_be_read(self):
        import datetime
        ten = datetime.datetime(2027, 1, 2, 10, tzinfo=datetime.timezone.utc)
        sent = []
        def site(url, hdr):
            sent.append(hdr)
            return b'{"open": 2}'
        self.assertEqual(Q.refresh(fetch=site, now=ten, env={"MS_LOAD_KEY": "k"}), 3)
        self.assertEqual(sent[0]["x-kalpa-key"], "k")
        self.assertEqual(Q.refresh(fetch=site, now=ten, env={}), 1)   # no key: the count is not asked for, SPARE stays
        def down(u, h):
            raise OSError("down")
        self.assertEqual(Q.refresh(fetch=down, now=ten, env={"MS_LOAD_KEY": "k"}), 1)

    def test_every_user_stops_short_of_it(self):
        Q.KEPT = 1
        groq, day = "GROQ_API_KEY", 200_000
        keep = Q.PER_ORDER[f"{groq}|openai/gpt-oss-120b"][1]
        for world in ("b1", "marketing", "autoship", "brain", None):
            self.assertLessEqual(Q.allowed(day, world, groq, "openai/gpt-oss-120b", "tokens"), day - keep, world)
        self.assertEqual(Q.allowed(day, None, groq, "openai/gpt-oss-20b", "tokens"), day)   # a model the videos don't use
        Q.KEPT = 0
        self.assertEqual(Q.allowed(day, None, groq, "openai/gpt-oss-120b", "tokens"), day)

    def test_cloudflare_is_counted_in_neurons_and_kept_for_a_whole_video(self):
        Q.KEPT = 1
        m = "@cf/openai/gpt-oss-120b"
        row = {"calls": {f"{Q.CF}|{m}": 10}, "tokens": {f"{Q.CF}|{m}": [70_000, 20_000, 0]}}
        self.assertAlmostEqual(Q.day_neurons(row), (70_000 * 31818 + 20_000 * 68182) / 1e6)
        self.assertEqual(Q.day_neurons({"calls": {f"{Q.CF}|{m}": 2}}), 2 * Q.CF_GUESS)   # no tokens written down
        Q.BASE_NEURONS = Q.CF_DAY - Q.PER_ORDER[Q.CF][1] - 1
        self.assertFalse(Q.team_full(Q.CF, m, 0, 0, "brain", {}))
        Q.BASE_NEURONS += 2
        self.assertTrue(Q.team_full(Q.CF, m, 0, 0, "brain", {}))     # the last 1,800 neurons are the order's
        self.assertTrue(Q.team_full(Q.CF, m, 0, 0, None, {}))
        Q.KEPT, Q.BASE_NEURONS = 0, 100
        self.assertFalse(Q.team_full(Q.CF, m, 0, 0, "b1", {}))
        Q.BASE_NEURONS = Q.TEAM_NEURONS
        self.assertTrue(Q.team_full(Q.CF, m, 0, 0, "b1", {}))        # drafting teams still stop at their own part

    def test_refresh_adds_up_the_other_worlds_neurons(self):
        import datetime, json as _json, tempfile, os as _os
        d = tempfile.mkdtemp()
        day = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
        for w in ("b1", "mapstory", "b2"):
            with open(_os.path.join(d, w + ".json"), "w") as fh:
                _json.dump({"date": day, "calls": {f"{Q.CF}|@cf/openai/gpt-oss-20b": 1}, "tokens": {}}, fh)
        Q.refresh(fetch=lambda u, h: b'{"open": 0}', folder=d, world="b2", env={"MS_LOAD_KEY": "k"})
        self.assertEqual(Q.BASE_NEURONS, 2 * Q.CF_GUESS)   # b1 and the video worker, not b2's own file

    def test_the_log_says_when_the_reserve_alone_refused(self):
        import io, contextlib
        Q.KEPT = 1
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(Q.over(95, 100, None, "GROQ_API_KEY", "openai/gpt-oss-120b"))   # 100 - 6 kept = 94
            self.assertTrue(Q.over(96, 100, None, "GROQ_API_KEY", "openai/gpt-oss-120b"))   # said once per run
            self.assertTrue(Q.over(100, 100, None, "GROQ_API_KEY", "qwen/qwen3.8-27b"))     # the day itself is used up
        self.assertEqual(out.getvalue().count("reserve:"), 1)


if __name__ == "__main__":
    unittest.main()
