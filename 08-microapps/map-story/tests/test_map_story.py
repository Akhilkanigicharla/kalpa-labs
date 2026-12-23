"""Tests for the map-story skill. Run: python3 08-microapps/map-story/tests/test_map_story.py"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(HERE, "skill", "map-story")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(HERE, "tools"))

from mapstory.geo import World  # noqa: E402
from mapstory.story import StoryError, normalise  # noqa: E402
from mapstory.text import needs_indic, runs, shaping_ok  # noqa: E402

RENDER = os.path.join(SKILL, "scripts", "render.py")
WORLD = World()
TINY = {"aspect": "9:16", "fps": 10, "scenes": [
    {"duration": 1.2, "view": {"from": "India", "to": "Telangana"}, "highlight": ["Telangana"],
     "pins": [{"place": "Hyderabad, IND", "label": "హైదరాబాద్"}], "stamp": "2014",
     "subtitle": "Telangana: India's newest state."},
    {"duration": 1.0, "view": {"around": [72.8, 20.9], "span": 1},
     "routes": [{"from": [72.58, 23.06], "to": [72.81, 20.91], "at": 0.1, "dur": 0.7, "label": "390 km"}],
     "number": {"value": "₹1,930", "label": "a <b>test</b> label"}, "card": "O'Brien's 🚢 card"},
]}


def run(*args, timeout=600):
    return subprocess.run([sys.executable, RENDER, *args], capture_output=True, text=True, timeout=timeout)


class Frontmatter(unittest.TestCase):
    def test_skill_md_meets_anthropic_limits(self):
        text = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
        self.assertIsNotNone(m, "SKILL.md must start with name + description frontmatter")
        name, desc = m.group(1), m.group(2)
        self.assertRegex(name, r"^[a-z0-9-]{1,64}$")
        self.assertNotIn("claude", name)
        self.assertNotIn("anthropic", name)
        self.assertLessEqual(len(desc), 1024)
        self.assertNotRegex(desc, r"<[^>]+>")
        self.assertLess(len(text.splitlines()), 500, "keep SKILL.md short; details go in references/")

    def test_licences_shipped(self):
        self.assertTrue(os.path.exists(os.path.join(SKILL, "assets", "fonts", "OFL.txt")))
        self.assertTrue(os.path.exists(os.path.join(SKILL, "LICENSE.md")))


class Lookup(unittest.TestCase):
    def test_regions(self):
        self.assertEqual(WORLD.region("IND")["iso"], "IND")
        self.assertEqual(WORLD.region("india")["iso"], "IND")
        self.assertEqual(WORLD.region("Telangana")["name"], "Telangana")
        self.assertEqual(WORLD.region("USA")["iso"], "USA")

    def test_india_outline_is_point_of_view_file(self):
        b = WORLD.region("IND")["bbox"]
        self.assertGreaterEqual(b[3], 36.9, "India's official outline reaches about 37 N")

    def test_places(self):
        lon, lat = WORLD.place("Hyderabad")
        self.assertAlmostEqual(lon, 78.48, places=1)  # the bigger Hyderabad (India) wins
        lon, lat = WORLD.place("Hyderabad, PAK")
        self.assertAlmostEqual(lon, 68.37, places=1)
        self.assertEqual(WORLD.place([10, 20]), (10.0, 20.0))
        self.assertAlmostEqual(WORLD.place("Washington DC")[0], -77.0, places=0)

    def test_bad_names_suggest(self):
        with self.assertRaises(KeyError) as e:
            WORLD.region("Telengana")
        self.assertIn("telangana", e.exception.args[0])
        with self.assertRaises(KeyError):
            WORLD.place([200, 10])

    def test_views(self):
        self.assertEqual(len(WORLD.view("world")), 4)
        w, s, e, n = WORLD.view("Russia")
        self.assertLess(e - w, 200, "Russia's box must not span the whole globe")
        box = WORLD.view({"fit": ["United Kingdom", "India"]})
        self.assertLess(box[0], 0)
        self.assertGreater(box[2], 90)


class Story(unittest.TestCase):
    def test_examples_pass(self):
        for f in os.listdir(os.path.join(SKILL, "examples")):
            with self.subTest(f=f):
                story = json.load(open(os.path.join(SKILL, "examples", f), encoding="utf-8"))
                s, _ = normalise(story, WORLD)
                self.assertTrue(s["scenes"])

    def test_all_problems_listed_at_once(self):
        bad = {"aspect": "3:2", "scenes": [{"duration": 99, "view": "Atlantis", "highlight": ["Nowhere"],
                                            "pins": ["Gotham"], "colour": "red"}]}
        with self.assertRaises(StoryError) as e:
            normalise(bad, WORLD)
        msg = str(e.exception)
        for part in ("aspect", "duration", "Atlantis", "Nowhere", "Gotham", "unknown keys"):
            self.assertIn(part, msg)

    def test_empty_and_wrong_types(self):
        for bad in ({}, {"scenes": []}, {"scenes": ["x"]}, {"scenes": [{"subtitle": "a" * 300}]}):
            with self.subTest(bad=bad), self.assertRaises(StoryError):
                normalise(bad, WORLD)


class Text(unittest.TestCase):
    def test_script_runs(self):
        self.assertTrue(needs_indic("హైదరాబాద్"))
        self.assertTrue(needs_indic("भारत"))
        self.assertFalse(needs_indic("India 2014"))
        faces = [f for _, f in runs("2 జూన్ 2014: new", "serif-bold")]
        self.assertIn("telugu", faces)
        self.assertEqual(faces[0], "serif-bold")

    @unittest.skipUnless(shaping_ok(), "no libraqm/libfribidi here; render.py warns users in this case")
    def test_telugu_shapes_narrower_than_unjoined(self):
        from mapstory.text import measure
        joined = measure("రాష్ట్రం", "telugu", 60)[0]
        self.assertGreater(joined, 50)


class Render(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        cls.story = os.path.join(cls.tmp, "tiny.json")
        json.dump(TINY, open(cls.story, "w", encoding="utf-8"), ensure_ascii=False)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_check_and_find(self):
        r = run("check", self.story)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("OK: 2 scenes", r.stdout)
        self.assertIn("Telangana", run("find", "telan").stdout)

    def test_bad_story_exit_code(self):
        p = os.path.join(self.tmp, "bad.json")
        open(p, "w").write("{not json")
        r = run("check", p)
        self.assertEqual(r.returncode, 2)
        self.assertIn("not valid JSON", r.stderr)

    def test_stills(self):
        out = os.path.join(self.tmp, "sheet.png")
        r = run("stills", self.story, "-o", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        from PIL import Image
        self.assertGreater(Image.open(out).width, 300)

    @unittest.skipUnless(shutil.which("ffmpeg"), "needs ffmpeg")
    def test_video_resume_and_length(self):
        out = os.path.join(self.tmp, "tiny.mp4")
        r = run("video", self.story, "-o", out, "--draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=width,height",
                                "-of", "json", out], capture_output=True, text=True).stdout
        info = json.loads(probe)
        self.assertAlmostEqual(float(info["format"]["duration"]), 2.2, delta=0.15)
        self.assertEqual((info["streams"][0]["width"], info["streams"][0]["height"]), (540, 960))
        again = run("video", self.story, "-o", out, "--draft")
        self.assertEqual(again.stdout.count("cached"), 2, "a second run must reuse finished scenes")

    def test_partial_stop(self):
        out = os.path.join(self.tmp, "partial.mp4")
        r = run("video", self.story, "-o", out, "--draft", "--max-seconds", "0.001", "--work",
                os.path.join(self.tmp, "p_parts"))
        if shutil.which("ffmpeg"):
            self.assertEqual(r.returncode, 3)
            self.assertIn("PARTIAL", r.stdout)

    def test_gif_when_no_ffmpeg(self):
        out = os.path.join(self.tmp, "nogif.mp4")
        env = dict(os.environ, PATH=self.tmp)  # an empty PATH hides ffmpeg
        r = subprocess.run([sys.executable, RENDER, "video", self.story, "-o", out, "--draft"],
                           capture_output=True, text=True, env=env, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.tmp, "nogif.gif")))


class TravelModes(unittest.TestCase):
    """Vehicle icons and a distance counter (ideas from TripTrail and Map My Trip, MIT; no code copied)."""

    def story(self, **route):
        r = {"from": "Hyderabad", "to": "Delhi", "at": 0.2, "dur": 2, **route}
        return {"aspect": "9:16", "scenes": [{"duration": 3, "view": {"fit": ["India"]}, "routes": [r]}]}

    def test_checks(self):
        s, _ = normalise(self.story(mode="plane", distance={"unit": "km", "total": 1250}), WORLD)
        self.assertEqual(s["scenes"][0]["_routes"][0]["_distance"], {"unit": "km", "total": 1250})
        with self.assertRaises(StoryError) as e:
            normalise(self.story(mode="rocket", distance={"unit": "furlong", "total": -1}), WORLD)
        self.assertIn("mode must be one of plane, train, car, bus, boat", str(e.exception))
        self.assertIn("distance must be", str(e.exception))

    def test_distance_and_heading(self):
        from mapstory.scene import SceneRenderer
        s, _ = normalise(self.story(mode="plane", distance="km"), WORLD)
        sc = s["scenes"][0]
        r = SceneRenderer(WORLD, s, sc, 0, 270, 480)
        route = sc["_routes"][0]
        cam = r.cam(3.0)
        drawn, ang, km, total, p = r._head(cam, route, 3.0)
        self.assertEqual(p, 1.0)
        self.assertAlmostEqual(km, total)
        # Hyderabad to Delhi is about 1,250 km in a straight line (great circle); allow for city-centre points
        self.assertTrue(1180 < total < 1330, total)
        # Delhi is north of Hyderabad, so the plane points up the screen (negative y)
        self.assertLess(math.sin(ang), -0.8)
        self.assertIsNone(r._head(cam, route, 0.1))  # not started yet
        for mode in ("plane", "train", "car", "bus", "boat"):
            route["mode"] = mode
            for t in (0.5, 1.4, 2.6):
                self.assertEqual(r.frame(t).size, (270, 480))


class Sizes(unittest.TestCase):
    def test_every_aspect_gives_even_frames(self):
        import render
        for aspect in ("9:16", "16:9", "1:1", "4:5"):
            for draft in (False, True):
                W, H = render.size_of({"aspect": aspect}, draft)
                self.assertEqual((W % 2, H % 2), (0, 0), f"{aspect} draft={draft} gives {W}x{H}")


class Package(unittest.TestCase):
    def test_zip_root_is_skill_folder(self):
        import package
        tmp = tempfile.mkdtemp()
        try:
            path = package.build(tmp)
            names = zipfile.ZipFile(path).namelist()
            self.assertIn("map-story/SKILL.md", names)
            self.assertTrue(all(n.startswith("map-story/") for n in names))
            self.assertFalse(any("__pycache__" in n for n in names))
            self.assertLess(os.path.getsize(path), 5 * 1024 * 1024)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main(verbosity=1)
