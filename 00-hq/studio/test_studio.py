"""Offline tests for Kalpa Studio: python3 00-hq/studio/test_studio.py (needs Pillow; the reel test also needs ffmpeg)."""
import json, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio as S  # noqa: E402

PACK = """# Marketing pack X (round 1)

## CAROUSEL (Chitra)

SLIDE 1: Check this before you print a QR code. | ALT: Text reading check this first.
SLIDE 2: Test it on your phone screen first. | ALT: Step one.
SLIDE 3: Join us at https://kalpalabs.dpdns.org/kits/app/ | ALT: Call to action with the link.
CAPTION: Three QR checks. #KalpaLabs

## REEL (Natya)

SCENE 1 (0-3s): SAY: Check this before you print a QR code. | SHOW: Close up of a QR stand.
SCENE 2 (3-8s): SAY: పరీక్షకు ముందు ఫోన్‌లో చెక్ చేయండి. | SHOW: Phone scanning.
SCENE 3 (8-12s): SAY: More tips at kalpalabs.dpdns.org/kits/app/ | SHOW: URL on screen.

CAPTION: Three QR checks.

## IMAGE (Rekha)
nothing
"""


class Parse(unittest.TestCase):
    def test_slides_and_alt(self):
        s = S.slides(PACK)
        self.assertEqual([x["n"] for x in s], [1, 2, 3])
        self.assertEqual(s[0]["alt"], "Text reading check this first.")
        self.assertEqual(S.caption(PACK, "CAROUSEL"), "Three QR checks. #KalpaLabs")

    def test_scenes(self):
        sc = S.scenes(PACK)
        self.assertEqual(len(sc), 3)
        self.assertEqual((sc[1]["start"], sc[1]["end"]), (3, 8))
        self.assertNotIn("IMAGE", S.section(PACK, "REEL"))

    def test_link_split_keeps_words(self):
        body, link = S.split_link("Join us at https://kalpalabs.dpdns.org/kits/app/")
        self.assertEqual(link, "https://kalpalabs.dpdns.org/kits/app/")
        self.assertEqual(body, "Join us at")

    def test_script_detection(self):
        self.assertEqual(S.script_of("hello"), "latin")
        self.assertEqual(S.script_of("పరీక్ష"), "te")
        self.assertEqual(S.script_of("परीक्षा"), "hi")


class Make(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_carousel_files_alt_and_words_unchanged(self):
        out = os.path.join(self.tmp, "car")
        meta = S.make_carousel(PACK, out)
        self.assertEqual(S.check(out), [])
        self.assertEqual(len(meta["slides"]), 3)
        self.assertEqual(meta["slides"][1]["text"], "Test it on your phone screen first.")  # legal-read words kept
        self.assertTrue(json.load(open(os.path.join(out, "alt.json")))["slides"][2]["alt"])

    def test_long_text_still_fits(self):
        from PIL import ImageDraw
        im = S.card(S.FEED, "word " * 80)
        self.assertEqual(im.size, S.FEED)
        d = ImageDraw.Draw(im)
        f, lines, lh = S.fit(d, "word " * 80, 888, 900, 88, 44)
        self.assertTrue(all(d.textlength(l, font=f) <= 888 for l in lines))

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_reel_silent_track_and_size(self):
        out = os.path.join(self.tmp, "r.mp4")
        meta = S.make_reel(PACK, out, voice="none")
        self.assertEqual(S.check(out), [])
        self.assertEqual(meta["scenes"], 3)
        self.assertEqual(meta["voiced_scenes"], 0)

    def test_missing_sections_fail_loudly(self):
        with self.assertRaises(SystemExit):
            S.make_carousel("# nothing", os.path.join(self.tmp, "x"))


class Promo(unittest.TestCase):
    def test_caption_chunks_cover_the_line_in_order(self):
        import promo as P
        caps = P.caption_times("This free tracker turns the official syllabus into day-size tasks.", 0.35, 4.0)
        self.assertEqual(" ".join(c[0] for c in caps).replace(",", "").rstrip("."), "This free tracker turns the official syllabus into day-size tasks.".rstrip("."))
        self.assertTrue(all(1 <= len(c[0].split()) <= 7 for c in caps))
        self.assertAlmostEqual(caps[-1][2], 4.35, places=1)

    def test_promo_script_uses_only_offer_claims_words(self):
        p = json.load(open(os.path.join(os.path.dirname(S.__file__), "promos", "b3-tracker.json")))
        self.assertEqual([s["kind"] for s in p["scenes"]][0], "title")
        self.assertEqual(p["scenes"][-1]["kind"], "cta")
        joined = " ".join(s["say"] for s in p["scenes"]).lower()
        for banned in ("guarantee", "best", "rank", "₹", "%"):
            self.assertNotIn(banned, joined)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_gate_holds_back_the_old_text_card_reel(self):
        import gate as G
        tmp = tempfile.mkdtemp()
        try:
            out = os.path.join(tmp, "r.mp4")
            meta = S.make_reel(PACK, out, voice="none")
            res = G.score(out, meta)
            self.assertFalse(res["passed"])
            self.assertFalse(res["client_ready"])
            self.assertTrue(any("footage" in h for h in res["hard_stops"]))
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main(verbosity=1)
