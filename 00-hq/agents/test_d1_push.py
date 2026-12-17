import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import d1_push  # noqa: E402

GOOD = ("CREATE TABLE IF NOT EXISTS company_live (k TEXT);\nDELETE FROM agents_live;\n"
        "INSERT INTO agents_live VALUES ('a;b', 'it''s');\nINSERT INTO live_meta VALUES ('x');")


class D1Push(unittest.TestCase):
    def test_allowed_file_passes(self):
        self.assertEqual(d1_push.problems(GOOD), [])

    def test_anything_else_is_refused(self):
        for bad in ("DROP TABLE agents_live", "DELETE FROM users", "UPDATE agents_live SET x=1",
                    "CREATE TABLE other (x)", "ALTER TABLE runs_live ADD y", "INSERT INTO secrets VALUES (1)"):
            self.assertTrue(d1_push.problems(GOOD + ";\n" + bad), bad)

    def test_no_secret_means_skip_not_fail(self):
        self.assertIn("skipped", d1_push.push(GOOD, env={}))

    def test_missing_secrets_fail_the_run(self):
        # 17 Dec audit: a green skip hid frozen rooms; only a real D1 success may exit 0
        self.assertEqual(d1_push.exit_code(d1_push.push(GOOD, env={})), 1)
        self.assertEqual(d1_push.exit_code({"ok": False, "refused": ["x"]}), 1)
        self.assertEqual(d1_push.exit_code({"ok": False, "errors": ["boom"]}), 1)
        self.assertEqual(d1_push.exit_code({"ok": True, "errors": []}), 0)

    def test_refused_file_is_never_sent(self):
        sent = []
        res = d1_push.push("DROP TABLE agents_live", env={"CLOUDFLARE_D1_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "a"},
                           post=sent.append)
        self.assertEqual(sent, [])
        self.assertIn("refused", res)


if __name__ == "__main__":
    unittest.main()
