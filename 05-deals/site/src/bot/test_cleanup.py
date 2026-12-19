import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cleanup  # noqa: E402


class Cleanup(unittest.TestCase):
    def setUp(self):
        self.old = cleanup.FILE
        cleanup.FILE = Path(tempfile.mkdtemp()) / "c.json"
        cleanup.FILE.write_text(json.dumps({"delete": [5, 6], "deleted": [6]}))

    def tearDown(self):
        cleanup.FILE = self.old

    def test_only_listed_ids_not_yet_deleted(self):
        calls = []
        r = cleanup.run({"TELEGRAM_BOT_TOKEN": "t", "TELEGRAM_CHANNEL_ID": "-100"}, lambda m, **p: calls.append(p) or {"ok": True})
        self.assertEqual([c["message_id"] for c in calls], [5])
        self.assertEqual(r["deleted"], [5])
        self.assertEqual(json.loads(cleanup.FILE.read_text())["deleted"], [6, 5])

    def test_no_secrets_no_calls(self):
        self.assertIn("skipped", cleanup.run({}, lambda m, **p: self.fail("called")))


if __name__ == "__main__":
    unittest.main()
