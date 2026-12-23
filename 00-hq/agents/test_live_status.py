import datetime as dt, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import live_status as ls

T = dt.datetime(2026, 11, 8, 10, 0, tzinfo=dt.timezone.utc)  # 15:30 IST


def repo(tasks, log=None):
    d = Path(tempfile.mkdtemp())
    (d / "00-hq/tasks").mkdir(parents=True)
    (d / "00-hq/log").mkdir(parents=True)
    for room, items in tasks.items():
        (d / f"00-hq/tasks/{room}.json").write_text(json.dumps(items))
    if log:
        (d / "00-hq/log/2026-11-08.md").write_text(log)
    return d


class LiveStatus(unittest.TestCase):
    def test_open_job_beats_newer_finished_job(self):
        rows = ls.worker_rows({"b1": [
            {"owner": "Chitti", "status": "review", "updated": "2026-11-07T10:00:00Z", "title": "old"},
            {"owner": "Chitti", "status": "todo", "updated": "2026-11-01T10:00:00Z", "title": "new job"}]})
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["state"], rows[0]["task"]), ("queued", "new job"))

    def test_running_agents_turn_queued_into_working(self):
        rows = ls.worker_rows({"hq": [{"owner": "Scout", "status": "todo", "title": "x"}]}, agents_running=True)
        self.assertEqual(rows[0]["state"], "working")

    def test_states_mapped_and_one_robot_per_room_owner(self):
        rows = ls.worker_rows({"b1": [{"owner": "Kavi", "status": "rejected", "updated": "a"}],
                               "b3": [{"owner": "Kavi", "status": "review", "updated": "b"}]})
        self.assertEqual({(r["room"], r["state"]) for r in rows}, {("b1", "redo"), ("b3", "needs review")})

    def test_claude_working_only_when_log_is_fresh(self):
        d = repo({}, "# 2026-11-08\n\n## 15:10 Live rooms for the CEO dashboard\n- x\n")
        self.assertEqual(ls.claude_row(d, T)["state"], "working")
        self.assertEqual(ls.claude_row(d, T + dt.timedelta(hours=2))["state"], "idle")
        self.assertEqual(ls.claude_row(d, T)["task"], "Live rooms for the CEO dashboard")

    def test_runs_latest_per_workflow_and_room(self):
        runs = ls.run_rows([
            {"name": "Backtest", "workflow_id": 1, "status": "completed", "conclusion": "success"},
            {"name": "Backtest", "workflow_id": 1, "status": "completed", "conclusion": "failure"},
            {"name": "Agents", "workflow_id": 2, "status": "in_progress"}])
        self.assertEqual([(r["workflow"], r["room"], r["conclusion"]) for r in runs],
                         [("Backtest", "b7", "success"), ("Agents", "hq", "")])

    def test_one_row_per_workflow_id_even_when_the_name_changes(self):
        # 18 Dec 2026: a workflow file that failed to parse is listed under its path, so the same workflow_id came
        # twice and D1 refused the whole push (UNIQUE constraint on runs_live.id, HTTP 400).
        runs = ls.run_rows([
            {"name": "marketing-ml", "workflow_id": 9, "status": "in_progress"},
            {"name": ".github/workflows/marketing-ml.yml", "workflow_id": 9, "status": "completed", "conclusion": "failure"}])
        self.assertEqual([(r["id"], r["workflow"]) for r in runs], [("9", "marketing-ml")])

    def test_sql_escapes_quotes_and_replaces_tables(self):
        sql = ls.to_sql([{"id": "b1:x", "name": "O'Neil", "room": "b1", "team": "t", "runs_as": "r",
                          "state": "idle", "task": "it's", "detail": "", "updated_at": ""}], [], {"refreshed_at": "z"})
        self.assertTrue(sql.startswith("DELETE FROM agents_live;"))
        self.assertIn("'O''Neil'", sql)
        self.assertIn("'it''s'", sql)

    def test_roster_has_every_registry_agent_with_a_plain_state(self):
        reg = [{"id": "b1.salon.pitch", "name": "Salon Pitch Writer", "unit": "b1", "team": "sales", "runs_as": "claude", "mission": "Write a 60-word intro. " * 10},
               {"id": "hq.x", "name": "Bot", "unit": "hq", "team": "ops", "runs_as": "code"},
               {"id": "hq.y", "name": "Sig", "unit": "hq", "team": "legal", "runs_as": "human"},
               {"id": "b7.z", "name": "Later", "unit": "b7", "team": "risk", "runs_as": "planned"},
               {"id": "b2.n", "name": "Flow", "unit": "b2", "team": "ops", "runs_as": "n8n"}]
        rows = ls.roster_rows(reg, t=T)
        self.assertEqual([r["state"] for r in rows], ["on call", "ready", "needs you", "planned", "ready"])
        self.assertTrue(all(len(r["task"]) <= 90 for r in rows))
        self.assertEqual(rows[0]["id"], "b1.salon.pitch")
        sql = ls.roster_sql(rows)
        self.assertIn("CREATE TABLE agents_roster", sql)
        self.assertEqual(sql.count("INSERT INTO agents_roster"), 1)
        self.assertNotIn("CREATE", ls.roster_sql(rows[:1], create=False))
        self.assertIn("NOT IN (SELECT lower(name) FROM agents_live)", ls.DASHBOARD_SQL)

    def test_build_has_claude_vigil_and_meta(self):
        d = repo({"b2": [{"owner": "Forge", "status": "review", "updated": "2026-11-06T18:55:01Z"}]})
        agents, runs, meta = ls.build(d, runs=[], t=T)
        self.assertEqual({a["id"] for a in agents}, {"b2:forge", "hq:vigil-check", "hq:claude"})
        self.assertEqual(meta["refreshed_at"], "2026-11-08T10:00:00Z")


    def test_files_match_dashboard_shape_and_skip_live_names(self):
        out = tempfile.mkdtemp()
        agents = [{"id": "w:Echo", "name": "Echo", "room": "b3", "team": "worker", "runs_as": "free model", "state": "working",
                   "task": "t", "detail": "", "updated_at": "2026-12-10T00:00:00Z"}]
        roster = [{"id": "b3.echo", "name": "echo", "room": "b3", "team": "x", "state": "ready", "task": "dup"},
                  {"id": "hq.plan", "name": "Planner", "room": "hq", "team": "x", "state": "planned", "task": "p"}]
        n = ls.files(agents, [], {"refreshed_at": "now"}, roster, out)
        rows = json.load(open(out + "/live_agents.json"))[0]["results"]
        self.assertEqual(n["live_agents"], 2)
        self.assertEqual([r["id"] for r in rows], ["w:Echo", "roster:hq.plan"])
        self.assertEqual(rows[1]["runs_as"], "designed, not built yet")
        self.assertEqual(json.load(open(out + "/live_meta.json"))[0]["results"], [{"k": "refreshed_at", "v": "now"}])


    def test_vigil_check_row_never_collides_with_vigil_jobs(self):
        tasks = {"hq": [{"id": "K1", "title": "t", "world": "hq", "owner": "Vigil", "status": "review", "updated": "2026-12-09T00:00:00Z"}]}
        ids = [a["id"] for a in ls.worker_rows(tasks)] + [ls.vigil_row(tasks)["id"]]
        self.assertEqual(len(ids), len(set(ids)), ids)


if __name__ == "__main__":
    unittest.main()
