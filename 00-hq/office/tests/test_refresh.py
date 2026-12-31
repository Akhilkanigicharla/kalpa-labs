"""python3 00-hq/office/tests/test_refresh.py     Offline: what the page's numbers may contain, and which rows may be written."""
import datetime as dt, json, sqlite3, sys, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import facts as F  # noqa: E402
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

    def test_the_forge_keeps_the_names_he_knows_and_marks_new_work_done(self):
        road = [dict(id="A1", queue="Agents", world="b4", title="Long roadmap words", status="done", done_on="2026-12-30"), dict(id="A2", queue="Agents", world="growth", title="New job", status="to do", done_on="")]
        got = {b["id"]: b["body"] for b in R.forge(road, {"A1": dict(u="b4", t="Short name"), "V1": dict(u="b1", t="A video", done=True)})}
        self.assertEqual((got["A1"]["t"], got["A1"]["done"], got["A1"]["at"]), ("Short name", True, "2026-12-30"))
        self.assertEqual((got["A2"]["u"], got["A2"]["done"], got["V1"]["done"]), ("hq", False, True))

    def test_his_steps_every_open_one_is_sorted_and_a_new_one_shows_as_now(self):
        import roadmap_json
        road = roadmap_json.parse((R.ROOT / "00-hq/ROADMAP.md").read_text(encoding="utf-8"))
        rows = F.steps(road + [dict(id="C999", world="b1", title="Brand new", status="to do"), dict(id="A9", world="b1", title="An agent's job", status="to do")])
        by = {r["id"]: r for r in rows}
        self.assertEqual(by["C999"]["group"], "now")
        self.assertNotIn("A9", by)
        self.assertEqual({r["id"] for r in road if r["id"][0] == "C" and r["status"] != "done"} - set(by), set(), "an open step went missing")
        self.assertTrue(all(r["why"] for r in rows), "each step says why")
        his = json.loads((R.ROOT / "00-hq/office/his_steps.json").read_text(encoding="utf-8"))
        self.assertFalse(set(his["now"]) & set(his["later"]) | set(his["now"]) & set(his["done"]) | set(his["later"]) & set(his["done"]))

    def test_a_product_counts_as_open_only_when_its_live_page_has_a_pay_button(self):
        live = {"/apps/pay/mapstory-in/": '<title>Pay for</title><button id="pay">', "/apps/pay/mapstory-intl/": '<title>Pay for</title><p id="off">Soon</p>'}
        rows = {r["name"]: r for r in F.shops(read=lambda url: next((h for p, h in live.items() if url.endswith(p)), '<title>Pay for</title><p id="off">'))}
        self.assertEqual((rows["Map Story"]["india"], rows["Map Story"]["abroad"]), (True, False))
        self.assertFalse(rows["Exam kits"]["india"] or rows["Tab Lifeboat"]["india"])
        with self.assertRaises(ValueError):  # a page that didn't load is never counted as closed
            F.shops(read=lambda url: "<h1>Error</h1>")

    def test_readiness_reasons_are_plain_words(self):
        g = {"C02": ("done", "dropped")}
        self.assertEqual(F.plain(dict(kind="roadmap", reason="not done: C02, A59"), g), "Still open on the work list: A59. C02: not needed any more, but this old rule still asks for it")
        self.assertNotIn("@", F.tidy("Ask someone@example.com to look"))
        self.assertIn("not saved yet: X", F.plain(dict(kind="env", reason="env not set: X"), g))


if __name__ == "__main__":
    unittest.main()
