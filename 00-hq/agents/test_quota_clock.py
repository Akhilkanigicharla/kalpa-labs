#!/usr/bin/env python3
"""quota_clock.py: a used-up free model comes back on its provider's own clock, not at 00:00 UTC (25 Dec 2026)."""
import io, json, os, sys, tempfile, unittest, urllib.error
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quota_clock as C  # noqa: E402
import runner as R  # noqa: E402
import save_merge as S  # noqa: E402

GM, GQ, OR, CF = "GEMINI_API_KEY", "GROQ_API_KEY", "OPENROUTER_API_KEY", "CLOUDFLARE_API_TOKEN"


def at(text):
    return datetime.strptime(text, "%Y-%m-%d %H:%M").replace(tzinfo=timezone.utc)


class Clock(unittest.TestCase):
    def test_each_provider_has_its_own_reset(self):
        now = at("2026-12-25 00:20")
        self.assertEqual(C.back_at(GM, 429, None, now), at("2026-12-25 08:00"))   # midnight Pacific, not 26 Dec 00:00 UTC
        self.assertEqual(C.back_at(GM, 429, None, at("2026-07-01 08:00")), at("2026-07-02 07:00"))  # summer time
        self.assertEqual(C.back_at(OR, 429, None, now), at("2026-12-26 00:00"))
        self.assertEqual(C.back_at(CF, 429, None, now), at("2026-12-26 00:00"))
        self.assertEqual(C.back_at(GQ, 429, 432, now), now + timedelta(seconds=432))
        self.assertEqual(C.back_at(GQ, 429, None, now), now + timedelta(hours=1))
        self.assertEqual(C.back_at(OR, 404, None, now), at("2026-12-25 03:20"))
        self.assertEqual(C.back_at("SAMBANOVA_API_KEY", 402, None, now), at("2026-12-26 00:00"))

    def test_shut_until_its_time_and_open_after(self):
        u = {}
        C.close(u, GM, "gemini-3.8-flash", 429, None, at("2026-12-24 23:30"))
        k = GM + "|gemini-3.8-flash"
        self.assertIn(k, C.closed(u, at("2026-12-25 07:59")))   # over UTC midnight too
        self.assertNotIn(k, C.closed(u, at("2026-12-25 08:00")))

    def test_google_calls_start_again_at_midnight_pacific(self):
        f = {"date": "2026-12-25", "google_date": "2026-12-24", "calls": {GM + "|g": 12, GQ + "|q": 5}, "tokens": {GM + "|g": [1, 1, 0]}}
        self.assertEqual(C.current(f, at("2026-12-25 07:00"))["calls"], {GM + "|g": 12, GQ + "|q": 5})
        after = C.current(f, at("2026-12-25 08:30"))
        self.assertEqual((after["calls"], after["tokens"]), ({GQ + "|q": 5}, {}))
        self.assertEqual(C.current({**f, "google_date": "2026-12-25"}, at("2026-12-26 02:00"))["calls"], {GM + "|g": 12})

    def test_the_old_list_and_its_dates_keep_nothing_shut(self):
        """25 Dec, 03:37 UTC: the first run with this file still said "daily cap reached" for Groq, from the old list."""
        noon = at("2026-12-25 12:00")
        old = {"date": "2026-12-25", "spent_models": [GQ + "|q"], "spent": [OR]}
        self.assertEqual(C.closed(old, noon), {})
        turned = {"date": "2026-12-25", "spent_models": {GQ + "|q": "2026-12-25T23:59:59Z", GQ + "|r": "2026-12-25T12:30:00Z"}}
        self.assertEqual(set(C.closed(turned, noon)), {GQ + "|r"})
        self.assertEqual(C.current(old, at("2026-12-26 00:01")), {"calls": {}, "tokens": {}, "spent": [], "spent_models": {}})
        C.close(old, GM, "g", 429, None, noon)
        self.assertEqual(set(old["spent_models"]), {GM + "|g"})

    def test_reason_never_shows_an_account(self):
        self.assertEqual(C.why("Rate limit reached in organization `org_01abcXYZ`\n on tokens per day"),
                         "Rate limit reached in organization `***` on tokens per day")


class InTheRunner(unittest.TestCase):
    def test_groq_is_asked_again_in_the_next_run_once_its_wait_is_over(self):
        d, seen = tempfile.mkdtemp(), []

        def post(url, hdr, pay):
            seen.append(pay["model"])
            raise urllib.error.HTTPError(url, 429, "slow", {"retry-after": "900"}, io.BytesIO(b"tokens per day (TPD): Limit 200000"))
        for _ in range(2):  # two half-hourly runs inside the wait: asked once
            R.RUN_SKIP.clear(); R.load_usage("b1", d)
            R.call([(GQ, "https://x", "m")], [], {GQ: "k", "KL_RETRY_WAIT": "0"}, post)
            R.save_usage("b1", d)
        self.assertEqual(seen, ["m"])
        path = os.path.join(d, "b1.json")
        f = json.load(open(path)); f["spent_models"] = {GQ + "|m": "2026-01-01T00:00:00Z"}; json.dump(f, open(path, "w"))
        R.RUN_SKIP.clear(); R.load_usage("b2", d)  # another team, after the wait
        R.call([(GQ, "https://x", "m")], [], {GQ: "k", "KL_RETRY_WAIT": "0"}, post)
        self.assertEqual(seen, ["m", "m"])
        R.USAGE.clear(); R.RUN_SKIP.clear()

    def test_two_runs_saving_at_once_keep_both_shut_models(self):
        a = {"date": "d", "calls": {"x": 1}, "spent_models": {"A|m": "2"}, "tokens": {"x": [5, 1, 0]}}
        b = {"date": "d", "calls": {"x": 3}, "spent_models": {"B|m": "2"}, "tokens": {"x": [2, 1, 0]}}
        got = json.loads(S.merge_usage(json.dumps(a), json.dumps(b)))
        self.assertEqual((got["calls"]["x"], set(got["spent_models"]), got["tokens"]["x"]), (3, {"A|m", "B|m"}, [5, 1, 0]))


if __name__ == "__main__":
    unittest.main()
