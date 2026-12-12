"""Tests for the agents save-step merge (A397). Run: python3 00-hq/agents/test_save_merge.py"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import save_merge as S  # noqa: E402


def q(*rows):
    return json.dumps(list(rows))


class QueueMerge(unittest.TestCase):
    def test_union_keeps_rows_from_both_sides(self):
        ours = q({"id": "K1", "status": "review", "updated": "2026-12-05T09:03Z"})
        theirs = q({"id": "K1", "status": "todo"}, {"id": "K2", "status": "todo", "title": "new row from Claude"})
        got = {r["id"]: r for r in json.loads(S.merge_queue(ours, theirs))}
        self.assertEqual(got["K1"]["status"], "review")  # our runner's progress survives
        self.assertIn("K2", got)  # the row a Claude session queued meanwhile survives

    def test_further_status_wins_and_order_follows_theirs(self):
        ours = q({"id": "K1", "status": "review", "updated": "2026-12-05T09:03Z"}, {"id": "K9", "status": "todo"})
        theirs = q({"id": "K0", "status": "todo"}, {"id": "K1", "status": "done", "updated": "2026-12-05T08:00Z"})
        got = json.loads(S.merge_queue(ours, theirs))
        self.assertEqual([r["id"] for r in got], ["K0", "K1", "K9"])
        self.assertEqual(got[1]["status"], "done")  # Claude verified it: never reopen

    def test_same_status_newer_update_wins(self):
        ours = q({"id": "K1", "status": "todo", "tries": 2, "updated": "2026-12-05T09:05Z"})
        theirs = q({"id": "K1", "status": "todo", "tries": 1, "updated": "2026-12-05T09:01Z"})
        self.assertEqual(json.loads(S.merge_queue(ours, theirs))[0]["tries"], 2)

    def test_base_lets_main_reopen_and_delete_rows_we_did_not_touch(self):
        base = q({"id": "K1", "status": "review", "updated": "2026-12-05T09:00Z"}, {"id": "K3", "status": "todo"})
        ours = q({"id": "K1", "status": "review", "updated": "2026-12-05T09:00Z"}, {"id": "K3", "status": "todo"},
                 {"id": "K2", "status": "todo", "title": "new from our run"})
        theirs = q({"id": "K1", "status": "todo", "notes": "Claude: redo with sources"})  # K1 reopened, K3 deleted on main
        got = {r["id"]: r for r in json.loads(S.merge_queue(ours, theirs, base))}
        self.assertEqual(got["K1"]["status"], "todo")  # Claude's reopen is not undone
        self.assertEqual(got["K1"]["notes"], "Claude: redo with sources")
        self.assertIn("K2", got)  # a row new to our run is added
        self.assertNotIn("K3", got)  # a row deleted on main stays deleted

    def test_base_still_keeps_our_progress_on_rows_we_changed(self):
        base = q({"id": "K1", "status": "todo"})
        ours = q({"id": "K1", "status": "review", "updated": "2026-12-05T09:03Z"})
        theirs = q({"id": "K1", "status": "todo", "updated": "2026-12-05T08:00Z"})
        self.assertEqual(json.loads(S.merge_queue(ours, theirs, base))[0]["status"], "review")

    def test_missing_theirs_returns_ours(self):
        ours = q({"id": "K1", "status": "todo"})
        self.assertEqual(json.loads(S.merge_queue(ours, None)), json.loads(ours))


class OtherFiles(unittest.TestCase):
    def test_usage_same_day_takes_max_per_model(self):
        ours = json.dumps({"date": "2026-12-05", "calls": {"a": 5, "b": 1}, "spent": ["x"]})
        theirs = json.dumps({"date": "2026-12-05", "calls": {"a": 7, "c": 2}, "spent": ["y"]})
        got = json.loads(S.merge_usage(ours, theirs))
        self.assertEqual(got["calls"], {"a": 7, "b": 1, "c": 2})
        self.assertEqual(sorted(got["spent"]), ["x", "y"])

    def test_usage_newer_day_wins(self):
        ours = json.dumps({"date": "2026-12-06", "calls": {"a": 1}, "spent": []})
        theirs = json.dumps({"date": "2026-12-05", "calls": {"a": 9}, "spent": []})
        self.assertEqual(json.loads(S.merge_usage(ours, theirs))["calls"], {"a": 1})

    def test_memory_lines_union_without_duplicates(self):
        got = S.merge_lines('{"a":1}\n{"b":2}\n', '{"a":1}\n{"c":3}\n')
        self.assertEqual(got, '{"a":1}\n{"c":3}\n{"b":2}\n')

    def test_memory_lines_pruned_on_main_stay_pruned(self):
        got = S.merge_lines('{"a":1}\n{"old":0}\n{"b":2}\n', '{"a":1}\n', '{"a":1}\n{"old":0}\n')
        self.assertEqual(got, '{"a":1}\n{"b":2}\n')

    def test_dispatch_passes_base(self):
        base, ours = q({"id": "K1", "status": "review"}), q({"id": "K1", "status": "review"})
        got = json.loads(S.merge_file("00-hq/tasks/b1.json", ours, q({"id": "K1", "status": "todo"}), base))
        self.assertEqual(got[0]["status"], "todo")

    def test_knowledge_file_keeps_existing_copy(self):
        self.assertEqual(S.merge_file("00-hq/knowledge/K1.md", "ours", "theirs"), "theirs")
        self.assertEqual(S.merge_file("00-hq/knowledge/K1.md", "ours", None), "ours")

    def test_dispatch_by_path(self):
        self.assertIn("K2", S.merge_file("00-hq/tasks/b1.json", q({"id": "K1", "status": "todo"}), q({"id": "K2", "status": "todo"})))
        self.assertIn('"c"', S.merge_file("00-hq/agents/memory/b1.jsonl", '{"b":2}\n', '{"c":3}\n'))

    def test_hostile_json_falls_back_to_theirs_side_safely(self):
        # A half-written or conflict-marked file must not crash the save step or lose the remote copy.
        self.assertEqual(S.merge_file("00-hq/tasks/b1.json", "<<<<<<< not json", q({"id": "K2"})), q({"id": "K2"}))


if __name__ == "__main__":
    unittest.main()
