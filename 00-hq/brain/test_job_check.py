#!/usr/bin/env python3
"""The brain's job check (job_check.py, jobs_watch.py; 25 Dec 2026: GitHub ran the marketing job 4 of ~36 times on 24 Dec
and nothing noticed). Planned slots from every clock, real runs from GitHub, one verdict per job, a Telegram line only
when something is wrong, and every scheduled workflow in the repo is read, so a new one is watched the day it lands."""
import glob, json, os, re, tempfile, unittest
from datetime import datetime, timedelta, timezone

import job_check as J
import jobs_watch as W
from testkit import make

U = lambda d, h, m=0: datetime(2026, 12, d, h, m, tzinfo=timezone.utc)  # noqa: E731
WF = os.path.join(J.ROOT, ".github", "workflows")


def run(at, event="schedule", conclusion="success", status="completed"):
    return {"created_at": at.strftime("%Y-%m-%dT%H:%M:%SZ"), "event": event, "status": status, "conclusion": conclusion,
            "html_url": "u"}


class Cron(unittest.TestCase):
    def test_fields(self):
        self.assertTrue(J.cron_match("4,19,34,49 * * * *", U(25, 3, 19)))
        self.assertFalse(J.cron_match("4,19,34,49 * * * *", U(25, 3, 20)))
        self.assertTrue(J.cron_match("15,45 1-17 * * *", U(25, 17, 45)) and not J.cron_match("15,45 1-17 * * *", U(25, 18, 15)))
        self.assertTrue(J.cron_match("50 1-15/2 * * *", U(25, 3, 50)) and not J.cron_match("50 1-15/2 * * *", U(25, 4, 50)))
        self.assertTrue(J.cron_match("17 2 * * 1", datetime(2026, 12, 28, 2, 17, tzinfo=timezone.utc)))  # a Monday
        self.assertFalse(J.cron_match("17 2 * * 1", U(25, 2, 17)))                                     # a Friday
        self.assertTrue(J.cron_match("5 22,23 * * 0", datetime(2026, 12, 27, 22, 5, tzinfo=timezone.utc)))  # Sunday = 0
        self.assertTrue(J.cron_match("17 3 2 * *", datetime(2027, 1, 2, 3, 17, tzinfo=timezone.utc)))

    def test_every_scheduled_workflow_in_the_repo_is_read(self):
        """A workflow with a schedule that the check cannot read would be watched by nobody: this fails first."""
        crons = J.workflow_crons()
        for path in glob.glob(os.path.join(WF, "*.yml")):
            lines = re.findall(r"^\s*-\s*cron:", open(path, encoding="utf-8").read(), re.M)
            if lines:
                name = os.path.basename(path)
                self.assertEqual(len(crons.get(name, [])), len(lines), f"{name}: a cron line the job check cannot read")
                for e in crons[name]:
                    J.cron_match(e, U(25, 0))  # every expression parses
        self.assertIn("map-story-orders.yml", crons)

    def test_every_timer_job_is_a_real_workflow(self):
        start = U(25, 0)
        for wf in J.planned(start, start + timedelta(days=7), {}, J.due):
            self.assertTrue(os.path.exists(os.path.join(WF, wf)), f"the Oracle timer starts {wf}, which has no file")


class Verdict(unittest.TestCase):
    NOW = U(25, 12)

    def test_slots_from_two_clocks_minutes_apart_are_one(self):
        plan = J.planned(U(25, 3), U(25, 4), {"deals.yml": ["30 3 * * *"]}, lambda t: ["deals.yml"] if (t.hour, t.minute) == (3, 35) else [])
        self.assertEqual(plan["deals.yml"]["slots"], [U(25, 3, 30)])
        self.assertEqual(plan["deals.yml"]["clocks"], {"github-cron", "oracle-timer"})

    def test_on_time_late_missed(self):
        slots = [U(25, 4), U(25, 6), U(25, 8), U(25, 10)]
        runs = [run(U(25, 4, 3)), run(U(25, 7, 30)), run(U(25, 10, 1), event="pull_request")]  # a PR run serves no slot
        r = J.verdict(slots, runs, self.NOW)
        self.assertEqual((r["on_time"], r["late"], r["missed"], r["state"]), (1, 1, 2, "late"))  # 07:30 is 90 min late
        self.assertEqual(r["missed_slots"], ["2026-12-25T08:00Z", "2026-12-25T10:00Z"])

    def test_works_failing_silent(self):
        slots = [U(25, h) for h in range(6, 11)]
        self.assertEqual(J.verdict(slots, [run(s + timedelta(minutes=4)) for s in slots], self.NOW)["state"], "works")
        bad = [run(s + timedelta(minutes=4), conclusion="failure") for s in slots]
        self.assertEqual(J.verdict(slots, bad, self.NOW)["state"], "failing")
        self.assertEqual(J.verdict(slots, [], self.NOW)["state"], "silent")
        self.assertEqual(J.verdict([U(25, 11, 30)], [], self.NOW)["planned"], 0)  # still inside its hour: not judged

    def test_telegram_only_when_something_is_wrong(self):
        self.assertEqual(J.telegram_line({"a.yml": {"state": "works"}, "b.yml": {"state": "not due"}}), "")
        line = J.telegram_line({"map-story-orders.yml": {"state": "late"}, "x.yml": {"state": "silent"}})
        self.assertEqual(line, "Job check: 1 silent: x; 1 late: map-story-orders. Details with /jobs.")


class FakeGH:
    """GitHub as the brain sees it: run lists per workflow, and the workflow list."""
    def __init__(self, runs, states=None):
        self.runs, self.states = runs, states or {}

    def get(self, path):
        if path.startswith("/actions/workflows?"):
            return {"workflows": [{"path": f".github/workflows/{w}", "state": s} for w, s in self.states.items()]}
        wf = re.match(r"/actions/workflows/([\w.-]+)/runs", path).group(1)
        return {"workflow_runs": self.runs.get(wf, [])}


class InTheBrain(unittest.TestCase):
    def test_brain_checks_keeps_the_result_starts_only_safe_jobs_and_tells_akhil(self):
        b, gh_call, tg = make()
        b.st.dir = tempfile.mkdtemp()
        now = U(25, 14, 35)  # 20:05 IST
        crons = {"smoke.yml": ["0 */4 * * *"], "map-story-orders.yml": ["4,19,34,49 * * * *"], "agents.yml": ["20,50 * * * *"]}
        runs = {"agents.yml": [run(U(25, h, m) + timedelta(minutes=1)) for h in range(2, 15) for m in (20, 50)]}
        started = []
        b.gh.dispatch = lambda wf, **kw: started.append(wf)
        orig = J.workflow_crons
        J.workflow_crons = lambda folder=None, gh=None: crons
        try:
            out = W.run(b, gh=FakeGH(runs, {"smoke.yml": "active"}), now=now, timer=lambda t: [])
        finally:
            J.workflow_crons = orig
        self.assertEqual(started, ["smoke.yml"])  # Map Story orders is never-touch: reported, never started by the brain
        saved = json.load(open(os.path.join(b.st.dir, "jobs-2026-12-25-pm.json")))
        self.assertEqual(saved["jobs"]["agents.yml"]["state"], "works")
        self.assertEqual(saved["jobs"]["map-story-orders.yml"]["state"], "silent")
        sent = [c for c in tg.calls if c[1].endswith("/sendMessage")]
        self.assertIn("map-story-orders", sent[-1][2]["text"])
        self.assertIn("I started again: smoke", sent[-1][2]["text"])
        self.assertTrue(out["told"])
        self.assertIn("need a look", W.text(b))

    def test_brain_reads_go_through_its_policy(self):
        b, _, _ = make()
        b.gh.policy.check_read(f"/repos/{b.gh.r}/actions/workflows?per_page=100")  # the workflow list is on the read list
        b.gh.policy.check_read(f"/repos/{b.gh.r}/actions/workflows/smoke.yml/runs?per_page=100&page=1&created=%3E%3D2026-12-25T00:00:00Z")
        b.gh.policy.check_read(f"/repos/{b.gh.r}/contents/.github/workflows/smoke.yml?ref=main")


if __name__ == "__main__":
    unittest.main()
