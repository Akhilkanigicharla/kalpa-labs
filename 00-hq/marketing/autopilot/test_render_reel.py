#!/usr/bin/env python3
"""Tests for render_reel.py: verifies parsing of real Natya reel scripts and card rendering."""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import render_reel as rr  # noqa: E402


class RenderReelTests(unittest.TestCase):
    def test_parses_tab_lifeboat_and_tracker_reels(self):
        for name in ("M-b4-tab-lifeboat-2026w52-reel.md", "M-b3-tracker-2026w52-reel.md"):
            p = ROOT / "00-hq" / "knowledge" / name
            scenes, caption = rr.parse_reel(p.read_text(encoding="utf-8"))
            self.assertEqual(len(scenes), 5, name)
            self.assertTrue(all(s["dur"] >= 2 and s["say"] and s["headline"] for s in scenes), name)
            self.assertTrue(caption, name)

    def test_extracts_quoted_on_screen_headline(self):
        line = 'SCENE 1 (0-3s): SAY: Browser crash wiped your open tabs again? | SHOW: On-screen text: "Browser crash wiped your tabs?" Clip.'
        scenes, _ = rr.parse_reel(line)
        self.assertEqual(scenes[0]["headline"], "Browser crash wiped your tabs?")
        self.assertEqual(scenes[0]["dur"], 3)


if __name__ == "__main__":
    unittest.main()
