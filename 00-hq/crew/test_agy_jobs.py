#!/usr/bin/env python3
"""Tests for agy_jobs.py: Google's own answer forms, no network, no model. Run: python3 00-hq/crew/test_agy_jobs.py"""
import copy, datetime as dt, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("autoship", "brain", "agents")]
import agy_jobs as J, autoship as A, open_work as W  # noqa: E402

NOW = dt.datetime(2026, 12, 31, 12, 0, tzinfo=dt.timezone.utc)
# the form of a real `agy usage --json` answer (agy 1.5.22, 8 Dec 2026)
USAGE = {"status": "SUCCESS", "command": {"name": "usage", "data": {"groups": [
    {"name": "Gemini Models", "buckets": [
        {"id": "gemini-weekly", "window": "weekly", "remaining_fraction": 0.44, "reset_time": "2027-01-04T07:58:22Z"},
        {"id": "gemini-5h", "window": "5h", "remaining_fraction": 1, "reset_time": "2026-12-31T16:00:00Z"}]},
    {"name": "Claude and GPT models", "buckets": [
        {"id": "3p-weekly", "window": "weekly", "remaining_fraction": 0, "reset_time": "2027-01-02T00:00:00Z"},
        {"id": "3p-5h", "window": "5h", "disabled": True, "remaining_fraction": 1}]}]}}}
SPEC = {"title": "Say it in words", "why": "A code means nothing to a reader", "change": "Replace the code with one sentence", "world": "b4",
        "files": [], "new_files": ["04-extensions/tests/test_words.py"], "read": [], "check": ["python3 04-extensions/tests/test_words.py"]}


def usage(bucket, **kw):
    u = copy.deepcopy(USAGE)
    u["command"]["data"]["groups"][0]["buckets"][bucket].update(kw)
    return u


def door(state="open", minutes=5, **kw):
    return {"state": state, "at": (NOW - dt.timedelta(minutes=minutes)).isoformat(), **kw}


def job(i="J1", waits="builder", **kw):
    return {"id": i, "title": "t", "next": ["x"], "waits": waits, "status": "open", "spec": SPEC, "touched": "2026-12-31T11:00:00+00:00", "at": "2026-12-25", **kw}


class Room(unittest.TestCase):
    def test_reads_googles_answer_and_ignores_the_other_companies_models(self):
        self.assertEqual(J.room(USAGE, now=NOW + dt.timedelta(days=2)), (True, {"weekly": 0.44, "5h": 1.0}, None))

    def test_akhils_share_is_left_and_the_later_reset_counts(self):
        ok, left, until = J.room(usage(0, remaining_fraction=0.25))
        self.assertEqual((ok, until.isoformat()), (False, "2027-01-04T07:58:22+00:00"))
        self.assertTrue(J.room(usage(0, remaining_fraction=0.26), now=NOW + dt.timedelta(days=3))[0])
        ok, _, until = J.room(usage(1, remaining_fraction=0.1), now=NOW + dt.timedelta(days=3))
        self.assertEqual((ok, until.hour), (False, 16))

    def test_the_week_is_spread_so_it_is_not_gone_in_two_days(self):
        reset = NOW + dt.timedelta(days=7)
        def at(left, days):
            return J.room(usage(0, remaining_fraction=left, reset_time=reset.isoformat()), now=NOW + dt.timedelta(days=days))
        self.assertTrue(at(1, 0)[0])
        self.assertTrue(at(0.90, 0)[0])                      # inside the first day's seventh
        ok, _, until = at(0.70, 0)                           # 40% of our part gone on day one: wait
        self.assertFalse(ok)
        self.assertAlmostEqual((until - NOW).total_seconds() / 86400, 1.8, places=3)
        self.assertTrue(at(0.70, 1.81)[0])
        self.assertTrue(at(0.30, 6)[0])                      # the last day may use what is left of our part
        self.assertFalse(at(0.25, 6.9)[0])

    def test_a_form_we_do_not_know_is_no_permission(self):
        for bad in ({}, [], None, {"command": {"data": {"groups": []}}}, usage(0, window="monthly"), usage(0, remaining_fraction=None)):
            self.assertFalse(J.room(bad)[0], bad)


class Outcome(unittest.TestCase):
    def test_every_ending(self):
        ok = json.dumps({"status": "SUCCESS", "response": "Changed one line."})
        self.assertEqual(J.outcome(ok, "", 0), ("ok", "Changed one line."))
        self.assertEqual(J.outcome(json.dumps({"status": "ERROR", "error": "You have exhausted your weekly quota"}), "", 1)[0], "no_room")
        self.assertEqual(J.outcome("", "Error: authentication required. Run agy login", 1)[0], "signed_out")
        self.assertEqual(J.outcome("", "crash", 1), ("failed", "crash"))
        self.assertEqual(J.outcome("", "", 0)[0], "failed")
        self.assertEqual(J.outcome("[]", "", 0)[0], "failed")
        self.assertEqual(J.outcome(json.dumps({"status": "WAITING"}), "", 0)[0], "failed")
        self.assertEqual(J.outcome(json.dumps({"status": "SUCCESS", "response": "The page now says when the quota is used up"}), "", 0)[0], "ok")


class Problems(unittest.TestCase):
    pol = A.load(A.POLICY)

    def test_what_may_go_out(self):
        self.assertEqual(J.problems(job(), self.pol, A.ROOT), [])
        self.assertTrue(J.problems(job(spec=None), self.pol, A.ROOT))
        self.assertTrue(J.problems(job(spec={**SPEC, "check": []}), self.pol, A.ROOT))
        self.assertIn("out of scope", str(J.problems(job(spec={**SPEC, "new_files": ["00-hq/site/pay.py"]}), self.pol, A.ROOT)))
        self.assertIn("in the text", str(J.problems(job(spec={**SPEC, "why": "ask ravi" + "@" + "shop.in"}), self.pol, A.ROOT)))

    def test_more_lines_than_the_builder_and_the_builders_own_rules_stay(self):
        before = copy.deepcopy(self.pol)
        self.assertEqual(J.policy(self.pol)["build"]["limits"]["max_lines"], 1200)
        self.assertEqual(self.pol, before)
        self.assertEqual(J.policy(self.pol)["build"]["forbidden"], before["build"]["forbidden"])


class Route(unittest.TestCase):
    def go(self, jobs, d, queue=None):
        return [(i, to) for i, to, _ in J.route(jobs, d, NOW, queue)]

    def test_with_room_a_few_builder_jobs_go_in_and_the_failed_ones_first(self):
        jobs = [job(f"J{n}", at=f"2026-12-2{n}") for n in range(1, 6)]
        self.assertEqual(self.go(jobs, door(), {"T-J4": "rejected", "T-J1": "merged", "T-J2": "coded"}), [("J4", J.ME), ("J5", J.ME), ("J3", J.ME)])
        self.assertEqual(self.go(jobs + [job("K", J.ME), job("L", J.ME)], door()), [("J5", J.ME)])

    def test_nothing_goes_in_when_the_door_is_shut_or_silent(self):
        for d in (None, {}, door("no_room"), door("signed_out"), door("off"), door("old_version"), {"state": "paused"}, door(minutes=101)):
            self.assertEqual(self.go([job()], d), [], d)
            self.assertEqual(self.go([job(waits=J.ME)], d), [("J1", "builder")], d)

    def test_the_next_worker(self):
        held = job(waits=J.ME)
        self.assertEqual(self.go([held], door()), [])
        self.assertEqual(self.go([held], door("no_room"), {"T-J1": "rejected"}), [("J1", "claude")])
        self.assertEqual(self.go([job(waits=J.ME, spec=None)], door("no_room")), [("J1", "claude")])
        self.assertEqual(self.go([{**held, "tries": 2}], door()), [("J1", "builder")])
        self.assertEqual(self.go([{**held, "given": "2026-12-31T05:00:00+00:00"}], door()), [("J1", "builder")])
        self.assertEqual(self.go([held], door(), {"T-J1": "merged"}), [("J1", "builder")])

    def test_answered_jobs_other_peoples_jobs_and_unplanned_ones_stay(self):
        self.assertEqual(self.go([job(waits=J.ME, pr=9), job(pr=9), job(waits="claude"), job(waits="akhil"), job(waits="team"), job(spec=None)], door()), [])

    def test_a_tried_job_never_comes_back_in_an_untried_one_may(self):
        inside = J.moved(job(), J.ME, "room", NOW)
        self.assertEqual((inside["waits"], "back" in inside), (J.ME, False))
        for tried, again in ({"tries": 1}, []), ({}, [("J1", J.ME)]):
            back = J.moved({**inside, **tried}, "builder", "Antigravity's limit is used up", NOW)
            self.assertNotIn("given", back)
            self.assertEqual(self.go([back], door()), again)
        self.assertEqual(self.go([J.moved(inside, "builder", "no answer in 6 hours", NOW)], door()), [])

    def test_a_job_being_built_is_left_alone_until_it_is_clearly_dead(self):
        busy = job(waits=J.ME, tries=2, running="2026-12-31T11:30:00+00:00")
        self.assertEqual(self.go([busy], door("no_room")), [])
        self.assertEqual(self.go([{**busy, "running": "2026-12-31T10:00:00+00:00"}], door("no_room")), [("J1", "builder")])


class Shared(unittest.TestCase):
    """The real list on a real git server in a temporary folder: Antigravity runs dry and every job is back with the next worker."""
    def test_the_company_carries_on(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(W.time, "sleep"):
            for a in (["init", "-q", "--bare", "-b", "main", f"{t}/hub.git"], ["clone", "-q", f"{t}/hub.git", f"{t}/a"]):
                subprocess.run(["git", *a], check=True, capture_output=True)
            root = f"{t}/a"
            for i in ("J1", "J2"):
                W.write(root, i + ".json", lambda old, i=i: job(i), "x")
            W.write(root, J.DOOR, lambda old: door(), "door")
            self.assertEqual(len(J.run_route(root, W, NOW)), 2)
            self.assertEqual({j["waits"] for j in W.items(root)}, {J.ME})
            W.write(root, J.DOOR, lambda old: door("no_room"), "door")
            J.run_route(root, W, NOW)
            self.assertEqual({(j["waits"], j["moved"]) for j in W.items(root)}, {("builder", "Antigravity's limit is used up")})
            W.write(root, J.DOOR, lambda old: door(), "door")
            self.assertEqual(len(J.run_route(root, W, NOW)), 2)     # room again: untried jobs may go in again
            self.assertEqual(len(J.run_route(root, W, NOW, paused=True)), 2)
            self.assertEqual({j["waits"] for j in W.items(root)}, {"builder"})

    def test_what_became_of_its_drafts(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(W.time, "sleep"):
            for a in (["init", "-q", "--bare", "-b", "main", f"{t}/hub.git"], ["clone", "-q", f"{t}/hub.git", f"{t}/a"]):
                subprocess.run(["git", *a], check=True, capture_output=True)
            root = f"{t}/a"
            for n in (1, 2, 3):
                W.write(root, f"J{n}.json", lambda old, n=n: job(f"J{n}", J.ME, pr=n), "x")
            pulls = {1: {"state": "closed", "merged_at": "x"}, 2: {"state": "closed", "merged_at": None}, 3: {"state": "open"}}
            self.assertEqual(len(J.run_route(root, W, NOW, pull=pulls.get)), 2)
            left = {j["id"]: (j["waits"], j.get("pr"), "back" in j) for j in W.items(root)}
            self.assertEqual(left, {"J2": ("claude", None, True), "J3": (J.ME, 3, False)})


if __name__ == "__main__":
    unittest.main()
