"""b8 Map Story: a brief file for a made-for-you video made by hand, and the 8-12 s teaser (--brief, --sample).
No network, no real models. Run: python3 08-microapps/map-story/tests/test_brief_file.py
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_service import ENV, GOOD, FakeModels, fake_render, worker  # noqa: E402
from brief_file import load_brief  # noqa: E402

BRIEF = {"topic": " How the Godavari reaches the sea ", "facts": "The Godavari starts near Nashik and flows east to the Bay of Bengal. "
         "It is about 1,465 km long.", "places": "Nashik, Rajahmundry", "lang": "en", "aspect": "9:16", "style": "atlas"}
TEASER = {"title": "The Godavari", "scenes": [
    {"duration": 5, "view": {"from": "India", "to": "Maharashtra"}, "pins": [{"place": "Nasik", "label": "Nashik", "at": 1}],
     "subtitle": "The Godavari starts near Nashik."},
    {"duration": 5, "view": "Andhra Pradesh", "card": "To the Bay of Bengal", "subtitle": "Then it meets the Bay of Bengal."},
]}


class BriefFile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.saved = (worker.MIN_SECONDS, worker.MAX_SECONDS, worker.SCENES, worker.render)
        worker.render = fake_render

    def tearDown(self):
        worker.MIN_SECONDS, worker.MAX_SECONDS, worker.SCENES, worker.render = self.saved

    def write(self, brief):
        p = os.path.join(self.dir, "brief.json")
        with open(p, "w", encoding="utf-8") as fh:
            json.dump(brief, fh)
        return p

    def test_reads_the_order_page_fields_and_trims(self):
        b = load_brief(self.write({**BRIEF, "extra": "ignored"}))
        self.assertEqual(set(b), {"topic", "facts", "places", "lang", "aspect", "style"})
        self.assertEqual(b["topic"], "How the Godavari reaches the sea")

    def test_refuses_what_the_site_refuses(self):
        for bad in ({**BRIEF, "lang": "fr"}, {**BRIEF, "aspect": "1:1"}, {**BRIEF, "style": "neon"}, {**BRIEF, "topic": "x" * 201},
                    {**BRIEF, "facts": "y" * 1201}, {**BRIEF, "topic": "  "}, ["not", "a", "brief"]):
            with self.assertRaises(SystemExit):
                load_brief(self.write(bad))

    def test_full_video_from_a_brief_file(self):
        m = FakeModels([GOOD], [{"problems": []}])
        out = os.path.join(self.dir, "full")
        self.assertEqual(worker.main(["--self-test", out, "--brief", self.write(BRIEF)], env=ENV, post=m), 0)
        writer = m.seen[0][2]
        self.assertIn("Topic: How the Godavari reaches the sea", writer[1]["content"])
        self.assertIn("Total length 20-45 seconds, 4-9 scenes", writer[0]["content"])
        self.assertTrue(os.path.exists(os.path.join(out, "story.json")))

    def test_sample_is_an_8_to_12_second_teaser(self):
        m = FakeModels([GOOD, TEASER], [{"problems": []}])   # the 21 s story is sent back as too long, the 10 s one passes
        out = os.path.join(self.dir, "sample")
        self.assertEqual(worker.main(["--self-test", out, "--brief", self.write(BRIEF), "--sample"], env=ENV, post=m), 0)
        self.assertIn("Total length 8-12 seconds, 2-4 scenes", m.seen[0][2][0]["content"])
        self.assertIn("keep the scene durations under 12 s", m.seen[1][2][-1]["content"])
        with open(os.path.join(out, "story.json"), encoding="utf-8") as fh:
            self.assertEqual(sum(s["duration"] for s in json.load(fh)["scenes"]), 10)


if __name__ == "__main__":
    unittest.main(verbosity=1)
