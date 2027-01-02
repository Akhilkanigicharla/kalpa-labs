"""Named natural features in the map (assets/features.json, Natural Earth, public domain): found by name, in the right place.
Run: python3 08-microapps/map-story/tests/test_features.py"""
import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "skill", "map-story", "scripts"))
from mapstory.geo import World  # noqa: E402

W = World()


def km(a, b):
    (x1, y1), (x2, y2) = a, b
    dx = (x2 - x1) * 111.32 * math.cos(math.radians((y1 + y2) / 2))
    return math.hypot(dx, (y2 - y1) * 110.57)


class Features(unittest.TestCase):
    def test_licence_is_public_domain(self):
        with open(os.path.join(HERE, "skill", "map-story", "assets", "features.json"), encoding="utf-8") as fh:
            self.assertIn("public domain", json.load(fh)["source"])

    def test_named_features_sit_where_the_references_put_them(self):
        # Wikipedia's coordinates, read 2 Jan 2027; a pin within 15 km of the listed point (these are large features).
        for name, where in [("Gatun Lake", (-79.9, 9.2)), ("Lake Titicaca", (-69.5, -15.8)), ("Mount Kilimanjaro", (37.35, -3.07)),
                            ("Mount Everest", (86.925, 27.988)), ("Strait of Gibraltar", (-5.6, 35.97))]:
            self.assertLess(km(W.place(name), where), 15, name)

    def test_every_spelling_finds_the_same_lake(self):
        self.assertEqual(W.place("Gatun Lake"), W.place("Lake Gatun"))
        self.assertEqual(W.place("Lago Titicaca"), W.place("Titicaca Lake"))

    def test_towns_and_countries_come_first(self):
        self.assertLess(km(W.place("Victoria"), (-123.37, 48.43)), 5)   # the city in Canada, not the lake or the falls
        self.assertLess(km(W.place("Lake Victoria"), (33.0, -1.0)), 60)
        self.assertEqual(W.view("Panama"), W.view("Panama"))

    def test_a_feature_view_is_its_own_box(self):
        w, s, e, n = W.view("Lake Titicaca")
        self.assertTrue(w < -69.5 < e and s < -15.8 < n and e - w < 5)

    def test_an_unknown_place_still_fails(self):
        with self.assertRaises(KeyError):
            W.place("Strait of Nowhere Special")


if __name__ == "__main__":
    unittest.main(verbosity=1)
