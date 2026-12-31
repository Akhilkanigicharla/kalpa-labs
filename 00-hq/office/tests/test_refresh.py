"""python3 00-hq/office/tests/test_refresh.py     Offline: what the page's numbers may contain, and which rows may be written."""
import datetime as dt, json, sqlite3, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import refresh as R  # noqa: E402

ORG = {"roles": [{"id": "legal-contracts", "name": "Contract reader", "aliases": ["Vidhi"]}, {"id": "eng-frontend", "name": "Page builder"}]}
T = dict(owner="Vidhi", title="Read the refund page", status="done", output="00-hq/knowledge/x.md", updated="2026-12-25T08:00:00Z")


class Refresh(unittest.TestCase):
    def test_finished_needs_a_result_and_a_live_draft(self):
        self.assertTrue(R.finished(T))
        for bad in (dict(T, status="review"), dict(T, output=""), dict(T, review_note="its draft was closed (rejected)")):
            self.assertFalse(R.finished(bad))

    def test_each_agent_gets_its_own_last_and_next_job(self):
        j = R.jobs([T, dict(T, title="Older", updated="2026-12-01T08:00:00Z")], [dict(role="eng-frontend", title="Bigger buttons", status="merged", merged_at="2026-12-25 15:32 IST", pr=7)], ORG)
        rows = {r["id"]: r for r in R.agents_now(j, [dict(role="legal-contracts", title="Read the licence")], ORG)}
        self.assertEqual(rows["legal-contracts"]["last"]["title"], "Read the refund page")
        self.assertEqual(rows["legal-contracts"]["next"], "Read the licence")
        self.assertTrue(rows["eng-frontend"]["last"]["url"].endswith("/pull/7"))
        self.assertIn("2 jobs finished", R.report(j, ORG, dt.date(2026, 12, 25))["ceo_note"])

    def test_writes_only_its_own_rows_and_keeps_finished_builds(self):
        db = sqlite3.connect(":memory:")
        db.executescript((HERE.parent / "schema.sql").read_text())
        db.execute("INSERT INTO office_docs VALUES('builds','A1','{\"t\":\"old words\",\"done\":true}','x')")
        db.execute("INSERT INTO office_docs VALUES('status','b4a','{\"s\":\"done\"}','x')")
        db.execute("INSERT INTO office_datasets VALUES('book','x','[1]')")
        docs = dict(builds=[dict(id="A1", body=dict(t="new", done=True)), dict(id="A2", body=dict(t="fresh", done=True))], reports=[], map=[dict(id="today", body=dict(roles=[]))])
        for sql, params in R.calls(dict(numbers=[1], book=["never"]), docs, "now"):
            self.assertNotRegex(sql, r"(?i)delete|drop|status")
            db.execute(sql, params)
        self.assertIn("old words", db.execute("SELECT body FROM office_docs WHERE id='A1'").fetchone()[0])
        self.assertEqual(json.loads(db.execute("SELECT body FROM office_docs WHERE id='A2'").fetchone()[0])["t"], "fresh")
        self.assertEqual(db.execute("SELECT id FROM office_docs WHERE coll='map'").fetchone()[0], "today")
        self.assertEqual(db.execute("SELECT body FROM office_datasets WHERE id='book'").fetchone()[0], "[1]")


if __name__ == "__main__":
    unittest.main()
