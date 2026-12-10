"""Offline tests for check_links.py (no network). Run: python3 03-kits/exam-kits/test_check_links.py"""
import pathlib, sys, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import check_links as C

EXAM = {"id": "x", "official_url": "https://ssc.gov.in",
        "resources": {"official": [{"url": "https://ssc.gov.in"}], "mocks": [{"url": "https://m.example/a"}],
                      "channels": [{"url": "https://www.youtube.com/@abc"}]},
        "topic_videos": {"t1": {"url": "https://www.youtube.com/watch?v=abcdefghijk"}, "t2": {"url": "https://www.youtube.com/watch?v=abcdefghijk"}}}


class T(unittest.TestCase):
    def test_links_deduped_and_complete(self):
        ls = C.links(EXAM)
        self.assertEqual(len(ls), 4)  # official twice → once, video twice → once
        self.assertIn(("video", "https://www.youtube.com/watch?v=abcdefghijk"), ls)

    def test_videos_go_through_oembed(self):
        self.assertTrue(C.probe_url("video", "https://www.youtube.com/watch?v=abcdefghijk").startswith("https://www.youtube.com/oembed?"))
        self.assertEqual(C.probe_url("mocks", "https://m.example/a"), "https://m.example/a")

    def test_broken_link_reported(self):
        rep = C.check([EXAM], get=lambda u: 404 if "m.example" in u else 200)
        bad = [r for r in rep["x"] if not r["ok"]]
        self.assertEqual([r["url"] for r in bad], ["https://m.example/a"])


class Blocked(unittest.TestCase):
    def test_bot_blocked_403_is_warning_but_404_still_fails(self):
        ex = {"id": "y", "official_url": "https://ssc.gov.in", "resources": {"official": [], "channels": [],
              "mocks": [{"url": "https://a.example", "bot_blocked": "2026-11-07"}, {"url": "https://b.example", "bot_blocked": "2026-11-07"}]}}
        rep = C.check([ex], get=lambda u: 403 if "a.example" in u else (404 if "b.example" in u else 200))
        rows = {r["url"]: r for r in rep["y"]}
        self.assertTrue(rows["https://a.example"]["ok"]); self.assertEqual(rows["https://a.example"]["note"], "bot-blocked here, last opened OK 2026-11-07")
        self.assertFalse(rows["https://b.example"]["ok"])


    def test_official_url_can_carry_a_bot_blocked_mark(self):  # tgpsc.gov.in answers 403 to some GitHub runners, 200 to others
        ex = {"id": "o", "official_url": "https://www.tgpsc.gov.in", "official_bot_blocked": "2026-12-09",
              "resources": {"official": [], "mocks": [{"url": "https://c.example"}], "channels": []}}
        rows = {r["url"]: r for r in C.check([ex], get=lambda u: 403)["o"]}
        self.assertTrue(rows["https://www.tgpsc.gov.in"]["ok"])
        self.assertFalse(rows["https://c.example"]["ok"])  # an unmarked 403 still fails


class GeoBlocked(unittest.TestCase):
    def test_geo_blocked_needs_hand_check(self):  # A447: Indian govt links time out from GitHub's US runners
        e = {"id": "g", "official_url": "https://x.gov.in", "resources": {"official": [{"url": "https://x.gov.in", "geo_blocked": "2026-12-08"}], "mocks": [{"url": "https://m.example"}], "channels": []}}
        r = {row["url"]: row["ok"] for row in C.check([e], get=lambda u: 0)["g"]}
        self.assertTrue(r["https://x.gov.in"])
        self.assertFalse(r["https://m.example"])  # a plain timeout still fails


if __name__ == "__main__":
    unittest.main()

