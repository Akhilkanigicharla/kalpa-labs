"""python3 00-hq/office/tests/test_play.py     Offline: the brain claims a quest only for finished work, and never twice."""
import sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import play as P  # noqa: E402

FILE = dict(id="hq11", state="todo", proof=dict(kind="file", folder="00-hq/knowledge/"))
PR = dict(id="b3b", state="todo", proof=dict(kind="pr"))
OUT = "00-hq/knowledge/W-QUEST-hq11.md"


class Play(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / OUT).parent.mkdir(parents=True)
        (self.root / OUT).write_text("# Foundation  audit\n\nEvery task was read again.")
        self.task = {"W-QUEST-hq11": dict(id="W-QUEST-hq11", status="done", output=OUT)}

    def test_a_file_quest_needs_an_accepted_result_in_its_folder(self):
        none = lambda q: []
        self.assertEqual(P.proof(FILE, self.task, none, self.root), dict(path=OUT, words="# Foundation audit Every task was read again."))
        for bad in (dict(status="review"), dict(status="rejected"), dict(output="07-trading/x.md"), dict(output="00-hq/knowledge/gone.md")):
            self.assertIsNone(P.proof(FILE, {"W-QUEST-hq11": self.task["W-QUEST-hq11"] | bad}, none, self.root))
        self.assertIsNone(P.proof(FILE, {}, none, self.root))

    def test_a_change_counts_only_when_it_names_the_quest(self):
        self.assertEqual(P.proof(PR, {}, lambda q: [dict(number=4, title="quest b3bb", body=None), dict(number=9, title="Quest b3b: a sheet", body="")]), dict(number=9))
        self.assertIsNone(P.proof(PR, {}, lambda q: [dict(number=4, title="the request b3b", body="")]))

    def test_leaves_quests_that_wait_for_his_tap_and_survives_a_refusal(self):
        sent = []
        mark = lambda b: (sent.append(b["id"]), (422, {"why": "no"}))[1]
        said = P.play([dict(FILE, state="waits for Akhil's tap"), FILE], self.task, lambda q: [], mark, self.root)
        self.assertEqual((sent, said), (["hq11"], ["hq11: not yet, no"]))


if __name__ == "__main__":
    unittest.main()
