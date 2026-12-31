"""The 8:15 AM report's resources line: both how much was used and how the work went. Run: python3 test_resources.py"""
import json, os, tempfile, unittest
from datetime import datetime, timezone

import resources
from testkit import make

NOW = datetime(2026, 12, 25, 3, 0, tzinfo=timezone.utc)


class Line(unittest.TestCase):
    def test_used_up_providers_jobs_on_time_and_work_from_the_record(self):
        b, _, _ = make([])
        b.st.dir = tempfile.mkdtemp()
        groq = [m["model"] for m in b.cfg["llm"]["models"].values() if m["key"] == "GROQ_API_KEY"]
        b.st.d["llm"] = {"calls": {groq[0]: 40, groq[1]: 9}, "cool": {groq[0]: "2026-12-26T00:00:00Z"},
                         "day_of": {groq[0]: "2026-12-25", groq[1]: "2026-12-23"}}  # the second count is two days old
        with open(os.path.join(b.st.dir, "jobs-2026-12-25-am.json"), "w", encoding="utf-8") as fh:
            json.dump({"at": "2026-12-25T02:35:00Z", "jobs": {"agents.yml": {"state": "works", "planned": 22, "on_time": 22},
                                                              "research-desk.yml": {"state": "late", "planned": 3, "on_time": 1}}}, fh)
        b.st.d["record_sources"] = {k: {"state": "read", "at": "2026-12-25T02:30:00Z"} for k in ("tests", "installs and deploys", "failed runs")}
        b.st.d["record_last"] = "2026-12-25T02:30:00Z"
        os.makedirs(os.path.join(b.st.dir, "record"))
        with open(os.path.join(b.st.dir, "record", "2026-12-25.jsonl"), "w", encoding="utf-8") as fh:
            for kind, res in (("tests", "success"), ("tests", "failure"), ("installs and deploys", "success")):
                fh.write(json.dumps({"kind": kind, "result": res, "at": "2026-12-25T01:00:00Z"}) + "\n")
        got = resources.line(b, NOW)
        self.assertIn("Groq 40 calls, 1 of", got)
        self.assertIn("23 of 25 runs on time; late or missed: research-desk", got)
        self.assertIn("tests 1 ran, 1 failed; installs and deploys 1 done, 0 failed; 0 failed runs", got)

    def test_nothing_read_says_not_read(self):
        b, _, _ = make([])
        b.st.dir = tempfile.mkdtemp()
        got = resources.line(b, NOW)
        self.assertIn("Scheduled jobs: not read", got)
        self.assertIn("Free AI (the brain's own use): not read", got)
        self.assertIn("Work in 24 h: not read (the company record last ran never)", got)  # never a false 0

    def test_a_record_that_stopped_days_ago_is_not_read(self):
        b, _, _ = make([])
        b.st.dir = tempfile.mkdtemp()
        b.st.d["record_sources"] = {k: {"state": "read", "at": "2026-12-22T02:30:00Z"} for k in ("tests", "installs and deploys", "failed runs")}
        b.st.d["record_last"] = "2026-12-22T02:30:00Z"
        self.assertIn("not read (the company record last ran 2026-12-22T02:30:00Z)", resources.line(b, NOW))
        b.st.d["record_last"] = "2026-12-25T02:30:00Z"  # the record runs, but these sources stopped being read
        self.assertIn("tests not read; installs and deploys not read; failed runs not read", resources.line(b, NOW))

    def test_jobs_that_could_not_be_read_are_not_none_due(self):
        b, _, _ = make([])
        b.st.dir = tempfile.mkdtemp()
        with open(os.path.join(b.st.dir, "jobs-2026-12-25-am.json"), "w", encoding="utf-8") as fh:
            json.dump({"at": "2026-12-25T02:35:00Z", "jobs": {"a.yml": {"state": "not read"}, "b.yml": {"state": "not read"}}}, fh)
        self.assertIn("Scheduled jobs: not read (2 could not be read)", resources.line(b, NOW))

    def test_an_old_job_check_is_not_read(self):
        b, _, _ = make([])
        b.st.dir = tempfile.mkdtemp()
        with open(os.path.join(b.st.dir, "jobs-2026-12-19-am.json"), "w", encoding="utf-8") as fh:
            json.dump({"at": "2026-12-19T02:35:00Z", "jobs": {}}, fh)
        self.assertIn("Scheduled jobs: not read (the newest job check is from 2026-12-19", resources.line(b, NOW))


if __name__ == "__main__":
    unittest.main()
