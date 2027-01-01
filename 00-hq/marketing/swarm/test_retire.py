"""focus.retire: old rounds that a rewrite replaced stop counting as waiting drafts (no network, no model)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


class Retire(unittest.TestCase):
    """1 Jan 2027: a round that a rewrite replaced no longer counts as a draft that waits to be read."""

    def rows(self):
        return [{"id": "a", "status": "review", "stage": "copy-r1-old", "output": "x.md"}, {"id": "b", "status": "review", "stage": "copy"},
                {"id": "c", "status": "rejected", "stage": "reel-r1-old"}, {"id": "d", "status": "review"}]

    def test_only_replaced_rounds_move_and_nothing_is_deleted(self):
        from focus import retire
        q = self.rows()
        self.assertEqual(retire(q, {}), 1)
        self.assertEqual([t["status"] for t in q], ["replaced", "review", "rejected", "review"])
        self.assertEqual((q[0]["output"], retire(q, {})), ("x.md", 0))

    def test_the_switch_keeps_the_old_behaviour(self):
        from focus import retire
        q = self.rows()
        self.assertEqual((retire(q, {"KL_RETIRE_ROUNDS": "0"}), q), (0, self.rows()))


if __name__ == "__main__":
    unittest.main()
