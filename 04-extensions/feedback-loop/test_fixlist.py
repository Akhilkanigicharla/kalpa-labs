import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fixlist


class TestFixlist(unittest.TestCase):
    def test_ranking_and_topics(self):
        items = [
            {"source": "review", "text": "my tabs are lost after crash", "stars": 1, "at": "2026-12-28"},
            {"source": "review", "text": "tabs gone, not restored", "stars": 2, "at": "2026-12-29"},
            {"source": "uninstall", "text": "slow and lag on startup", "stars": 3, "at": "2026-12-30"},
            {"source": "support", "text": "how do i export my data", "stars": None, "at": "2026-12-30"},
            {"source": "review", "text": "wish it had a feature", "stars": 4, "at": "2026-12-31"},
        ]
        groups = fixlist.group(items)
        # lost tabs (2), slow (1), sync or backup (1), wish (1)
        # Sort order: count desc, then avg_stars asc, then topic
        self.assertEqual(groups[0]["topic"], "lost tabs")
        self.assertEqual(groups[0]["count"], 2)
        self.assertEqual(groups[0]["avg_stars"], 1.5)
        
        # Remaining have count 1. 
        # slow (3.0), wish (4.0), sync or backup (None)
        # Order for count 1: avg_stars asc (3.0, 4.0, None)
        self.assertEqual(groups[1]["topic"], "slow")
        self.assertEqual(groups[1]["avg_stars"], 3.0)
        self.assertEqual(groups[2]["topic"], "wish")
        self.assertEqual(groups[2]["avg_stars"], 4.0)
        self.assertEqual(groups[3]["topic"], "sync or backup")
        self.assertIsNone(groups[3]["avg_stars"])

    def test_hidden_personal_details(self):
        items = [
            {"source": "review", "text": "email me at bob@example.com or call 1234567890 for help", "stars": 2, "at": "2026-12-28"},
        ]
        groups = fixlist.group(items)
        ex = groups[0]["examples"][0]
        self.assertNotIn("bob@example.com", ex)
        self.assertNotIn("1234567890", ex)
        self.assertIn("[hidden]", ex)

    def test_truncation_and_newlines(self):
        long_text = ("line one\nline two " + "x" * 200)
        items = [{"source": "review", "text": long_text, "stars": 5, "at": "2026-12-28"}]
        groups = fixlist.group(items)
        ex = groups[0]["examples"][0]
        self.assertLessEqual(len(ex), 140)
        self.assertNotIn("\n", ex)

    def test_empty_list_markdown(self):
        md = fixlist.to_markdown([], "2026-W52")
        self.assertIn("# Fix list, week 2026-W52", md)
        self.assertIn("No feedback this week.", md)

    def test_bad_items_skipped(self):
        items = [
            {"source": "review", "text": "", "stars": 1, "at": "2026-12-28"},
            {"source": "review", "text": None, "stars": 1, "at": "2026-12-28"},
            {"source": "review", "text": 123, "stars": 1, "at": "2026-12-28"},
            "not a dict",
            {"source": "review", "text": "   ", "stars": 1, "at": "2026-12-28"},
        ]
        groups = fixlist.group(items)
        self.assertEqual(groups, [])

    def test_examples_capped_at_three(self):
        items = [{"source": "review", "text": "wish feature %d" % i, "stars": 4, "at": "2026-12-28"} for i in range(5)]
        groups = fixlist.group(items)
        self.assertEqual(len(groups[0]["examples"]), 3)

    def test_sort_by_count_then_avg_then_topic(self):
        items = [
            {"source": "review", "text": "slow app", "stars": 5, "at": "2026-12-28"},
            {"source": "review", "text": "slow again", "stars": 5, "at": "2026-12-28"},
            {"source": "review", "text": "slow third", "stars": 1, "at": "2026-12-28"},
            {"source": "review", "text": "wish one", "stars": 5, "at": "2026-12-28"},
            {"source": "review", "text": "wish two", "stars": 5, "at": "2026-12-28"},
            {"source": "review", "text": "wish three", "stars": 5, "at": "2026-12-28"},
        ]
        groups = fixlist.group(items)
        # slow: count 3, avg 3.66...
        # wish: count 3, avg 5.0
        self.assertEqual(groups[0]["topic"], "slow")
        self.assertEqual(groups[0]["count"], 3)
        self.assertEqual(groups[1]["topic"], "wish")
        self.assertEqual(groups[1]["count"], 3)


if __name__ == "__main__":
    unittest.main()
