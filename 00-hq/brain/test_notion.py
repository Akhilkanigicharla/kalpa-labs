#!/usr/bin/env python3
"""Brain v2 and Notion: reads the wiki into a private search file, writes only to its own page. Run all: python3 test_brain.py"""
import json, os, tempfile, unittest

from testkit import Fake, make
import notion as N

PARENT = "11111111111111111111111111111111"
PAGE = "22222222-2222-2222-2222-222222222222"
OTHER = "33333333333333333333333333333333"


def page(pid, title, edited, props=None):
    return {"object": "page", "id": pid, "last_edited_time": edited, "parent": {"page_id": PARENT},
            "properties": {"Name": {"type": "title", "title": [{"plain_text": title}]}, **(props or {})}}


def notion_fake(results, blocks=None):
    sent = []
    def search(body):
        if body.get("query") == N.TITLE:
            return 200, {"results": []}
        return 200, {"results": results, "next_cursor": None}
    def kids(_):
        return 200, {"results": blocks or [{"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": "Kit price stays 199 rupees."}]}}]}
    def record(body):
        sent.append(body)
        return 200, {"id": PAGE}
    return Fake([("GET", r"/databases/", (200, {"parent": {"page_id": PARENT}})), ("POST", r"/search$", search),
                 ("GET", r"/blocks/.*/children", kids), ("POST", r"/pages$", record), ("PATCH", r"/children$", record)]), sent


class NotionTests(unittest.TestCase):
    def notion(self, results=(), dry=False):
        b, _, _ = make(env={"NOTION_TOKEN": "secret_x"})
        call, sent = notion_fake(list(results))
        n = N.Notion("secret_x", b.cfg, b.st, call=call, dry=dry)
        return b, n, call, sent

    def test_writes_only_to_its_own_page(self):
        b, n, call, sent = self.notion()
        n.append("Daily plan", "1. Kits\nsee https://evil.example ghp_" + "a" * 36)
        made, patch = sent[0], sent[1]
        self.assertEqual(made["parent"]["page_id"], PARENT)
        texts = json.dumps(patch)
        self.assertNotIn("evil.example", texts)
        self.assertNotIn("ghp_", texts)
        self.assertTrue(any(c[0] == "PATCH" and PAGE.replace("-", "") in c[1].replace("-", "") for c in call.calls))
        for method, path, body in (("PATCH", f"/blocks/{OTHER}/children", {}), ("POST", "/pages", {"parent": {"page_id": OTHER}}),
                                   ("PATCH", f"/pages/{OTHER}", {}), ("DELETE", f"/blocks/{PAGE}", None),
                                   ("POST", f"/databases/{OTHER}/query", {})):
            with self.assertRaises(N.NotionError):
                n.req(method, path, body)

    def test_page_made_once_and_never_a_second(self):
        b, n, call, sent = self.notion()
        n.page()
        with self.assertRaises(N.NotionError):  # a second create is refused even with the right parent and title
            n.req("POST", "/pages", {"parent": {"page_id": PARENT}, "properties": {"title": {"title": [{"plain_text": N.TITLE}]}}})

    def test_sync_logs_pages_read(self):
        b, n, call, sent = self.notion()
        b._notion = type("N", (), {"index_step": lambda self, path: 3})()
        self.assertEqual(b.notion_sync(), "3 pages read")
        with open(os.path.join(b.st.dir, "actions.jsonl")) as f:
            rows = [json.loads(x) for x in f]
        self.assertIn({"kind": "notion", "read": 3}, [{k: r[k] for k in ("kind", "read") if k in r} for r in rows])
        b._notion = type("N", (), {"index_step": lambda self, path: 0})()
        b.notion_sync()
        with open(os.path.join(b.st.dir, "actions.jsonl")) as f:
            self.assertEqual(sum(1 for x in f if '"notion"' in x), 1)

    def test_dry_run_sends_no_write(self):
        b, n, call, sent = self.notion(dry=True)
        n.append("Daily plan", "x")
        self.assertEqual(sent, [])

    def test_index_reads_changed_pages_only(self):
        pages = [page(OTHER, "Pricing notes", "2026-12-23T08:00:00.000Z",
                      {"Status": {"type": "select", "select": {"name": "Decided"}}}),
                 page(PAGE.replace("-", ""), N.TITLE, "2026-12-23T08:00:00.000Z")]
        b, n, call, sent = self.notion(pages)
        n.d["page"] = PAGE
        path = os.path.join(tempfile.mkdtemp(), "notion.sqlite")
        self.assertEqual(n.index_step(path, pause=0), 1)  # its own page is skipped
        self.assertEqual(n.index_step(path, pause=0), 0)  # unchanged: not read again
        import sqlite3
        rows = sqlite3.connect(path).execute("SELECT src, body, kind FROM kb").fetchall()
        self.assertEqual(rows[0][0], "Notion: Pricing notes")
        self.assertIn("Status: Decided", rows[0][1])
        self.assertIn("199 rupees", rows[0][1])

    def test_brain_writes_plan_and_decisions_and_answers_from_notion(self):
        b, _, _ = make(env={"NOTION_TOKEN": "secret_x", "GEMINI_API_KEY": "m", "BRAIN_NOTION_DB": os.path.join(tempfile.mkdtemp(), "n.sqlite")})
        call, sent = notion_fake([page(OTHER, "Pricing notes", "2026-12-23T08:00:00.000Z")])
        b.notion.call = call
        b.notion.index_step(b.notion_db(), pause=0)
        b.say_logged("Plan line", "Daily plan")
        self.assertIn("Plan line", json.dumps(sent[-1]))
        b.decided({"kind": "merge", "target": 217}, "Merged PR 217.")
        self.assertIn("merge 217: Merged PR 217.", json.dumps(sent[-1]))
        b.kb.path = b.notion_db()  # only the Notion file here
        prompt = {}
        def answer(body):
            prompt["p"] = body["messages"][1]["content"]
            return 200, {"choices": [{"message": {"content": "199 rupees [1]"}, "finish_reason": "stop"}]}
        b.models.call = Fake([("POST", r".", answer)])
        out = b.answer("kit price")
        self.assertIn("Notion: Pricing notes", prompt["p"])
        self.assertIn("Sources: [1] Notion: Pricing notes", out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
