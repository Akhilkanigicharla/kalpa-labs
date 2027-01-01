#!/usr/bin/env python3
"""Tests for parked.py: which left-over branch is taken up, which waits, which goes. A fake GitHub, no network."""
import datetime as dt, os, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import autoship as A  # noqa: E402
import build_tasks as B  # noqa: E402
import parked as K  # noqa: E402

POL = B.profile(A.load(A.POLICY), {"kind": B.KIND})


def ago(hours):
    return A.iso(A.now() - dt.timedelta(hours=hours))


class Hub:
    """branches = {id: (run status, conclusion, age in hours, failed jobs)}; run status None = never checked."""
    def __init__(self, **branches):
        self.b, self.gone = {k.replace("_", "-"): v for k, v in branches.items()}, []

    def get(self, path, token):
        if "matching-refs" in path:
            return [{"ref": f"refs/heads/autoship/{i}", "object": {"sha": i}} for i in self.b]
        i = next(i for i in self.b if i in path)
        status, end, age, jobs = self.b[i]
        if "/git/commits/" in path:
            return {"message": "Autoship: x\n\nAutoship-Id: T-1\n\nAutoship-Model: lab/coder", "committer": {"date": ago(age)}}
        if path.split("?")[0].endswith("/jobs"):
            return {"jobs": [{"name": j, "conclusion": "failure"} for j in jobs]}
        return {"workflow_runs": [{"id": i, "head_sha": i, "path": ".github/workflows/" + wf, "created_at": ago(age),
                                   "status": status, "conclusion": end} for wf in POL["gates"]["workflows"]] if status else []}

    def req(self, method, path, token, body=None):
        self.gone.append(path.rsplit("autoship/", 1)[1])


class Parked(unittest.TestCase):
    def run_it(self, hub, *ids, **kw):
        self.q = {"items": [{"id": i, "kind": B.KIND, "status": "ready", "tries": 0, "coder_model": "other", "files": [], **kw} for i in ids]}
        with mock.patch.object(A, "red_elsewhere", lambda *a: {}):
            return K.resume({"GITHUB_TOKEN": "t"}, self.q, POL, hub.get, hub.req)

    def test_checks_that_passed_late_go_straight_to_the_review_with_the_real_writer(self):
        hub = Hub(T_1=("completed", "success", 2, []))
        it, sha, model = self.run_it(hub, "T-1")
        self.assertEqual((it["id"], sha, model, it["status"], it["tries"], hub.gone), ("T-1", "T-1", "lab/coder", "coded", 1, []))

    def test_running_checks_wait_and_another_task_is_built(self):
        hub = Hub(T_1=("in_progress", None, 2, []))
        self.assertIsNone(self.run_it(hub, "T-1", "T-2"))
        self.assertEqual((A.pick_next(self.q)["id"], hub.gone), ("T-2", []))

    def test_only_one_is_taken_up_and_the_next_stays(self):
        hub = Hub(T_1=("completed", "success", 2, []), T_2=("completed", "success", 1, []))
        self.assertEqual(self.run_it(hub, "T-1", "T-2")[0]["id"], "T-1")
        self.assertEqual((self.q["items"][1]["parked"], hub.gone), ("T-2", []))

    def test_failed_checks_use_a_try_say_why_and_free_the_task(self):
        hub = Hub(T_1=("completed", "failure", 2, ["design"]))
        self.assertIsNone(self.run_it(hub, "T-1", parked="T-1"))
        it = self.q["items"][0]
        self.assertEqual((it["tries"], it["status"], "design" in it["why_status"], it.get("parked"), hub.gone), (1, "ready", True, None, ["T-1"]))

    def test_second_failure_ends_it(self):
        self.run_it(Hub(T_1=("completed", "failure", 2, ["design"])), "T-1", tries=1)
        self.assertEqual(self.q["items"][0]["status"], "failed")

    def test_never_checked_stopped_or_a_day_old_is_built_again(self):
        for state in ((None, None, 1, []), ("completed", "cancelled", 1, []), ("queued", None, 30, [])):
            hub = Hub(T_1=state)
            self.assertIsNone(self.run_it(hub, "T-1", parked="T-1"))
            self.assertEqual((hub.gone, A.pick_next(self.q)["id"]), (["T-1"], "T-1"), state)

    def test_a_branch_whose_task_is_over_goes(self):
        hub = Hub(T_9=("completed", "success", 1, []))
        self.assertIsNone(self.run_it(hub, "T-1"))
        self.assertEqual(hub.gone, ["T-9"])

    def test_a_full_day_keeps_it_for_tomorrow(self):
        hub = Hub(T_1=("completed", "success", 1, []))
        with mock.patch.object(A, "merges_on", lambda *a: 99):
            self.assertIsNone(self.run_it(hub, "T-1"))
        self.assertEqual((self.q["items"][0]["parked"], hub.gone), ("T-1", []))

    def test_a_timeout_keeps_the_branch_and_costs_no_try(self):
        q = {"items": [{"id": "T-1", "kind": B.KIND, "status": "coded", "tries": 1}]}
        a = mock.Mock(id="T-1", ref="autoship/T-1", sha="abc", reuse=False)
        with mock.patch.multiple(A, load=lambda p, d=None: POL if p == A.POLICY else q, save=lambda p, d: None, policy_for=lambda i: {**POL, "gates": {"workflows": [], "wait_minutes": 0}}):
            self.assertEqual(A.cmd_wait(a, {"GITHUB_TOKEN": "t"}, sleep=lambda s: None), 1)
            self.assertEqual((q["items"][0]["parked"], q["items"][0]["tries"], K.main(["kept", "T-1"], {})), ("abc", 0, 0))


if __name__ == "__main__":
    unittest.main()
