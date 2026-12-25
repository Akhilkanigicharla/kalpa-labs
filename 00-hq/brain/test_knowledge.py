#!/usr/bin/env python3
"""Brain v2: the knowledge base (build, search, download) and answers with sources. Run all: python3 test_brain.py"""
import json, os, unittest

from testkit import OWNER, B, Fake, make
from test_notion import NotionTests  # noqa: F401  (test_brain.py runs it from here)


class KnowledgeTests(unittest.TestCase):
    """23 Dec 2026, Akhil: 'teach the brain everything we build so far ... I will talk to company brain'."""
    @classmethod
    def setUpClass(cls):
        import tempfile, kb_build
        cls.tmp = tempfile.mkdtemp()
        repo = os.path.join(cls.tmp, "repo")
        for path, text in {
            "00-hq/ROADMAP.md": "# Roadmap\n## Agent queue\n- [ ] **A1** build\n## CEO queue (Akhil)\n"
                                "- [ ] **C146** b3 · (2 min, phone) Open the SSC site and tell Claude if it loads.\n"
                                "- [x] **C130** done item\n- [ ] **C139** hq · (5 min, laptop) GitHub token for Instagram posting.\n",
            "00-hq/DECISIONS.md": "# Decisions\n## Prices\nLedger Peaks costs 4999 rupees; Akhil said yes on 22 Dec 2026.\n",
            "00-hq/knowledge/K1.md": "# K1 draft\nLedger Peaks maybe 999 (agent draft, never approved).\n",
            "vendor/x/README.md": "# vendor\nLedger Peaks vendor noise\n",
            "00-hq/brain/knowledge/owner-rules.md": "# Rules\nRazorpay takes payments; PayPal abroad. key ghp_" + "a" * 36 + "\n",
            "00-hq/tasks/hq.json": json.dumps([{"id": "K1", "title": "Write the kit page", "status": "todo"},
                                               {"id": "K2", "title": "old", "status": "done"}]),
        }.items():
            full = os.path.join(repo, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, "w").write(text)
        cls.db = os.path.join(cls.tmp, "kb.sqlite")
        cls.meta = kb_build.build(cls.db, repo, prs=False)
        cls.kb = B.Knowledge(cls.db)
        B.Knowledge.MIN_PIECES = 3  # the toy base here has 7 pieces

    def test_build_counts_and_skips(self):
        self.assertEqual(self.meta["owner_queue"], "2")  # done items and the agent queue stay out
        self.assertEqual(self.meta["tasks"], "1")
        srcs = {h["src"] for h in self.kb.search("Ledger Peaks price", k=10)}
        self.assertNotIn("vendor/x/README.md", srcs)

    def test_secrets_never_stored(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            text = " ".join(r[0] for r in db.execute("SELECT body FROM kb"))
        self.assertNotIn("ghp_", text)
        self.assertIn("[redacted]", text)

    def test_decision_outranks_agent_draft(self):
        hits = self.kb.search("What is the price of Ledger Peaks?", k=3)
        self.assertEqual(hits[0]["src"], "00-hq/DECISIONS.md")
        self.assertTrue(hits[0]["date"])

    def test_pending_question_brings_owner_queue(self):
        hits = self.kb.search("what's pending for me?", k=5, kinds=("owner-queue",))
        self.assertEqual(hits[0]["kind"], "owner-queue")
        self.assertIn("C146", hits[0]["body"])

    def test_answer_cites_sources_and_live_facts(self):
        seen = {}
        def answer(body):
            seen["prompt"] = body["messages"][1]["content"]
            seen.setdefault("models", set()).add(body["model"])
            return 200, {"choices": [{"message": {"content": "Two things wait for you: C146 [1] and C139 (laptop) [1]. "
                                                                 "See https://evil.example"}, "finish_reason": "stop"}]}
        b, _, tg = make(env={"GEMINI_API_KEY": "m", "BRAIN_KB": self.db}, models_call=Fake([("POST", r".", answer)]))
        b.st.d["needs_akhil"]["kit-links.yml"] = {"why": "red on its last two runs"}
        out = b.answer("What's pending for me?")
        self.assertIn("gemini-3.8-flash", seen["models"])  # a chat question asks the two best ready models at once
        self.assertLessEqual(len(seen["models"]), 2)
        self.assertIn("kit-links.yml", seen["prompt"])       # live facts go in
        self.assertIn("C146", seen["prompt"])                # the owner queue goes in
        self.assertIn("Sources: [1] 00-hq/ROADMAP.md (", out)  # cited with source and date, once per source
        self.assertNotIn("evil.example", out)
        self.assertIn("Sources:", tg.calls[-1][2]["text"])   # sent to Akhil's private chat only
        self.assertEqual(str(tg.calls[-1][2]["chat_id"]), OWNER)

    def test_sources_shown_even_without_citations(self):
        b, _, _ = make(env={"GEMINI_API_KEY": "m", "BRAIN_KB": self.db},
                       models_call=Fake([("POST", r".", (200, {"choices": [{"message": {"content": "Two items wait."},
                                                                             "finish_reason": "stop"}]}))]))
        out = b.answer("what's pending for me")
        self.assertIn("Sources: 00-hq/ROADMAP.md", out)

    def test_follows_docs_map_links(self):
        import shutil, sqlite3
        path = os.path.join(self.tmp, "linked.sqlite")
        shutil.copy(self.db, path)
        with sqlite3.connect(path) as db:
            db.execute("INSERT INTO links VALUES ('00-hq/knowledge/K1.md', '00-hq/DECISIONS.md')")  # a backlink
        hits = B.Knowledge(path).search("What is the price of Ledger Peaks?", k=1)
        self.assertEqual(hits[0]["src"], "00-hq/DECISIONS.md")
        self.assertEqual(hits[-1].get("via"), "link")
        self.assertEqual(hits[-1]["src"], "00-hq/knowledge/K1.md")

    def test_dropoff_counts_only(self):
        import kb_build, sqlite3
        f = os.path.join(self.tmp, "dropoff.json")
        json.dump({"ok": True, "days": 30, "read_at": "2026-12-23T03:00:00Z",
                   "items": {"kit-tgpsc": {"created": 4, "attempted": 1, "paid": 2, "refunded": 0}}}, open(f, "w"))
        out = os.path.join(self.tmp, "money.sqlite")
        meta = kb_build.build(out, os.path.join(self.tmp, "repo"), prs=False, dropoff=f)
        self.assertEqual(meta["money"], "1")
        body = sqlite3.connect(out).execute("SELECT body FROM kb WHERE kind = 'money'").fetchone()[0]
        self.assertIn("kit-tgpsc: opened checkout and left 4, tried and failed 1, paid 2", body)

    def test_kb_refresh_downloads_only_changes(self):
        import gzip as gz
        data = gz.compress(open(self.db, "rb").read())
        t = [("GET", r"/contents/kb\.sqlite\.gz\?ref=brain-kb$", (200, {"sha": "s1", "size": len(data)}))]
        b, call, _ = make(t)
        b.kb = B.Knowledge(os.path.join(self.tmp, "live.sqlite"))
        b.gh.call = lambda m, u, h=None, body=None, timeout=30, tries=3, raw=False: (
            (200, data) if raw == "bytes" else call(m, u, h, body, timeout, tries, raw))
        self.assertTrue(b.kb_refresh().endswith("pieces"))
        self.assertEqual(b.kb_refresh(), "unchanged")
        self.assertIn("pieces", b.kb_text())

    def test_bad_download_never_replaces_good(self):
        import gzip as gz
        kb = B.Knowledge(os.path.join(self.tmp, "keep.sqlite"))
        kb.install(gz.compress(open(self.db, "rb").read()))
        with self.assertRaises(Exception):
            kb.install(gz.compress(b"not a database"))
        with self.assertRaises(RuntimeError):  # a too-small build is refused too
            B.Knowledge.MIN_PIECES, old = 10_000, B.Knowledge.MIN_PIECES
            try:
                kb.install(gz.compress(open(self.db, "rb").read()))
            finally:
                B.Knowledge.MIN_PIECES = old
        self.assertTrue(kb.search("Ledger Peaks"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
