#!/usr/bin/env python3
"""The 155 rules stay 155, and a doubtful answer never turns into a pass."""
import collections, json, re, sys, tempfile, unittest, urllib.error
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import eye, ui155  # noqa: E402

RULES = ui155.RULES["rules"]
PAGE = {"page": "/", "page_colour": "250,250,248", "hues": 2, "radii": ["8px"], "nav": True, "sideways": 0, "noindex": False, "og": True, "desc": True, "title": True}
SEEN = {"probe": [PAGE], "slop": [], "has404": True}
P = ui155.PRODUCTS["products"][0]


class Standard(unittest.TestCase):
    def test_155_rules_in_his_six_lists(self):
        self.assertEqual([r["n"] for r in RULES], list(range(1, 156)))
        self.assertEqual(len({r["id"] for r in RULES}), 155)
        self.assertEqual(collections.Counter(r["list"] for r in RULES),
                         {"AI look": 63, "App patterns": 20, "Polish": 17, "Transitions": 20, "Micro-interactions": 20, "Forms": 15})
        self.assertFalse([r["id"] for r in RULES if not (r["rule"] and r["how"] and r["check"] in ("test", "eye"))])

    def test_the_short_text_matches_the_rules(self):
        self.assertEqual((HERE.parent / "UI-155.md").read_text(encoding="utf-8"), ui155.markdown(), "run ui155.py --md")

    def test_twelve_products_and_the_site(self):
        ids = [p["id"] for p in ui155.PRODUCTS["products"]]
        self.assertEqual(len(ids), 13)
        self.assertTrue(all((ui155.ROOT / s).exists() for p in ui155.PRODUCTS["products"] if not p.get("on_its_way") for s in p["src"]), "a product moved: fix products.json")

    def test_look_is_never_a_pass_and_an_eye_answer_never_beats_a_measured_one(self):
        a = ui155.judge(P, SEEN, "", {}, [], {})
        self.assertEqual(a["polish-1"][0], "look")
        a = ui155.judge(P, {**SEEN, "slop": [{"rule": "tiny-text", "page": "/", "el": "p"}]}, "", {}, [], {P["id"]: {"polish-1": ["pass", "x"], "tiny-text": ["pass", "x"], "cream-palette": ["miss", "x"]}})
        self.assertEqual((a["polish-1"][0], a["cream-palette"][0]), ("pass", "pass"))
        if "tiny-text" in a:
            self.assertEqual(a["tiny-text"][0], "miss")

    def test_beige_fails(self):
        a = ui155.judge(P, {**SEEN, "probe": [{**PAGE, "page_colour": "242,238,227"}]}, "", {}, [], {})
        self.assertEqual(a["cream-palette"][0], "miss")

    def test_only_a_new_miss_stops_a_change(self):
        base = {r["id"]: ["pass", ""] for r in RULES}
        new = {**base, "ux-18": ["miss", "too small"], "ux-1": ["look", ""]}
        self.assertEqual(len(ui155.worse({"x": new}, {"x": base})), 1)
        self.assertEqual(ui155.worse({"x": new}, {"x": new}), [])

    def test_a_product_can_not_leave_the_check(self):
        """Second reader, 25 Dec 2026: a broken build, a new product and a page taken off the list all slipped past the check."""
        good = {r["id"]: ["pass", ""] for r in RULES}
        bad = {**good, "ux-18": ["miss", "too small"]}
        self.assertEqual(ui155.worse({}, {"x": good}, {"x": "broken"}), ["x: does not build"])
        self.assertEqual(ui155.worse({}, {"x": good}, {"x": "absent"}), ["x: is gone"])
        self.assertEqual(ui155.worse({}, {}, {"x": "broken"}, {"x": "broken"}), [])  # it was broken before this change
        self.assertEqual(ui155.worse({}, {}, {"x": "absent"}, {"x": "absent"}), [])
        self.assertEqual(len(ui155.worse({}, {}, {"x": "broken"}, {"x": "absent"})), 1)  # new, and it does not build
        self.assertEqual(len(ui155.worse({"x": bad}, {}, {}, {"x": "absent"})), 1)  # new: every miss counts
        self.assertEqual(ui155.worse({"x": bad}, {}, {}, {"x": "broken"}), [])
        self.assertEqual(len(ui155.worse({"x": {**good, "form-7": ["na", "no form"]}}, {"x": good})), 1)

    def test_a_broken_checker_is_no_pass(self):
        class R:
            stdout, stderr, returncode = "oops", "TypeError", 1
        with mock.patch.object(ui155.subprocess, "run", return_value=R):
            self.assertRaises(SystemExit, ui155.polish_misses, P)
            self.assertRaises(SystemExit, ui155.form_misses, P)

    def test_comments_and_empty_pages_prove_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.js").write_text("// KlMotion.toast shows toasts\nconst a = 'image/*'; /* undo */ go('https://x.y');\n")
            code = ui155.source({"src": ["a.js"]}, Path(d))
            self.assertNotIn("toast", code); self.assertNotIn("undo", code)
            self.assertIn("image/*", code); self.assertIn("https://x.y", code)
            f = Path(d, "404.html")
            self.assertFalse(ui155.real_404(f)); f.write_text(""); self.assertFalse(ui155.real_404(f))
            f.write_text("<h1>We can't find that page</h1><a href='/'>Go to the home page</a>"); self.assertTrue(ui155.real_404(f))

    def test_the_check_starts_for_every_product(self):
        yml = (ui155.ROOT / ".github/workflows/ui-155.yml").read_text(encoding="utf-8")
        starts = [x.rstrip("*") for x in re.findall(r'"([^"]+/\*\*)"', yml)]
        for p in ui155.PRODUCTS["products"]:
            self.assertTrue(p["paths"])
            for x in p["paths"]:
                self.assertTrue(x.endswith("/") or (ui155.ROOT / x).is_file(), f"{x}: end a folder with /")
                self.assertTrue(x.startswith(tuple(starts)), f"add {x} to the paths of ui-155.yml")


PART = [{"id": "ux-7", "needs": "CODE", "rule": "", "code": ["clearTimeout(t); t = setTimeout(find, 300)"]}, {"id": "polish-9", "needs": "PICTURE", "rule": "", "code": []}]


class Eyes(unittest.TestCase):
    def test_a_pass_must_quote_the_code(self):
        t = '```json\n{"ux-7": {"a": "pass", "proof": "%s"}, "polish-9": {"a": "miss", "proof": "Two green buttons fight in the hero"}, "zzz": {"a": "pass"}}\n```'
        self.assertEqual(set(eye.answers(t % "it waits, trust me", PART)), {"polish-9"})
        self.assertEqual(set(eye.answers(t % "t = setTimeout(find, 300)", PART)), {"ux-7", "polish-9"})
        self.assertEqual(eye.answers("not json", PART), {})

    def test_two_families_or_nothing(self):
        self.assertEqual(eye.vote({"google": {"a": ["pass", "p"], "b": ["miss", "m"]}, "nvidia": {"a": ["miss", "n"], "b": ["miss", "k"]}}), {"b": ["miss", "m (seen by google and nvidia)"]})
        self.assertEqual(eye.vote({"google": {"a": ["pass", "p"]}}), {})

    def test_a_refused_model_leaves_the_rule_open(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(eye.time, "sleep"):
            Path(d, "ask.json").write_text(json.dumps({"id": "x", "name": "X", "kind": "page", "pictures": [], "ask": PART}))

            def call(url, key, model, msgs):
                if "nemotron" in model:
                    raise urllib.error.HTTPError(url, 429, "slow", {}, None)
                return '{"polish-9": {"a": "miss", "proof": "Two green buttons"}}'
            pid, said, info = eye.judge(Path(d), {"GEMINI_API_KEY": "a", "OPENROUTER_API_KEY": "b"}, call, wait=0)
            self.assertEqual((pid, said, info["answered"]), ("x", {}, {"google": 1}))
            again = eye.judge(Path(d), {"ZAI_API_KEY": "c"}, call, wait=0)  # a later run adds the second family to the kept answers
            self.assertEqual(again[1], {"polish-9": ["miss", "Two green buttons (seen by google and zhipu)"]})
            Path(d, "ask.json").write_text(json.dumps({"id": "x", "name": "X", "kind": "page", "code": "new", "pictures": [], "ask": PART}))
            self.assertEqual(eye.judge(Path(d), {}, call, wait=0)[2]["answered"], {})  # the product changed: old answers are void


if __name__ == "__main__":
    unittest.main()
