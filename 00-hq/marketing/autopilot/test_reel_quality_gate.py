"""Tests for reel_quality_gate.py (blocks static Pillow slop, silent videos, and >25s bloat)."""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import reel_quality_gate as RG  # noqa: E402


class TestReelQualityGate(unittest.TestCase):
    def test_blocks_static_pillow_slop_and_40s_bloat(self):
        bad = {
            "renderer": "pillow-fallback",
            "duration_sec": 40.8,
            "has_audio": True,
            "voice_engine": "espeak-ng",
            "caption": "In today's fast-paced world, let's delve into this game-changer! #a #b #c #d #e #f",
        }
        r = RG.evaluate_reel(bad)
        self.assertFalse(r["ok"])
        self.assertTrue(any("blocked_renderer" in x for x in r["reasons"]))
        self.assertTrue(any("bad_pacing" in x for x in r["reasons"]))
        self.assertTrue(any("weak_voice" in x for x in r["reasons"]))
        self.assertTrue(any("ai_slop_phrase" in x for x in r["reasons"]))

    def test_accepts_tight_screen_capture_reel_with_neural_voice(self):
        good = {
            "renderer": "hyperframes",
            "duration_sec": 16.5,
            "has_audio": True,
            "voice_engine": "indic-parler-tts",
            "caption": "Hyderabad to Goa animated in 8 seconds — no After Effects needed. https://kalpalabs.dpdns.org/map-story/route/ #MapStory",
        }
        r = RG.evaluate_reel(good)
        self.assertTrue(r["ok"], f"Unexpected reasons: {r['reasons']}")
        self.assertEqual(r["score"], 100)


if __name__ == "__main__":
    unittest.main()
