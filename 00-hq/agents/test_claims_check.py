#!/usr/bin/env python3
"""Tests for claims_check.py, product_facts.py and the open-question gate. python3 00-hq/agents/test_claims_check.py"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import claims_check  # noqa: E402
import draft_checks  # noqa: E402
import product_facts  # noqa: E402

ROOT = draft_checks.ROOT
with open(os.path.join(ROOT, "00-hq/marketing/launch/tab-lifeboat-facts.md"), encoding="utf-8") as _f:
    SHEET = _f.read()


def issues(text):
    return draft_checks.check(text, SHEET, kind="mkt_copy")


class Gate(unittest.TestCase):
    def test_bad_drafts_fail(self):
        self.assertTrue(any("open question" in i for i in issues("Steps: Settings → On startup (UNVERIFIED).")))
        self.assertTrue(any("open question" in i for i in issues("NEEDS AKHIL: what data is stored?")))
        self.assertTrue(any("opens soon" in i for i in issues("Reply JOIN, Tab Lifeboat opens soon.")))
        self.assertTrue(any("cloud" in i for i in issues("Tab Lifeboat backs up each tab to the cloud.")))
        self.assertTrue(any("$2.99" in i for i in issues("Pro costs $2.99 a month.")))
        self.assertTrue(any("delete your account" in i for i in issues("You can delete your account at any time.")))

    def test_a_true_post_passes(self):
        post = ("Chrome crashed and took your tabs with it? Tab Lifeboat takes a snapshot every few minutes and brings back "
                "your windows and tab groups in one click. It is free in the Chrome Web Store, with no account, and your tabs "
                "stay on your computer: https://chromewebstore.google.com/detail/kkdmhgljkdoclnifiegbiaklgjmnbfcc")
        self.assertEqual(issues(post), [])

    def test_cli_fails_bad_file_and_passes_good_one(self):
        with tempfile.TemporaryDirectory() as d:
            bad, good = os.path.join(d, "bad.md"), os.path.join(d, "good.md")
            open(bad, "w").write("# x\n_Agent: test_\n\nTab Lifeboat opens soon. Reply JOIN.\n")
            open(good, "w").write("# x\n_Agent: test_\n\nTab Lifeboat imports OneTab and Session Buddy sessions, with a preview first.\n")
            self.assertEqual(claims_check.main(["tab-lifeboat-facts.md", bad]), 1)
            self.assertEqual(claims_check.main(["tab-lifeboat-facts.md", good]), 0)


class Sheets(unittest.TestCase):
    def test_task_naming_a_product_gets_its_sheet(self):
        self.assertIn("tab-lifeboat-facts.md", product_facts.sheet({"title": "Tab Lifeboat FAQ"}, ROOT))
        self.assertIn("map-story-facts.md", product_facts.sheet({"details": "a Map Story reel"}, ROOT))
        self.assertEqual(product_facts.sheet({"title": "GATE CS notes"}, ROOT), "")


class RealOldDrafts(unittest.TestCase):
    def test_the_three_bad_tab_lifeboat_drafts_of_december_fail(self):
        """Proof on the real files the coordinator named (25 Dec 2026): each must fail, and for the reasons we know."""
        import subprocess
        root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
        files = [os.path.join(root, "00-hq/knowledge", f) for f in ("R-b4-outreach-20261220.md", "R-b4-faq-20261219.md", "R-b4-seo-20261223.md")]
        if not all(os.path.exists(f) for f in files):
            self.skipTest("old drafts not in this checkout")
        r = subprocess.run([sys.executable, os.path.join(root, "00-hq/agents/claims_check.py"),
                            os.path.join(root, "00-hq/marketing/launch/tab-lifeboat-facts.md"), *files], capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertEqual(r.stdout.count("FAIL"), 3, r.stdout)
        for must in ("UNVERIFIED", "NEEDS AKHIL", "opens soon", "$1.99", "coming soon"):
            self.assertIn(must.lower(), r.stdout.lower(), must)


if __name__ == "__main__":
    unittest.main()
