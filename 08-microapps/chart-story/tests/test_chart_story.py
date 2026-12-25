"""Tests for the chart-story skill. Run: python3 08-microapps/chart-story/tests/test_chart_story.py"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(HERE, "skill", "chart-story")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
sys.path.insert(0, os.path.join(HERE, "tools"))

from chartstory.fmt import fmt, group_indian, nice_step, number, short  # noqa: E402
from chartstory.scenes import Race, make  # noqa: E402
from chartstory.story import StoryError, fill, normalise, num, read_csv  # noqa: E402
from chartstory.text import shaping_ok  # noqa: E402

RENDER = os.path.join(SKILL, "scripts", "render.py")
TINY = {"aspect": "9:16", "title": "Tiny", "credit": "Test numbers", "unit": {"prefix": "₹", "style": "indian"}, "scenes": [
    {"type": "race", "duration": 2.0, "periods": ["2020", "2021", "2022"],
     "series": {"A": [10, 30, 50], "B": [20, 25, 30], "C": [5, None, 60]}, "top": 3, "highlight": ["A"],
     "subtitle": "A passes B, then C passes both."},
    {"type": "line", "duration": 1.5, "periods": ["1", "2", "3"], "series": {"తెలుగు": [1, 2, 3], "B": [3, 2, 1]}},
    {"type": "compare", "duration": 1.2, "items": [{"label": "Then", "value": 5}, {"label": "Now", "value": "12,345"}]},
    {"type": "card", "duration": 1.0, "text": "O'Brien's <b>card</b> 🚢", "small": "small line"},
]}


def run(*args, timeout=600):
    return subprocess.run([sys.executable, RENDER, *args], capture_output=True, text=True, timeout=timeout)


def write(d, story, name="s.json"):
    p = os.path.join(d, name)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(story, fh, ensure_ascii=False)
    return p


class Frontmatter(unittest.TestCase):
    def test_skill_md_meets_anthropic_limits(self):
        text = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
        m = re.match(r"---\nname: (.+)\ndescription: (.+)\n---\n", text)
        self.assertTrue(m)
        name, desc = m.group(1).strip(), m.group(2).strip()
        self.assertRegex(name, r"^[a-z0-9-]{1,64}$")
        self.assertNotIn("claude", name)
        self.assertNotIn("anthropic", name)
        self.assertLessEqual(len(desc), 1024)
        for ref in re.findall(r"\]\(([^)]+)\)", text):
            self.assertTrue(os.path.exists(os.path.join(SKILL, ref)), ref)

    def test_licences_shipped(self):
        self.assertTrue(os.path.exists(os.path.join(SKILL, "assets", "fonts", "OFL.txt")))
        lic = open(os.path.join(SKILL, "LICENSE.md"), encoding="utf-8").read()
        self.assertIn("CC BY 4.0", lic)
        self.assertIn("SIL Open Font License", lic)
        self.assertNotIn("Map Story", lic)


class Numbers(unittest.TestCase):
    def test_indian_and_western_grouping(self):
        self.assertEqual(group_indian(1234567), "12,34,567")
        self.assertEqual(group_indian(999), "999")
        self.assertEqual(number(1234567.4, 0, "western"), "1,234,567")
        self.assertEqual(number(-1234.5, 1, "indian"), "-1,234.5")
        self.assertEqual(short(3.4e7, "indian"), "3.4 Cr")
        self.assertEqual(short(2.5e9), "2.5B")
        self.assertEqual(fmt(1.45e9, {"scale": 1e7, "suffix": " కోట్లు"}), "145 కోట్లు")
        self.assertEqual(fmt(None, {}), "–")

    def test_numbers_as_people_type_them(self):
        for text, want in (("₹1,200", 1200), ("Rs. 500", 500), ("Rs 1,200", 1200), ("INR 75", 75), ("$1,234.5", 1234.5), ("12,34,567", 1234567), ("1,00,00,000", 1e7),
                           ("12.5%", 12.5), ("-3,000", -3000), ("2,5", 2.5), ("€ 1.234,5", 1234.5), ("1.234.567", 1234567), ("0,125", 0.125), ("1e6", 1e6),
                           ("1,2,3", "bad"), ("1,234,56", "bad"), ("five", "bad"), ("5 apples", "bad"), ("", None), (7, 7.0)):
            self.assertEqual(num(text), want, text)

    def test_nice_steps(self):
        for span, want in ((29.3, 10), (1450, 500), (0.9, 0.25), (0, 1)):
            self.assertAlmostEqual(nice_step(span, 4), want)


class StoryChecks(unittest.TestCase):
    def test_tiny_story_is_fine_and_gaps_are_filled(self):
        s, warns = normalise(json.loads(json.dumps(TINY)))
        self.assertEqual(s["scenes"][0]["series"]["C"], [5, 32.5, 60])
        self.assertEqual(s["scenes"][2]["items"][1]["value"], 12345)
        self.assertTrue(any("empty value" in w for w in warns))
        self.assertEqual(s["_names"][:3], ["A", "B", "C"])

    def test_every_problem_listed_at_once(self):
        bad = {"aspect": "3:2", "style": "neon", "fps": 12, "unit": {"style": "roman"}, "scenes": [
            {"type": "pie", "duration": 3},
            {"type": "race", "duration": 0, "periods": ["a", "b"], "series": {"X": [1]}, "top": 99},
            {"type": "race", "duration": 3, "periods": ["a", "b"], "series": {"Y": [1, -2]}, "highlight": ["Z"]},
            {"type": "compare", "duration": 3, "items": [{"label": "only"}]},
            {"type": "card", "duration": 3, "colour": "red"},
        ]}
        with self.assertRaises(StoryError) as cm:
            normalise(bad)
        msg = str(cm.exception)
        for part in ("aspect '3:2'", "style 'neon'", "fps", "unit: style", "type must be", "duration must be",
                     "has 1 values for 2 periods", "top must be", "negative value", "highlight 'Z'",
                     "compare needs", "unknown key 'colour'", "card needs 'text'"):
            self.assertIn(part, msg)

    def test_csv_wide_format(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.csv")
            with open(p, "w", encoding="utf-8-sig") as fh:
                fh.write("year,India,China\n2000,\"1,05,79,22,733\",1262645000\n2001,,1271850000\n2002,1094000000,\n")
            periods, series = read_csv(p)
            self.assertEqual(periods, ["2000", "2001", "2002"])
            self.assertEqual(series["India"][0], 1057922733)
            self.assertIsNone(series["India"][1])
            story = {"scenes": [{"type": "line", "duration": 3, "csv": "x.csv"}], "_dir": d}
            s, _ = normalise(story)
            self.assertEqual(len(s["scenes"][0]["series"]["China"]), 3)

    def test_fill(self):
        self.assertEqual(fill([None, 2, None, 4, None]), [2, 2, 3, 4, 4])

    def test_too_long_video(self):
        sc = {"type": "card", "duration": 60, "text": "x"}
        with self.assertRaises(StoryError) as cm:
            normalise({"scenes": [sc, sc, sc, sc]})
        self.assertIn("180", str(cm.exception))


class Drawing(unittest.TestCase):
    def test_race_ranks_settle_and_values_end_exact(self):
        s, _ = normalise(json.loads(json.dumps(TINY)))
        r = make(s, s["scenes"][0], 0, 540, 960)
        self.assertIsInstance(r, Race)
        vals, pos, period = r.at(s["scenes"][0]["duration"])
        self.assertEqual(period, "2022")
        self.assertEqual([round(v) for v in vals], [50, 30, 60])
        self.assertEqual([round(p) for p in pos], [1, 2, 0])
        vals0, pos0, p0 = r.at(0)
        self.assertEqual(p0, "2020")
        self.assertEqual([round(p) for p in pos0], [1, 0, 2])

    def test_race_extras_from_open_source_races(self):
        story = json.loads(json.dumps(TINY))
        race = story["scenes"][0]
        race.update({"cumulative": True, "fixed_scale": True, "summary": "All three:",
                     "marker": {"kind": "median", "label": "Middle"}})
        s, _ = normalise(story)
        sc = s["scenes"][0]
        raw = TINY["scenes"][0]["series"]
        for name, vals in sc["series"].items():  # running sums, with gaps filled first
            self.assertAlmostEqual(vals[-1], sum(fill([None if v is None else float(v) for v in raw[name]])))
        r = make(s, sc, 0, 540, 960)
        self.assertEqual(r.fixed_max, max(max(v) for v in sc["series"].values()))
        for t in (0, sc["duration"] / 2, sc["duration"]):
            self.assertEqual(r.frame(t).size, (540, 960))
        self.assertEqual(sc["_marker"], {"kind": "median", "label": "Middle"})
        bad = json.loads(json.dumps(TINY))
        bad["scenes"][0].update({"cumulative": "yes", "marker": "mode", "summary": "x" * 41, "fixed_scale": 1})
        bad["scenes"][1]["summary"] = "Total"
        with self.assertRaises(StoryError) as cm:
            normalise(bad)
        msg = str(cm.exception)
        for part in ("cumulative must be true or false", "marker must be", "summary must be a short label",
                     "fixed_scale must be true or false", "'summary' only works in a race scene"):
            self.assertIn(part, msg)

    def test_every_scene_draws_at_every_size(self):
        s, _ = normalise(json.loads(json.dumps(TINY)))
        for W, H in ((540, 960), (960, 540), (540, 540)):
            for i, sc in enumerate(s["scenes"]):
                for t in (0, sc["duration"] / 2, sc["duration"]):
                    im = make(s, sc, i, W, H).frame(t)
                    self.assertEqual(im.size, (W, H))


class Commands(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_check_examples(self):
        for f in sorted(os.listdir(os.path.join(SKILL, "examples"))):
            if f.endswith(".json"):
                r = run("check", os.path.join(SKILL, "examples", f))
                self.assertEqual(r.returncode, 0, f + r.stderr)
                self.assertIn("OK:", r.stdout)

    def test_check_reports_problems(self):
        r = run("check", write(self.d, {"scenes": [{"type": "race", "duration": 3}]}))
        self.assertEqual(r.returncode, 2)
        self.assertIn("periods", r.stderr)

    def test_stills(self):
        out = os.path.join(self.d, "sheet.png")
        r = run("stills", write(self.d, TINY), "-o", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.getsize(out) > 10000)

    @unittest.skipUnless(shutil.which("ffmpeg"), "no ffmpeg")
    def test_video_resume_and_partial(self):
        p = write(self.d, TINY)
        out = os.path.join(self.d, "v.mp4")
        r = run("video", p, "-o", out, "--draft", "--max-seconds", "0.001")
        self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
        self.assertIn("PARTIAL", r.stdout)
        r = run("video", p, "-o", out, "--draft", "--crf", "30")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = run("video", p, "-o", out, "--draft", "--crf", "30")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.count("cached"), 4)
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", out],
                               capture_output=True, text=True).stdout.strip()
        self.assertEqual(probe, "540,960")

    @unittest.skipUnless(shutil.which("ffmpeg"), "no ffmpeg")
    def test_odd_sizes_become_even(self):
        story = dict(TINY, aspect="4:5", scenes=TINY["scenes"][3:])
        r = run("video", write(self.d, story), "-o", os.path.join(self.d, "o.mp4"), "--draft")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_gif_without_ffmpeg(self):
        story = dict(TINY, scenes=TINY["scenes"][2:])
        env = dict(os.environ, PATH=tempfile.mkdtemp())
        r = subprocess.run([sys.executable, RENDER, "video", write(self.d, story), "-o", os.path.join(self.d, "o.mp4")],
                           capture_output=True, text=True, env=env, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.exists(os.path.join(self.d, "o.gif")))

    @unittest.skipUnless(shaping_ok(), "Pillow without libraqm")
    def test_indic_examples_render(self):
        for f in ("india-china-population-te.json", "population-race-hi.json"):
            r = run("stills", os.path.join(SKILL, "examples", f), "-o", os.path.join(self.d, f + ".png"))
            self.assertEqual(r.returncode, 0, f + r.stderr)


class Package(unittest.TestCase):
    def test_zip_layout(self):
        import package
        with tempfile.TemporaryDirectory() as d:
            path = package.build(d)
            self.assertRegex(os.path.basename(path), r"^chart-story-v\d+\.\d+\.\d+\.zip$")
            with zipfile.ZipFile(path) as z:
                names = z.namelist()
            self.assertIn("chart-story/SKILL.md", names)
            self.assertIn("chart-story/assets/fonts/OFL.txt", names)
            self.assertTrue(all(n.startswith("chart-story/") for n in names))
            self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))
            self.assertLess(os.path.getsize(path), 2 * 1024 * 1024)
            again = package.build(d + "/b")
            with open(path, "rb") as a, open(again, "rb") as b:
                self.assertEqual(a.read(), b.read())


if __name__ == "__main__":
    unittest.main(verbosity=1)
