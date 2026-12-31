"""Repeat-draft brake (31 Dec 2026): with KL_REVIEW_BRAKE=1 one fresh job is skipped when the same job already has an
unread draft, was rejected the last two times, or came back empty. A whole team is never paused. Off by default.
No network and no model: the last tests run runner.main on a throw-away queue folder with the model call made to fail."""
import contextlib, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import review_brake as B
import runner as R


def queue(reviews, *jobs):
    """`reviews` drafts waiting unread, then the given jobs."""
    return [{"id": f"r{i}", "status": "review", "priority": "P1", "title": "draft"} for i in range(reviews)] + list(jobs)


ON = {"KL_REVIEW_BRAKE": "1"}
NO_FILE = lambda task: None  # noqa: E731  these tests never read the real knowledge folder


def draft(tid, status="review", **more):
    return {"id": tid, "status": status, "priority": "P1", "title": "draft " + tid, **more}


def todo(tid, **more):
    return {"id": tid, "status": "todo", "priority": "P1", "title": "job " + tid, "created": "2026-12-31", **more}


class Switch(unittest.TestCase):
    def test_off_by_default_and_for_any_value_that_is_not_a_number_above_0(self):
        q = [draft("M-post-2026w52-reel"), todo("M-post-2026w52-reel-r2")]
        for off in ({}, {"KL_REVIEW_BRAKE": ""}, {"KL_REVIEW_BRAKE": "0"}, {"KL_REVIEW_BRAKE": "off"}, {"KL_REVIEW_BRAKE": "-1"}):
            self.assertEqual(B.held(q, off, NO_FILE), [], off)
            self.assertEqual(B.runnable(q, off, NO_FILE), q)
            self.assertIsNone(B.hold_line(q, "marketing", off, NO_FILE))

    def test_on_for_1_or_more(self):
        for on in ("1", " 1 ", "10"):
            self.assertTrue(B.on({"KL_REVIEW_BRAKE": on}), on)


class SameJob(unittest.TestCase):
    def test_rounds_and_run_dates_are_the_same_job_and_a_new_week_is_not(self):
        self.assertEqual(B.job("M-b3-tracker-2026w52-reel-r3"), B.job("M-b3-tracker-2026w52-reel"))
        self.assertEqual(B.job("R-legal-pages-terms-20261231"), B.job("R-legal-pages-terms-20261217"))
        self.assertNotEqual(B.job("M-b3-tracker-2026w52-reel"), B.job("M-b3-tracker-2026w51-reel"))
        self.assertNotEqual(B.job("M-b3-tracker-2026w52-reel"), B.job("M-b3-tracker-2026w52-copy"))
        self.assertEqual(B.job("K176"), "K176")


class Brake(unittest.TestCase):
    def test_a_whole_team_is_never_paused(self):
        q = queue(500, todo("M-new-2026w53-copy"), todo("M-other-2026w53-reel"))  # 500 unread drafts of OTHER jobs
        self.assertEqual(B.held(q, ON, NO_FILE), [])
        self.assertEqual(B.runnable(q, ON, NO_FILE), q)
        self.assertIsNone(B.hold_line(q, "marketing", ON, NO_FILE))

    def test_skips_only_the_job_that_already_has_an_unread_draft(self):
        q = [draft("M-post-2026w52-reel"), todo("M-post-2026w52-reel-r2"), todo("M-post-2026w53-reel"), todo("M-new-copy")]
        self.assertEqual([(t["id"], r) for t, r in B.held(q, ON, NO_FILE)], [("M-post-2026w52-reel-r2", "unread")])
        self.assertEqual([t["id"] for t in B.runnable(q, ON, NO_FILE) if t["status"] == "todo"], ["M-post-2026w53-reel", "M-new-copy"])
        line = B.hold_line(q, "marketing", ON, NO_FILE)
        for part in ("marketing", "skipped 1 job", "M-post-2026w52-reel-r2 (unread)", "KL_REVIEW_BRAKE=0"):
            self.assertIn(part, line)
        self.assertNotIn("\n", line)

    def test_a_rewrite_round_is_never_blocked_by_the_round_it_replaces(self):
        q = [draft("M-post-2026w52-copy", stage="copy-r1-old"), todo("M-post-2026w52-copy-r2", stage="copy")]
        self.assertEqual(B.held(q, ON, NO_FILE), [])  # swarm.rewrite marked round 1 as replaced: it is history
        q[0]["stage"] = "copy"
        self.assertEqual([r for _, r in B.held(q, ON, NO_FILE)], ["unread"])

    def test_skips_a_job_rejected_the_last_two_times_but_not_after_one_good_draft(self):
        bad = [draft("R-x-20261229", "rejected", updated="2026-12-29"), draft("R-x-20261230", "rejected", updated="2026-12-30")]
        self.assertEqual([r for _, r in B.held(bad + [todo("R-x-20261231")], ON, NO_FILE)], ["failing"])
        ok = bad + [draft("R-x-20261230b", "done", updated="2026-12-30T12")]
        self.assertEqual(B.held(ok[:1] + [todo("R-x-20261231")], ON, NO_FILE), [])  # one rejection is not a pattern
        mended = [bad[0], draft("R-x-20261228", "rejected", updated="2026-12-28"), draft("R-x-20261230", "done", updated="2026-12-30")]
        self.assertEqual(B.held(mended + [todo("R-x-20261231")], ON, NO_FILE), [])  # the newest one passed

    def test_skips_a_job_whose_last_draft_came_back_empty(self):
        q = [draft("K176", "done", updated="2026-12-20"), todo("K176-r2"), todo("K200")]
        hollow = lambda task: "Section not found. The file was not provided."  # noqa: E731
        full = lambda task: "A real answer. " * 60  # noqa: E731
        self.assertEqual([(t["id"], r) for t, r in B.held(q, ON, hollow)], [("K176-r2", "empty")])
        self.assertEqual(B.held(q, ON, full), [])
        self.assertEqual(B.held(q, ON, NO_FILE), [])  # no file to read: the job runs

    def test_empty_means_short_or_says_twice_that_files_were_missing(self):
        self.assertTrue(B.empty("too short"))
        self.assertTrue(B.empty("x" * 600 + " file not found " + "y" * 600 + " could not find the page"))
        self.assertFalse(B.empty("x" * 600 + " one link was not found " + "y" * 600))
        self.assertFalse(B.empty(None))

    def test_p0_retries_and_held_drafts_always_run(self):
        q = [draft("J"), todo("J-r2", priority="P0"), todo("J-r3", tries=1), todo("J-r4", vigil_notes="fix the price"),
             todo("J-r5", held_draft=["text", "model"]), todo("J-r6")]
        self.assertEqual([t["id"] for t, _ in B.held(q, ON, NO_FILE)], ["J-r6"])

    def test_the_queue_is_never_changed(self):
        q = [draft("J"), todo("J-r2"), todo("other", priority="P0")]
        before = json.dumps(q, sort_keys=True)
        B.held(q, ON, NO_FILE), B.runnable(q, ON, NO_FILE), B.hold_line(q, "marketing", ON, NO_FILE)
        self.assertEqual(json.dumps(q, sort_keys=True), before)
        self.assertTrue(all(a is b for a, b in zip(B.runnable(q, {}, NO_FILE), q)))  # same task objects


class Run(unittest.TestCase):
    """The hook in runner.main, on a throw-away queue folder."""

    def setUp(self):
        self.keep = (R.TASKS, R.work, R.save_usage, os.environ.get("KL_REVIEW_BRAKE"))
        self.dir = tempfile.TemporaryDirectory()
        R.TASKS, R.save_usage, self.ran = self.dir.name, lambda world: None, []
        os.environ.pop("KL_REVIEW_BRAKE", None)

        def no_model(task, env, **kw):  # stands in for the model call: records the job, answers like a dead pool
            self.ran.append(task["id"])
            return None
        R.work = no_model

    def tearDown(self):
        R.TASKS, R.work, R.save_usage, old = self.keep
        os.environ.pop("KL_REVIEW_BRAKE", None)
        if old is not None:
            os.environ["KL_REVIEW_BRAKE"] = old
        R.USAGE.clear(); R.RUN_SKIP.clear()
        self.dir.cleanup()

    def run_world(self, q, **env):
        path = os.path.join(R.TASKS, "marketing.json")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(q) + "\n")  # not the runner's own layout, so any rewrite shows
        os.environ.update(env)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = R.main(["--world", "marketing", "--max", "3"])
        with open(path, encoding="utf-8") as fh:
            return code, out.getvalue(), fh.read() == json.dumps(q) + "\n"

    def test_a_skipped_job_says_why_once_and_the_rest_of_the_team_runs(self):
        code, out, _ = self.run_world([draft("M-post-2026w52-reel"), todo("M-post-2026w52-reel-r2"), todo("M-new-copy")],
                                      KL_REVIEW_BRAKE="1")
        self.assertEqual((code, self.ran), (0, ["M-new-copy"]))  # the stand-in model answers nothing, so one job is tried
        self.assertEqual(out.count("repeat-draft brake"), 1)
        self.assertIn("M-post-2026w52-reel-r2 (unread)", out)

    def test_when_every_fresh_job_is_a_repeat_the_run_exits_0_and_leaves_the_file_alone(self):
        code, out, untouched = self.run_world([draft("J"), todo("J-r2")], KL_REVIEW_BRAKE="1")
        self.assertEqual((code, self.ran, untouched), (0, [], True))
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertNotIn("queue empty", out)

    def test_off_by_default_so_a_repeat_runs(self):
        code, out, _ = self.run_world([draft("J"), todo("J-r2")])
        self.assertEqual((code, self.ran), (0, ["J-r2"]))
        self.assertNotIn("brake", out)

    def test_an_empty_queue_still_says_queue_empty(self):
        code, out, untouched = self.run_world(queue(3), KL_REVIEW_BRAKE="1")
        self.assertEqual((code, out.strip(), untouched), (0, "marketing queue empty", True))


if __name__ == "__main__":
    unittest.main()
