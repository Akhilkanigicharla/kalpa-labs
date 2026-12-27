#!/usr/bin/env python3
"""Tests for hyperframes_reel.py (Apache-2.0 heygen-com/hyperframes composition builder)."""
import pathlib
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE))
import hyperframes_reel as hf  # noqa: E402


class HyperframesReelTests(unittest.TestCase):
    def test_writes_seekable_1080x1920_composition(self):
        script = ROOT / "00-hq" / "knowledge" / "M-b4-tab-lifeboat-2026w52-reel.md"
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = pathlib.Path(tmp) / "comp"
            idx = hf.write_composition(script, out_dir)
            self.assertTrue(idx.exists())
            body = idx.read_text(encoding="utf-8")
            self.assertIn('data-hyperframes-width="1080"', body)
            self.assertIn('data-hyperframes-height="1920"', body)
            self.assertIn("window.__HYPERFRAMES_SEEK__", body)
            self.assertNotIn("https://cdn.", body)  # zero external CDN fetches

    def test_rejects_empty_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = pathlib.Path(tmp) / "empty.md"
            bad.write_text("# No scenes here\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                hf.write_composition(bad, pathlib.Path(tmp) / "out")


if __name__ == "__main__":
    unittest.main()
