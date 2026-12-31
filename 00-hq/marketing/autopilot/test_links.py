#!/usr/bin/env python3
"""Tests for links.py (source tags on our own links). python3 -m pytest 00-hq/marketing/autopilot/test_links.py"""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from links import tagged  # noqa: E402


class Tagged(unittest.TestCase):
    def test_own_links_get_the_channel_and_campaign(self):
        self.assertEqual(tagged("https://kalpalabs.dpdns.org/tab-lifeboat/", "telegram", "M-b4-tab-lifeboat-2026w52"),
                         "https://kalpalabs.dpdns.org/tab-lifeboat/?utm_source=telegram&utm_campaign=m-b4-tab-lifeboat-2026w52")
        self.assertEqual(tagged("https://kalpalabs.dpdns.org/kits/app/?x=1", "bluesky"), "https://kalpalabs.dpdns.org/kits/app/?x=1&utm_source=bluesky")

    def test_other_sites_tagged_links_and_no_link_stay(self):
        self.assertEqual(tagged("https://chromewebstore.google.com/detail/x", "telegram"), "https://chromewebstore.google.com/detail/x")
        self.assertEqual(tagged("https://kalpalabs.dpdns.org/?utm_source=a", "telegram"), "https://kalpalabs.dpdns.org/?utm_source=a")
        self.assertEqual(tagged("https://kalpalabs.dpdns.org/", ""), "https://kalpalabs.dpdns.org/")
        self.assertIsNone(tagged(None, "telegram"))


if __name__ == "__main__":
    unittest.main()
