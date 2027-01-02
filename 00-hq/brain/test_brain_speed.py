#!/usr/bin/env python3
"""Tests for brain speed & reliability upgrades: parallel non-blocking quota refresh,
empty-reply cooldown, 5xx total-cap refund, and EMA latency-aware routing."""
import json, os, sys, threading, time, unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import models  # noqa: E402
import shared_quota as S  # noqa: E402
from testkit import Fake, make  # noqa: E402
from util import now_utc, parse_ts  # noqa: E402


class BrainSpeedTests(unittest.TestCase):
    def test_parallel_usage_refresh_and_nonblocking_quick_path(self):
        listing = [{"name": f"w{i}.json", "sha": f"s{i}", "download_url": f"https://dl/{i}"} for i in range(6)]
        def call(method, url, hdr, **kw):
            if url == S.LIST:
                return 200, listing
            time.sleep(0.15)
            return 200, json.dumps({"date": now_utc().strftime("%Y-%m-%d"), "calls": {"GROQ_API_KEY|qwen/qwen3.8-27b": 1}})
        sh = S.Shared({}, call=call)
        t0 = time.monotonic()
        day = sh.refresh(force=True, block=True)
        elapsed = time.monotonic() - t0
        self.assertEqual(day["calls"]["GROQ_API_KEY|qwen/qwen3.8-27b"], 6)
        self.assertLess(elapsed, 0.55)  # 6 x 0.15s = 0.90s sequential; parallel is ~0.15-0.30s
        sh.read_at = None
        def slow_list(method, url, hdr, **kw):
            time.sleep(0.4)
            return 200, []
        sh.call = slow_list
        t1 = time.monotonic()
        sh.refresh(force=True, block=False)
        self.assertLess(time.monotonic() - t1, 0.15)  # quick chat never blocks on GitHub

    # Faults found in Claude's read of 1 Jan 2027: a chat question trusted a count of any age.
    OWN = {"calls": {}, "tok": {}, "cf_neurons": 0, "or_calls": 0}
    ORM = {"key": S.OR, "model": "x:free"}

    def world(self, start, lag=0.02):
        """One team's usage file on a fake GitHub, and a clock the test moves."""
        st = {"now": start, "sha": 0, "file": {}, "lag": lag}
        def call(method, url, hdr, **kw):
            time.sleep(st["lag"])
            return (200, [{"name": "b1.json", "sha": str(st["sha"]), "download_url": "d"}]) if url == S.LIST else (200, json.dumps(st["file"]))
        def spend(n):
            st["sha"] += 1
            st["file"] = {"date": st["now"].strftime("%Y-%m-%d"), "calls": {S.OR + "|x:free": n}}
        return st, spend, S.Shared({}, call=call, clock=lambda: st["now"])

    def test_an_old_or_missing_count_never_answers_a_question(self):
        st, spend, sh = self.world(datetime(2027, 1, 1, 6, tzinfo=timezone.utc))
        spend(50)
        self.assertFalse(sh.room(self.ORM, self.OWN, True))            # just restarted, the day is used up
        st, spend, sh = self.world(datetime(2027, 1, 1, 6, tzinfo=timezone.utc))
        spend(5)
        self.assertTrue(sh.room(self.ORM, self.OWN, True))
        st["now"] += timedelta(hours=8)
        spend(50)
        self.assertFalse(sh.room(self.ORM, self.OWN, True))            # quiet for 8 hours, used up meanwhile
        st["now"] += timedelta(hours=13)
        spend(0)
        self.assertTrue(sh.room(self.ORM, self.OWN, True))             # a new day, free again

    def test_a_hanging_github_costs_a_question_two_seconds_in_all(self):
        st, spend, sh = self.world(datetime(2027, 1, 1, 6, tzinfo=timezone.utc), lag=6)
        t0 = time.monotonic()
        for _ in range(13):
            sh.room(self.ORM, self.OWN, True)
        self.assertLess(time.monotonic() - t0, S.CHAT_WAIT + 0.5)

    def test_a_thread_that_cannot_start_never_freezes_the_count(self):
        st, spend, sh = self.world(datetime(2027, 1, 1, 6, tzinfo=timezone.utc))
        spend(5)
        sh.refresh()
        st["now"] += timedelta(hours=1)
        with mock.patch("threading.Thread.start", side_effect=RuntimeError("can't start new thread")):
            sh.room(self.ORM, self.OWN, True)
        spend(50)
        self.assertFalse(sh.room(self.ORM, self.OWN, True))

    def test_one_broken_count_keeps_the_other_teams(self):
        good = {"date": "2027-01-01", "calls": {S.OR + "|x:free": 50}}
        bad = {"date": "2027-01-01", "calls": {S.OR + "|x:free": None, S.OR + "|y:free": "many"}}
        day = S.team_day({"a": bad, "b": good}, datetime(2027, 1, 1, 6, tzinfo=timezone.utc))
        self.assertEqual(day["or_calls"], 50)

    def test_three_questions_at_once_never_pass_a_models_limit(self):
        b, _, _ = make(env={"GROQ_API_KEY": "g"}, models_call=Fake([
            ("POST", r".", (200, {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}))]))
        name, cap = b.models.models["qwen-groq"]["model"], b.models.models["qwen-groq"]["day_cap"]
        b.models._day()["calls"][name] = cap - 1
        gate = threading.Barrier(3)
        b.models.room = lambda *a: gate.wait(2) >= 0                   # all three stand between the check and the count
        with ThreadPoolExecutor(3) as pool:
            got = [f.result()[0] for f in [pool.submit(b.models._ask, [{"role": "user", "content": "x"}], only=["qwen-groq"], quick=True)
                                           for _ in range(3)]]
        self.assertEqual(got.count("ok"), 1)
        self.assertEqual(b.models._day()["calls"][name], cap)

    def test_empty_reply_cools_model_for_three_minutes(self):
        b, _, _ = make(env={"GEMINI_API_KEY": "m"}, models_call=Fake([
            ("POST", r".", (200, {"choices": [{"message": {"content": ""}, "finish_reason": "stop"}]}))]))
        b.models.sleep = lambda *_: None
        text, _ = b.models.ask([{"role": "user", "content": "hi"}], only=["gemini-flash"])
        self.assertIsNone(text)
        cool = b.models._day()["cool"].get("gemini-3.8-flash")
        self.assertTrue(cool and parse_ts(cool) > now_utc())

    def test_5xx_does_not_burn_total_daily_cap(self):
        b, _, _ = make(env={"GEMINI_API_KEY": "m"}, models_call=Fake([
            ("POST", r".", (503, {"error": "overloaded"}))]))
        b.models.sleep = lambda *_: None
        b.models.ask([{"role": "user", "content": "hi"}], only=["gemini-flash"])
        self.assertEqual(b.models._day()["total"], 0)
        self.assertTrue(b.models._day()["cool"].get("gemini-3.8-flash"))

    def test_max_tokens_truncation_never_cools_model(self):
        b, _, _ = make(env={"GEMINI_API_KEY": "m"}, models_call=Fake([
            ("POST", r".", (200, {"choices": [{"message": {"content": "cut"}, "finish_reason": "length"}]}))]))
        b.models.sleep = lambda *_: None
        text, _ = b.models.ask([{"role": "user", "content": "hi"}], max_tokens=150, only=["gemini-flash"])
        self.assertIsNone(text)
        self.assertNotIn("gemini-3.8-flash", b.models._day()["cool"])

    def test_quick_chat_keeps_best_first_and_picks_fastest_second(self):
        b, _, _ = make(env={"GEMINI_API_KEY": "m", "ZAI_API_KEY": "z", "GROQ_API_KEY": "g"}, models_call=Fake([
            ("POST", r".", (200, {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}))]))
        lat = b.models._day()["lat"]
        lat["gemini-3.8-flash"] = 9000.0
        lat["glm-4.7-flash"] = 1200.0
        lat["gemini-3.5-flash-lite"] = 400.0
        lat["gemma-4-31b-it"] = 300.0
        lat["openai/gpt-oss-120b"] = 5000.0
        lat["qwen/qwen3.8-27b"] = 4000.0
        ordered = b.models._sort_quick(["gemini-flash", "glm-zai", "flash-lite", "gemma31", "gptoss-groq", "qwen-groq"])
        self.assertEqual(ordered, ["gemini-flash", "gemma31", "glm-zai", "flash-lite", "gptoss-groq", "qwen-groq"])

    def test_the_fastest_model_far_down_the_route_never_joins_the_race(self):
        """The first good answer wins, so an 8B model that is always fastest would answer most of Akhil's questions."""
        b, _, _ = make(env={"GEMINI_API_KEY": "m"}, models_call=Fake([("POST", r".", (500, {}))]))
        route = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"), encoding="utf-8"))["llm"]["routes"]["ask"]
        lat = b.models._day()["lat"]
        for i, mid in enumerate(route):
            lat[b.models.models[mid]["model"]] = 5000.0 - 100 * i          # the further down, the faster
        self.assertEqual(b.models._sort_quick(route)[:2], [route[0], route[3]])
        self.assertEqual(sorted(b.models._sort_quick(route)), sorted(route))

    def test_a_plan_with_one_broken_quote_still_gives_its_picks(self):
        import llm_errors as L
        from util import first_json
        broken = '{"top": [{"id": "pr:371", "why": "red"}, {"id": "pr:347", "why": "red"}], "run": [{"workflow": "agents.yml", "why": "x"}], "note": "fix the "money" jobs"}'
        self.assertNotIn("top", first_json(broken))                    # what the plan saw before: one inner pick, no list
        got = L.plan_parts(first_json(broken), broken)
        self.assertEqual([t["id"] for t in got["top"]], ["pr:371", "pr:347"])
        self.assertEqual(got["run"][0]["workflow"], "agents.yml")
        whole = {"top": [], "run": []}
        self.assertIs(L.plan_parts(whole, "{}"), whole)                # a whole answer is never changed
        self.assertIsNone(L.plan_parts(None, "sorry, no plan"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
