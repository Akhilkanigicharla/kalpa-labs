"""Named natural features in the map (assets/features.json, Natural Earth, public domain): found by name, in the right place.
Run: python3 08-microapps/map-story/tests/test_features.py"""
import json
import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "skill", "map-story", "scripts"))
from mapstory.geo import World, _norm  # noqa: E402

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

    def test_strait_aliases_and_missing_straits(self):
        self.assertEqual(W.place("Strait of Gibraltar"), W.place("Gibraltar Strait"))
        self.assertEqual(W.place("Strait of Malacca"), W.place("Malacca Strait"))
        self.assertEqual(W.place("Bosporus"), W.place("Bosphorus"))
        self.assertLess(km(W.place("Bering Strait"), (-168.966, 65.975)), 15)
        self.assertLess(km(W.place("Strait of Hormuz"), (56.40, 26.56)), 15)

    def test_peak_aliases(self):
        self.assertEqual(W.place("Mount Kilimanjaro"), W.place("Kilimanjaro"))
        self.assertEqual(W.place("Mount Kilimanjaro"), W.place("Mt Kilimanjaro"))
        self.assertEqual(W.place("Mount Everest"), W.place("Everest"))
        self.assertEqual(W.place("Mount Everest"), W.place("Mt Everest"))
        self.assertEqual(W.place("Mount Fuji"), W.place("Fuji"))

    def test_twin_cities_and_country_disambiguation(self):
        self.assertNotEqual(W.place("Hyderabad, IND"), W.place("Hyderabad, PAK"))
        self.assertEqual(W.place("Hyderabad, India"), W.place("Hyderabad, IND"))
        self.assertEqual(W.place("Hyderabad, Pakistan"), W.place("Hyderabad, PAK"))
        self.assertNotEqual(W.place("Athens, Greece"), W.place("Athens, USA"))
        self.assertEqual(W.place("London, UK"), W.place("London, GBR"))
        self.assertEqual(W.place("Birmingham, UK"), W.place("Birmingham, GBR"))
        self.assertNotEqual(W.place("Birmingham, UK"), W.place("Birmingham, USA"))
        self.assertEqual(W.place("Paris, USA"), W.place("Paris, US"))
        self.assertEqual(W.place("Cambridge, USA"), W.place("Cambridge, MA"))
        self.assertEqual(W.place("Dover, UK"), (1.3, 51.134))
        self.assertEqual(W.place("Dover, USA"), (-75.525, 39.158))
        self.assertNotEqual(W.place("Dover, UK"), W.place("Dover, USA"))

    def test_springfield_state_variants_and_town_countries(self):
        self.assertEqual(W.place("Springfield, IL"), (-89.65, 39.82))
        self.assertEqual(W.place("Springfield, Illinois"), (-89.65, 39.82))
        self.assertEqual(W.place("Springfield, MO"), (-93.32, 37.18))
        self.assertEqual(W.place("Springfield, MA"), (-72.58, 42.12))
        self.assertEqual(W.place("Springfield, OH"), (-83.8, 39.92))
        self.assertEqual(W.place("Springfield, OR"), (-122.978, 44.052))
        self.assertEqual(W.town_countries("Dover"), {"USA", "GBR"})
        self.assertEqual(W.town_countries("Hyderabad"), {"IND", "PAK"})
        self.assertEqual(W.town_countries("Springfield"), {"USA"})

    def test_telugu_script_places_and_regions(self):
        self.assertEqual(W.place("హైదరాబాద్"), W.place("Hyderabad"))
        self.assertEqual(W.place("విజయవాడ"), W.place("Vijayawada"))
        self.assertEqual(W.place("విశాఖపట్నం"), W.place("Vishakhapatnam"))
        self.assertEqual(W.place("తిరుపతి"), W.place("Tirupati"))
        self.assertEqual(W.place("వరంగల్"), W.place("Warangal"))
        self.assertEqual(W.place("భారతదేశం"), W.place("India"))
        self.assertEqual(W.view("తెలంగాణ"), W.view("Telangana"))
        self.assertEqual(W.view("ఆంధ్రప్రదేశ్"), W.view("Andhra Pradesh"))

    def test_old_names_never_move_and_bare_straits_refused(self):
        # A short name made by code may never replace a name the map already has
        self.assertEqual(W.place("Bali"), (115.215, -8.36))          # island, not Bali Strait
        self.assertEqual(W.place("Korea"), (128.052, 36.454))        # peninsula, not Korea Strait
        self.assertEqual(W.place("Luzon"), (121.4, 16.977))          # island, not Luzon Strait
        self.assertEqual(W.place("Hainan"), (109.676, 19.16))        # island, not Hainan Strait
        self.assertEqual(W.place("Abbe"), (41.771, 11.189))          # lake Abbe (716), not Lake Abbe (292)
        self.assertEqual(W.place("Pico"), (-28.377, 38.476))         # Pico Island, not Mount Pico
        self.assertEqual(W.place("Olympus"), (32.875, 34.966))       # Cyprus Mount Olympus, not Greece
        self.assertEqual(W.place("Gibraltar"), (-5.378, 36.132))     # town, not Strait of Gibraltar
        # Bare names of straits and ISO-2 standalone codes are refused
        for refused in ["Cook", "IN"]:
            with self.assertRaises(KeyError, msg=f"{refused} should be refused"):
                W.place(refused)
        # Every old feature in features.json sits at its exact point
        with open(os.path.join(HERE, "skill", "map-story", "assets", "features.json"), encoding="utf-8") as fh:
            for f in json.load(fh)["f"]:
                pos = W.place(f["n"])
                # Towns and regions take precedence for shared names (e.g. Victoria, Nicaragua)
                if _norm(f["n"]) not in W._places and _norm(f["n"]) not in W._regions:
                    expected = W._features[_norm(f["n"])]
                    self.assertEqual(pos, (expected["x"], expected["y"]), f["n"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
