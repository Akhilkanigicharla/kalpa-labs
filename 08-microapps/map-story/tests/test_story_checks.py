"""Code checks on a drafted story (service/story_checks.py): the faults of the 2 Jan 2027 Panama Canal test video.
Run: python3 08-microapps/map-story/tests/test_story_checks.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_service import BRIEF, ENV, GOOD, NOW, QUIET, FakeBlobs, FakeModels, fake_render, worker  # noqa: E402
import story_checks as C  # noqa: E402

PANAMA = {"topic": "The Panama Canal", "lang": "en", "aspect": "9:16", "style": "atlas",
          "facts": "The canal is about 80 km long. It opened on 15 August 1914.", "places": "Colón, Gatun Lake, Panama City"}
W = worker.World()


def scene(**kw):
    return {"duration": 5, "view": "Panama", **kw}


class StoryChecks(unittest.TestCase):
    def errs(self, *scenes, brief=PANAMA):
        return C.check({"scenes": list(scenes)}, brief, W)

    def test_the_godavari_story_passes(self):
        self.assertEqual(C.check(GOOD, BRIEF, W), [])

    def test_a_typed_pin_is_refused_and_a_named_one_passes(self):
        self.assertTrue(self.errs(scene(pins=[{"place": [-79.65, 9.05], "label": "Gatun Lake"}])))
        self.assertEqual(self.errs(scene(pins=[{"place": "Gatun Lake", "label": "Gatun Lake"}])), [])

    def test_coordinates_the_brief_gives_are_allowed(self):
        shop = {**PANAMA, "places": "our shop at 17.4123, 78.4521"}
        self.assertEqual(self.errs(scene(pins=[{"place": [78.4521, 17.4123], "label": ""}]), brief=shop), [])

    def test_a_typed_route_end_is_refused_but_via_points_stay(self):
        self.assertTrue(self.errs(scene(routes=[{"from": [-79.9, 9.35], "to": "Panama City"}])))
        self.assertEqual(self.errs(scene(routes=[{"from": "Colón", "via": [[-79.8, 9.2]], "to": "Panama City"}])), [])

    def test_a_label_must_name_its_place(self):
        self.assertTrue(self.errs(scene(pins=[{"place": "Colón", "label": "Gatun Lake"}])))
        self.assertEqual(self.errs(scene(pins=[{"place": "Colón", "label": "Colón port"}])), [])

    def test_three_words_a_second(self):
        self.assertTrue(self.errs({"duration": 3, "view": "Panama", "subtitle": " ".join(["word"] * 16)}))
        self.assertEqual(self.errs({"duration": 3, "view": "Panama", "subtitle": " ".join(["word"] * 9)}), [])

    def test_a_number_said_twice(self):
        e = self.errs(scene(subtitle="About 80 km long."), scene(card="80 km of water"))
        self.assertTrue(any("80" in x for x in e))
        self.assertEqual(self.errs(scene(subtitle="About 80 km long.", number={"value": "80", "label": "km"})), [])

    def test_a_stamp_must_be_in_its_line(self):
        self.assertTrue(self.errs(scene(stamp="15 Aug 1914", subtitle="Ships start to pass.")))
        self.assertEqual(self.errs(scene(stamp="15 Aug 1914", subtitle="It opened on 15 August 1914.")), [])

    def test_the_rules_go_to_the_writer_and_the_checker(self):
        self.assertIn("both directions", worker.writer_prompt(PANAMA))
        self.assertIn("one direction", C.CHECK_RULES)

    def test_bare_town_in_multiple_countries_must_name_country(self):
        errs = self.errs(scene(pins=[{"place": "Dover", "label": "Dover port"}]))
        self.assertTrue(any('pin "Dover" fits towns in more than one country (GBR, USA)' in e for e in errs))
        self.assertEqual(self.errs(scene(pins=[{"place": "Dover, UK", "label": "Dover port"}])), [])
        self.assertFalse(any('"London, CAN"' in e or '"Dover, GBR"' in e for e in errs), "no country is suggested: the brief decides")
        self.assertEqual(self.errs(scene(pins=[{"place": "London", "label": "London"}])), [])   # far bigger than its namesakes
        self.assertTrue(self.errs(scene(view="CAN", pins=[{"place": "London", "label": "London"}])))
        errs_r = self.errs(scene(routes=[{"from": "Dover", "to": "Calais, France"}]))
        self.assertTrue(any('route from "Dover" fits towns in more than one country' in e for e in errs_r))
        self.assertEqual(self.errs(scene(routes=[{"from": "Dover, UK", "to": "Calais, France"}])), [])


class ModelCheck(unittest.TestCase):
    """tools/model_check.py: a self test stops before drafting when no writing model answers."""
    def run_check(self, codes):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
        import io, contextlib, urllib.error as ue
        import model_check
        calls = []
        def fake(req, timeout=30):
            calls.append(req.full_url)
            code = codes.pop(0)
            if code != 200:
                raise ue.HTTPError(req.full_url, code, "limit", {}, io.BytesIO(b""))
            class R:
                status = 200
                def __enter__(self): return self
                def __exit__(self, *a): return False
            return R()
        with contextlib.redirect_stdout(io.StringIO()):
            return model_check.main(env=ENV, open_url=fake), calls

    def test_stops_when_every_writer_says_429(self):
        self.assertEqual(self.run_check([429, 429, 429, 429])[0], 1)

    def test_goes_on_when_one_writer_answers(self):
        self.assertEqual(self.run_check([429, 429, 200, 429])[0], 0)


class UnknownPlaceStops(unittest.TestCase):
    def test_listed_places_on_the_map_pass(self):
        C.brief_places(PANAMA, W)
        C.brief_places(BRIEF, W)

    def test_a_place_not_on_the_map_goes_to_a_person_at_once_without_a_model(self):
        brief = {**PANAMA, "places": "Colón, Port Atlantis"}
        b = FakeBlobs({"order:pay_STOP01": {"brief": brief, "state": "queued", "at": 1, "revisions": 0}})
        m = FakeModels([GOOD], [{"problems": []}])
        (key, order, etag), = worker.queue(b)
        self.assertEqual(worker.process(key, order, etag, b, ENV, W, m, now=NOW, log=QUIET, render_fn=fake_render), "needs_help")
        o, _ = b.get("order:pay_STOP01")
        self.assertIn("Port Atlantis", o["last_error"])
        self.assertEqual(o["attempts"], 1)
        self.assertEqual(m.seen, [])          # no model was asked
        self.assertTrue(m.sent)               # a person was told


if __name__ == "__main__":
    unittest.main(verbosity=1)
