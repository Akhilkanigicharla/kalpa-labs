"""Tests for clip_pipeline.py (yt-dlp + ClipsAI MIT vertical clipping + anti-slop gate)."""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import clip_pipeline as CP  # noqa: E402


class TestClipPipeline(unittest.TestCase):
    def test_plans_tight_vertical_clips_from_long_demo(self):
        clips = CP.plan_clips(60.0, target_sec=18.0, max_clips=3)
        self.assertEqual(len(clips), 3)
        for c in clips:
            self.assertGreaterEqual(c["duration"], 8.0)
            self.assertLessEqual(c["duration"], 25.0)

    def test_rejects_too_short_source(self):
        self.assertEqual(CP.plan_clips(4.0), [])

    def test_license_audit_keeps_agpl_out(self):
        self.assertIn("MIT", CP.LICENSE_AUDIT["clipsai"])
        self.assertIn("Unlicense", CP.LICENSE_AUDIT["yt-dlp"])
        self.assertIn("skipped", CP.LICENSE_AUDIT["postiz-app"])
        self.assertIn("skipped", CP.LICENSE_AUDIT["twring-server"])

    def test_validates_real_screen_capture_clip(self):
        res = CP.validate_clip_for_publish(
            duration_sec=16.0,
            has_audio=True,
            voice_engine="indic-parler-tts",
            caption="Watch Map Story animate Hyderabad to Goa in 8 seconds. https://kalpalabs.dpdns.org/map-story/route/ #MapStory",
        )
        self.assertTrue(res["ok"], f"Unexpected issues: {res['reasons']}")


if __name__ == "__main__":
    unittest.main()
