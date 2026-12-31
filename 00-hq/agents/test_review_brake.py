"""Review-queue brake (31 Dec 2026): a world with more than KL_REVIEW_BRAKE unread drafts starts no new job this run.
No network and no model: the last tests run runner.main on a throw-away queue folder with the model call made to fail."""
import contextlib, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import review_brake as B
import runner as R


def queue(reviews, *jobs):
    """`reviews` drafts waiting unread, then the given jobs."""
    return [{"id": f"r{i}", "status": "review", "priority": "P1", "title": "draft"} for i in range(reviews)] + list(jobs)


def todo(tid, **more):
    return {"id": tid, "status": "todo", "priority": "P1", "title": "job " + tid, "created": "2026-12-31", **more}


class Limit(unittest.TestCase):
    def test_default_is_10(self):
        self.assertEqual(B.limit({}), 10)

    def test_env_sets_it(self):
        self.assertEqual(B.limit({"KL_REVIEW_BRAKE": "25"}), 25)
        self.assertEqual(B.limit({"KL_REVIEW_BRAKE": " 3 "}), 3)

    def test_malformed_value_falls_back_to_the_default(self):
        for bad in ("", "ten", "-1", "1.5", "10 jobs", "None"):
            self.assertEqual(B.limit({"KL_REVIEW_BRAKE": bad}), 10, bad)


class Brake(unittest.TestCase):
    def test_off_when_0(self):
        q = queue(500, todo("a"))
        self.assertEqual(B.held(q, {"KL_REVIEW_BRAKE": "0"}), [])
        self.assertEqual(B.runnable(q, {"KL_REVIEW_BRAKE": "0"}), q)
        self.assertIsNone(B.hold_line(q, "marketing", {"KL_REVIEW_BRAKE": "0"}))

    def test_under_and_at_the_limit_nothing_is_held(self):
        for reviews in (0, 9, 10):  # "more than 10" holds; exactly 10 does not
            q = queue(reviews, todo("a"), todo("b"))
            self.assertEqual(B.held(q, {}), [], reviews)
            self.assertEqual(B.runnable(q, {}), q)
            self.assertIsNone(B.hold_line(q, "b3", {}))

    def test_over_the_limit_fresh_todo_jobs_are_held(self):
        q = queue(11, todo("a"), todo("b", tries=0))
        self.assertEqual([t["id"] for t in B.held(q, {})], ["a", "b"])
        self.assertEqual([t["status"] for t in B.runnable(q, {})], ["review"] * 11)
        line = B.hold_line(q, "marketing", {})
        for part in ("marketing", "11 drafts", "limit 10", "2 new job", "KL_REVIEW_BRAKE=0"):
            self.assertIn(part, line)
        self.assertNotIn("\n", line)

    def test_p0_still_runs(self):
        q = queue(11, todo("urgent", priority="P0"), todo("a"))
        self.assertEqual([t["id"] for t in B.held(q, {})], ["a"])
        self.assertIn("urgent", [t["id"] for t in B.runnable(q, {})])

    def test_retries_and_held_drafts_still_run(self):
        q = queue(11, todo("retry", tries=1), todo("notes", vigil_notes="fix the price"),
                  todo("judge", held_draft=["text", "model"]), todo("a"))
        self.assertEqual([t["id"] for t in B.held(q, {})], ["a"])
        self.assertEqual([t["id"] for t in B.runnable(q, {}) if t["status"] == "todo"], ["retry", "notes", "judge"])

    def test_no_line_when_there_is_nothing_to_hold(self):
        self.assertIsNone(B.hold_line(queue(11), "marketing", {}))  # a full pile but no fresh job: nothing to say
        self.assertIsNone(B.hold_line(queue(11, todo("u", priority="P0")), "marketing", {}))

    def test_the_queue_is_never_changed(self):
        q = queue(11, todo("a"), todo("b", priority="P0"))
        before = json.dumps(q, sort_keys=True)
        B.held(q, {}), B.runnable(q, {}), B.hold_line(q, "marketing", {})
        self.assertEqual(json.dumps(q, sort_keys=True), before)
        self.assertTrue(all(a is b for a, b in zip(B.runnable(q, {"KL_REVIEW_BRAKE": "0"}), q)))  # same task objects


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

    def test_a_held_run_exits_0_says_why_once_and_leaves_the_file_alone(self):
        code, out, untouched = self.run_world(queue(11, todo("a"), todo("b")))
        self.assertEqual((code, self.ran, untouched), (0, [], True))
        self.assertEqual(len(out.strip().splitlines()), 1)
        self.assertIn("11 drafts wait for a reviewer (limit 10)", out)
        self.assertNotIn("queue empty", out)

    def test_p0_and_retries_run_while_fresh_jobs_wait(self):
        code, out, _ = self.run_world(queue(11, todo("a"), todo("urgent", priority="P0"), todo("retry", tries=1)))
        self.assertEqual((code, self.ran), (0, ["urgent"]))  # the stand-in model answers nothing, so the run stops after one
        self.assertIn("1 new job", out)

    def test_switch_0_runs_fresh_jobs_again(self):
        code, out, _ = self.run_world(queue(11, todo("a")), KL_REVIEW_BRAKE="0")
        self.assertEqual((code, self.ran), (0, ["a"]))
        self.assertNotIn("review brake", out)

    def test_an_empty_queue_still_says_queue_empty(self):
        code, out, untouched = self.run_world(queue(3))
        self.assertEqual((code, out.strip(), untouched), (0, "marketing queue empty", True))


if __name__ == "__main__":
    unittest.main()
