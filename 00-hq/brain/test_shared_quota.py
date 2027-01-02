#!/usr/bin/env python3
"""One count of the free days the brain shares with the agent teams (shared_quota.py, 25 Dec 2026: at 10:24 IST the teams
had spent the shared keys and the brain's council got 0 answers). Akhil's chat may use a whole free day, the brain's own
jobs stop at 85%, and a team's "used up for today" closes the model for the brain too."""
import json, unittest
from datetime import datetime, timedelta, timezone
from unittest import mock

import models, shared_quota as S
from testkit import Fake, make

NOW = datetime(2026, 12, 25, 5, 0, tzinfo=timezone.utc)  # 10:30 IST; still 24 Dec in California
GQ = {"key": S.GROQ, "model": "openai/gpt-oss-120b"}
CFM = {"key": S.CF, "model": "@cf/zai-org/glm-4.7-flash"}
LOCAL = {"key": "KL_LOCAL_URL", "model": "local", "bills": S.CF}
ORM = {"key": S.OR, "model": "z-ai/glm-5.3:free"}


def team(calls, tokens=None, date="2026-12-25", google="2026-12-24", closed=None):
    return {"date": date, "google_date": google, "calls": calls, "tokens": tokens or {}, "spent_models": closed or {}}


def shared(files):
    s = S.Shared({}, call=Fake(), clock=lambda: NOW)
    s.read_at, s.files = NOW, files
    s.day, s.kept = S.team_day(files, NOW), 0   # no room kept for customer orders here: those cases are in CustomerOrders
    return s


def own(calls=None, tok=None, cf=0, orc=0):
    return {"calls": calls or {}, "tok": tok or {}, "cf_neurons": cf, "or_calls": orc}


class TeamDay(unittest.TestCase):
    def test_counts_only_todays_files_on_each_providers_clock(self):
        d = S.team_day({"b1.json": team({"GROQ_API_KEY|openai/gpt-oss-120b": 5, "GEMINI_API_KEY|gemma-4-31b-it": 3}),
                        "old.json": team({"GROQ_API_KEY|openai/gpt-oss-120b": 50}, date="2026-12-24")}, NOW)
        self.assertEqual(d["calls"], {"GROQ_API_KEY|openai/gpt-oss-120b": 5, "GEMINI_API_KEY|gemma-4-31b-it": 3})
        d = S.team_day({"b1.json": team({"GEMINI_API_KEY|gemma-4-31b-it": 3}, google="2026-12-23")}, NOW)
        self.assertEqual(d["calls"], {})  # yesterday's Gemini day (Pacific) does not count

    def test_cloudflare_neurons_from_tokens_and_a_guess_without_them(self):
        d = S.team_day({"b8.json": team({"CLOUDFLARE_API_TOKEN|@cf/openai/gpt-oss-20b": 2},
                                        {"CLOUDFLARE_API_TOKEN|@cf/openai/gpt-oss-20b": [8679, 5428, 0]}),
                        "auto.json": team({"CLOUDFLARE_API_TOKEN|@cf/openai/gpt-oss-120b": 10})}, NOW)
        want = (8679 * 18182 + 5428 * 27273) / 1e6 + 10 * S.CF_GUESS  # pricing page, 25 Dec 2026
        self.assertAlmostEqual(d["neurons"], want, places=3)

    def test_a_models_closing_carries_over(self):
        d = S.team_day({"b1.json": team({}, closed={"GROQ_API_KEY|qwen/qwen3.8-27b": "2026-12-25T23:59:59Z",
                                                    "GROQ_API_KEY|openai/gpt-oss-120b": "2026-12-25T04:00:00Z"})}, NOW)
        self.assertEqual(list(d["closed"]), ["GROQ_API_KEY|qwen/qwen3.8-27b"])  # the other one opened again at 04:00


class Room(unittest.TestCase):
    def test_groq_the_last_15_percent_is_akhils(self):
        s = shared({"t.json": team({"GROQ_API_KEY|openai/gpt-oss-120b": 80})})
        self.assertTrue(s.room(GQ, own({"openai/gpt-oss-120b": 4}), quick=False))   # 84 < 85
        self.assertFalse(s.room(GQ, own({"openai/gpt-oss-120b": 5}), quick=False))  # 85: the brain's own jobs stop
        self.assertTrue(s.room(GQ, own({"openai/gpt-oss-120b": 19}), quick=True))   # 99: Akhil may still ask
        self.assertFalse(s.room(GQ, own({"openai/gpt-oss-120b": 20}), quick=True))  # 100: Groq's whole free day

    def test_groq_tokens_run_out_before_requests(self):
        s = shared({"t.json": team({"GROQ_API_KEY|openai/gpt-oss-120b": 10},
                                   {"GROQ_API_KEY|openai/gpt-oss-120b": [180_000, 2_000, 0]})})
        self.assertFalse(s.room(GQ, own(), quick=False))
        self.assertTrue(s.room(GQ, own(), quick=True))

    def test_cloudflare_is_one_day_for_the_whole_account_local_slot_included(self):
        s = shared({"t.json": team({"CLOUDFLARE_API_TOKEN|@cf/openai/gpt-oss-120b": 22})})  # 7,920 neurons
        self.assertTrue(s.room(CFM, own(cf=500), quick=False))
        self.assertFalse(s.room(CFM, own(cf=600), quick=False))    # 8,520 >= 8,500
        self.assertFalse(s.room(LOCAL, own(cf=600), quick=False))  # the Worker spends the same neurons
        self.assertTrue(s.room(LOCAL, own(cf=2000), quick=True))
        self.assertFalse(s.room(CFM, own(cf=2100), quick=True))   # 10,020: nothing left for anyone

    def test_openrouter_counts_the_key_and_a_teams_used_up_closes_the_model(self):
        s = shared({"t.json": team({"OPENROUTER_API_KEY|other:free": 40},
                                   closed={"GROQ_API_KEY|openai/gpt-oss-120b": "2026-12-25T23:59:59Z"})})
        self.assertFalse(s.room(ORM, own(orc=3), quick=False))  # 43 >= 42.5
        self.assertTrue(s.room(ORM, own(orc=3), quick=True))
        self.assertFalse(s.room(GQ, own(), quick=True))


class Refresh(unittest.TestCase):
    def test_reads_only_changed_files_every_10_minutes_and_keeps_the_last_count_on_failure(self):
        t = [NOW]
        listing = [{"name": "b1.json", "sha": "a", "download_url": "https://raw/b1.json"}, {"name": "README.md", "sha": "r"}]
        fake = Fake([("GET", r"contents/00-hq/agents/usage", (200, listing)),
                     ("GET", r"raw/b1\.json", (200, json.dumps(team({"GROQ_API_KEY|openai/gpt-oss-120b": 7}))))])
        s = S.Shared({"MS_LOAD_KEY": "k"}, call=fake, clock=lambda: t[0])
        self.assertEqual(s.refresh()["calls"]["GROQ_API_KEY|openai/gpt-oss-120b"], 7)
        n = len(fake.calls)
        s.refresh()
        self.assertEqual(len(fake.calls), n)  # within 10 minutes: no new read
        t[0] = NOW + timedelta(minutes=11)
        s.refresh()
        self.assertEqual(len(fake.calls), n + 2)  # the open-orders count and the listing: b1.json's sha did not change
        fake.table[0] = ("GET", r"contents/00-hq/agents/usage", (502, {}))
        t[0] = NOW + timedelta(minutes=22)
        self.assertEqual(s.refresh()["calls"]["GROQ_API_KEY|openai/gpt-oss-120b"], 7)


class InTheBrain(unittest.TestCase):
    def test_background_jobs_skip_a_model_the_teams_used_up_and_chat_still_gets_it(self):
        ok = (200, {"choices": [{"message": {"content": "an answer"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1000, "completion_tokens": 200}})
        b, _, _ = make(env={"GROQ_API_KEY": "g", "ZAI_API_KEY": "z"}, models_call=Fake([("POST", r".", ok)]))
        m = b.models
        m.shared = shared({"t.json": team({"GROQ_API_KEY|qwen/qwen3.8-27b": 90})})
        with mock.patch.object(S, "now_utc", lambda: NOW), mock.patch.object(models, "now_utc", lambda: NOW):
            _, name = m.ask([{"role": "user", "content": "plan"}], only=["qwen-groq", "glm-zai"])
            self.assertEqual(name, "glm-4.7-flash")  # 90 of 100 already spent: left for Akhil
            _, name = m.ask([{"role": "user", "content": "hi"}], only=["qwen-groq"], quick=True)
            self.assertEqual(name, "qwen/qwen3.8-27b")
            self.assertEqual(m._day()["tok"]["qwen/qwen3.8-27b"], [1000, 200])

    def test_cloudflare_used_up_closes_every_cloudflare_model_until_00_utc(self):
        used = (429, {"errors": [{"code": 4006, "message": "you have used up your daily free allocation of 10,000 neurons"}]})
        b, _, _ = make(env={"CLOUDFLARE_API_TOKEN": "c", "CLOUDFLARE_ACCOUNT_ID": "a", "KL_LOCAL_URL": "https://w"},
                       models_call=Fake([("POST", r".", used)]))
        with mock.patch.object(models, "now_utc", lambda: NOW):
            b.models.ask([{"role": "user", "content": "x"}], only=["glm-cf"])
            cool = b.models._day()["cool"]
            for name in ("@cf/zai-org/glm-4.7-flash", "@cf/openai/gpt-oss-120b", "local"):
                self.assertEqual(cool.get(name), "2026-12-26T00:01:00Z", name)  # 05:31 IST, not 24 hours later

    def test_a_model_on_this_machine_spends_no_cloudflare_day(self):  # CI's llama-server; the server's slot is Workers AI
        cfg = json.load(open("config.json"))
        on_box = models.Models(cfg, {"KL_LOCAL_URL": "http://127.0.0.1:8088"}, {}, call=lambda *a, **k: None)
        backup = models.Models(cfg, {"KL_LOCAL_URL": "https://brain-watch.example.workers.dev"}, {}, call=lambda *a, **k: None)
        self.assertEqual(S.bills(on_box.models["local"]), "KL_LOCAL_URL")
        self.assertEqual(S.bills(backup.models["local"]), "CLOUDFLARE_API_TOKEN")

    def test_next_reset_on_each_clock(self):
        self.assertEqual(models.next_reset({}, NOW), 19 * 60 + 1)                      # 00:00 UTC
        self.assertEqual(models.next_reset({"resets": "pacific"}, NOW), 3 * 60 + 1)     # 08:00 UTC = midnight Pacific


class CustomerOrders(unittest.TestCase):
    """2 Jan 2027: room kept for paid Map Story videos; Akhil's questions always get through."""
    def test_same_numbers_as_the_agents(self):
        import importlib.util, os
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agents", "quota_share.py")
        spec = importlib.util.spec_from_file_location("agents_quota_share", path)
        q = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(q)
        self.assertEqual((S.PER_ORDER, S.SPARE, S.RELEASE_HOURS, S.LOAD_URL, S.LOAD_KEY_ENV, S.CF_DAY, S.CF_GUESS),
                         (q.PER_ORDER, q.SPARE, q.RELEASE_HOURS, q.LOAD_URL, q.LOAD_KEY_ENV, q.CF_DAY, q.CF_GUESS))
        self.assertEqual({k: v for k, v in S.NEURONS.items() if k in q.NEURONS}, q.NEURONS)

    def test_background_jobs_leave_room_for_open_orders_plus_one_and_akhil_always_gets_through(self):
        s = shared({"t.json": team({"GROQ_API_KEY|openai/gpt-oss-120b": 1}, {"GROQ_API_KEY|openai/gpt-oss-120b": [100_000, 0, 0]})})
        keep = S.PER_ORDER["GROQ_API_KEY|openai/gpt-oss-120b"][1]
        s.kept = 1
        self.assertEqual(s.room(GQ, own(), quick=False), 100_000 < (200_000 - keep) * 0.85)
        s.kept = 3   # two open orders plus one
        self.assertEqual(s.room(GQ, own(), quick=False), 100_000 < (200_000 - 3 * keep) * 0.85)
        self.assertTrue(s.room(GQ, own(), quick=True))

    def test_open_count_from_the_site_and_released_before_the_reset(self):
        fake = Fake([("GET", r"map-story/api/load", (200, {"open": 2})), ("GET", r"contents/00-hq/agents/usage", (200, []))])
        s = S.Shared({"MS_LOAD_KEY": "k"}, call=fake, clock=lambda: NOW)
        s.refresh()
        self.assertEqual(s.kept, 3)
        late = S.Shared({"MS_LOAD_KEY": "k"}, call=fake, clock=lambda: NOW.replace(hour=22))
        late.refresh()
        self.assertEqual(late.kept, 2)
        down = S.Shared({}, call=Fake([("GET", r"contents/00-hq/agents/usage", (200, []))]), clock=lambda: NOW)
        down.refresh()
        self.assertEqual(down.kept, S.SPARE)
        nokey = S.Shared({}, call=fake, clock=lambda: NOW)   # no key: the private count is not asked for, SPARE stays
        nokey.refresh()
        self.assertEqual(nokey.kept, S.SPARE)

    def test_the_key_goes_in_the_header(self):
        seen = []
        def call(method, url, headers=None, body=None, timeout=30, tries=3, raw=False):
            seen.append((url, dict(headers or {})))
            return (200, {"open": 0}) if "load" in url else (200, [])
        S.Shared({"MS_LOAD_KEY": "secret-value"}, call=call, clock=lambda: NOW).refresh()
        self.assertEqual([h for u, h in seen if "load" in u][0]["x-kalpa-key"], "secret-value")

    def test_cloudflare_keeps_a_whole_video_and_the_log_says_so_once(self):
        import io, contextlib
        s = shared({"t.json": team({"CLOUDFLARE_API_TOKEN|@cf/openai/gpt-oss-120b": 18})})   # 6,480 neurons
        s.kept = 1
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertFalse(s.room(CFM, own(cf=1000), quick=False))   # 7,480 >= (10,000 - 1,800) x 0.85 = 6,970
            self.assertFalse(s.room(CFM, own(cf=1000), quick=False))
        self.assertEqual(err.getvalue().count("kept for customer orders"), 1)
        s.kept = 0
        self.assertTrue(s.room(CFM, own(cf=1000), quick=False))        # 7,480 < 8,500 with no order to keep room for


if __name__ == "__main__":
    unittest.main()
