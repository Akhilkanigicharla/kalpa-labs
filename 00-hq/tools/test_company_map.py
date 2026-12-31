"""company_map.py: role cards come from repo files only; a role with no job in 14 days reads idle, never working."""
import json, os, sys, unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "brain"))
import company_map as cm  # noqa: E402
from agent_cards import card_text  # noqa: E402

NOW = datetime(2026, 12, 25, tzinfo=timezone.utc)
ORG = {"roles": [{"id": "mkt-seo", "name": "SEO lead", "dept": "marketing", "aliases": ["seo"], "does": "Search pages",
                  "checks": ["one H1"], "reviewer": "mkt-head"},
                 {"id": "mkt-head", "name": "Marketing head", "dept": "marketing", "aliases": ["cmo"]},
                 {"id": "fin-cfo", "name": "Finance lead", "dept": "finance"}]}
TASKS = [{"id": "T1", "owner": "seo", "status": "done", "title": "Fix titles", "updated": "2026-12-24T10:00:00Z"},
         {"id": "T2", "owner": "cmo", "status": "todo", "title": "Plan week", "created": "2026-12-23T10:00:00Z"},
         {"id": "T3", "role": "fin-cfo", "status": "done", "title": "Old", "updated": "2026-11-01T10:00:00Z"}]


class MapTests(unittest.TestCase):
    def test_states(self):
        cards = {c["id"]: c for c in cm.role_cards(ORG, TASKS, NOW)}
        self.assertEqual(cards["mkt-seo"]["state"], "active")
        self.assertEqual(cards["mkt-head"]["state"], "working")
        self.assertEqual(cards["fin-cfo"]["state"], "idle")  # last job 54 days ago
        self.assertEqual(cards["mkt-seo"]["checked_by"], "Marketing head")
        self.assertEqual(cards["mkt-seo"]["last_job"]["date"], "2026-12-24")

    def test_agent_card(self):
        raw = json.dumps({"built": "2026-12-25T03:40", "roles": cm.role_cards(ORG, TASKS, NOW)})
        t = card_text(raw, "what is the seo agent doing")
        self.assertTrue(t.startswith("SEO lead (marketing): active"))
        self.assertIn("Last job (2026-12-24): Fix titles", t)
        self.assertIn("No agent matches", card_text(raw, "astronaut"))
        self.assertIn("isn't built yet", card_text(None, "seo"))

    def test_real_repo_builds(self):
        m = cm.build(NOW)
        self.assertGreaterEqual(len(m["roles"]), 100)
        self.assertTrue(all(c["state"] in ("idle", "active", "working") for c in m["roles"]))


if __name__ == "__main__":
    unittest.main()
