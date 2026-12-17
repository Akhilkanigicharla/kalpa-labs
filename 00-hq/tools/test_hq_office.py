"""hq_office.py: agent-written text can't break out of the page's <script> (dashboards audit, 17 Dec 2026).

    python3 00-hq/tools/test_hq_office.py
"""
import json, sys, unittest
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hq_office  # noqa: E402

TPL = (HERE.parent / "design" / "hq-office-template.html").read_text(encoding="utf-8")
EVIL = '</script><script>window.pwned=1</script><!-- x'


class HqOffice(unittest.TestCase):
    def test_js_round_trips_and_never_closes_a_script(self):
        for v in (EVIL, {"a": [EVIL, "ok"]}, "plain తెలుగు", "a</b"):
            out = hq_office.js(v)
            self.assertNotIn("</", out)
            self.assertNotIn("<!--", out)
            self.assertEqual(json.loads(out), v)

    def test_built_page_has_no_extra_script_ends(self):
        roster = [{"agent": "Kavi", "role": EVIL, "model": "groq/" + EVIL, "active": True, "jobs": 2},
                  {"agent": "Vigil", "role": "Checker", "model": "openrouter/x:free", "active": True, "jobs": 1}]
        tasks = [{"owner_agent": "Kavi", "title": EVIL, "status": "rejected", "output_summary": "Vigil: " + EVIL},
                 {"owner_agent": "Kavi", "title": "fine job", "status": "review", "output_summary": ""}]
        html = hq_office.build(TPL, roster, tasks, datetime(2026, 12, 17, tzinfo=timezone.utc))
        self.assertEqual(html.lower().count("</script"), TPL.lower().count("</script"))
        self.assertNotIn("window.pwned=1</script>", html)
        self.assertIn("window.pwned=1<\\/script>", html)  # still there, as harmless text


if __name__ == "__main__":
    unittest.main()
