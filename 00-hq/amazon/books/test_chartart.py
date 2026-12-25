"""Smoke test for chartart.py: every feature type renders, in colour and grayscale."""
import os
import tempfile
import unittest

import chartart

SPEC = {"extent": [0, 20, 0, 14], "grid": {"lat0": 38.0, "lon0": 104.0, "step_min": 5, "ticks": True, "x_off": 1}, "features": [
    {"type": "classE1200", "polygon": [[1, 1], [19, 1], [19, 13], [1, 13]]},
    {"type": "classE700", "center": [14, 5], "r": 3},
    {"type": "classB", "center": [5, 7], "r": 4, "label": "100/SFC"},
    {"type": "classC", "center": [5, 7], "r": 3, "r_in": 1.5, "labels": [[[5, 9.2], "40/SFC"], [[5, 11], "40/15"]]},
    {"type": "classD", "center": [14, 5], "r": 2, "ceiling": "[-27]"},
    {"type": "classE_surface", "center": [14, 10], "r": 1.5},
    {"type": "airport", "at": [5, 7], "towered": True, "runways": [[0, 1]], "name": "TEST (QTT)", "data": ["CT 118.0"]},
    {"type": "airport", "at": [14, 10], "name": "SMALL", "data": ["122.9"]},
    {"type": "obstacle", "at": [10, 3], "msl": 1549, "agl": 1023, "lighted": True},
    {"type": "mef", "at": [17, 12], "value": "3.5"},
    {"type": "restricted", "polygon": [[16, 1], [18, 1], [18, 3], [16, 3]], "label": "R-1"},
    {"type": "prohibited", "polygon": [[1, 1], [2, 1], [2, 2]], "label": "P-1"},
    {"type": "warning", "polygon": [[1, 11], [3, 11], [3, 13]], "label": "W-1"},
    {"type": "moa", "polygon": [[8, 11], [11, 11], [11, 13]], "label": "M MOA"},
    {"type": "alert", "polygon": [[12, 12], [13, 12], [13, 13]], "label": "A-1"},
    {"type": "tfr", "polygon": [[8, 1], [9, 1], [9, 2]], "label": "TFR"},
    {"type": "vfr_waypoint", "at": [3, 3], "name": "VPABC"},
    {"type": "parachute", "at": [12, 2]},
    {"type": "marker", "at": [9, 9], "label": "1"},
    {"type": "isogonic", "points": [[2, 1], [4, 13]], "label": "7E"},
    {"type": "road", "points": [[0, 6], [20, 6]]},
    {"type": "river", "points": [[0, 4], [20, 5]]},
    {"type": "text", "at": [10, 13], "text": "town"},
    {"type": "modec", "center": [5, 7], "r": 6},
    {"type": "trsa", "center": [14, 5], "r": 4},
    {"type": "mtr", "points": [[0, 2], [20, 3]], "label": "VR1234"},
    {"type": "box", "at": [1, 13], "text": "Key"},
    {"type": "airport", "at": [3, 9], "kind": "private", "name": "PVT (Pvt)", "data": ["122.8 {C}"]},
    {"type": "airport", "at": [7, 2], "kind": "heliport", "name": "HELI"},
    {"type": "airport", "at": [11, 9], "kind": "abandoned", "name": "OLD", "runways": [[90, 1]]},
    {"type": "airport", "at": [17, 8], "kind": "long", "towered": True, "name": "BIG", "runways": [[0, 2]],
     "data": ["CT 118.3* {C} ATIS 127.25"]},
    {"type": "obstacle", "at": [12, 6], "msl": 980, "agl": 310, "group": True, "uc": True}]}


class TestChartArt(unittest.TestCase):
    def test_every_feature_renders(self):
        self.assertEqual({f["type"] for f in SPEC["features"]}, set(chartart.DRAW))
        with tempfile.TemporaryDirectory() as d:
            for gray in (False, True):
                out = os.path.join(d, f"t{gray}.png")
                chartart.render(dict(SPEC, dpi=60), out, gray=gray)
                self.assertGreater(os.path.getsize(out), 1000)
        self.assertEqual(chartart.PAL, chartart.COLOR)  # gray mode must not leak into later colour renders


if __name__ == "__main__":
    unittest.main()
