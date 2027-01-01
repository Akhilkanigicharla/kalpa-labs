"""Tests for Kalpa Labs Marketing Team v4 (26 hook formulas, caption linter, weekly retro, 30d radar)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import hooks_and_lint as H  # noqa: E402


class TestHooksAndLint(unittest.TestCase):
    def test_26_unique_hook_formulas(self):
        self.assertEqual(len(H.HOOK_FORMULAS), 26)
        self.assertEqual(len({h["id"] for h in H.HOOK_FORMULAS}), 26)
        top = H.pick_top_hooks(3)
        self.assertEqual(len(top), 3)
        self.assertGreaterEqual(top[0]["weight"], top[1]["weight"])

    def test_caption_linter_accepts_clean_post(self):
        cap = "Map Story: turn any history brief into a vintage-map reel in 60 seconds.\n\n$9 once, no subscription: https://kalpalabs.dpdns.org/map-story/ #MapStory #Reels"
        r = H.lint_caption(cap, require_link=True)
        self.assertTrue(r["ok"], f"Unexpected issues: {r['issues']}")

    def test_caption_linter_blocks_ai_slop_and_hashtag_spam(self):
        bad = "In today's fast-paced world, let's delve into this game-changer to unleash seamless experience! #a #b #c #d #e #f"
        r = H.lint_caption(bad, require_link=True)
        self.assertFalse(r["ok"])
        self.assertTrue(any("ai_slop_phrase" in x for x in r["issues"]))
        self.assertTrue(any("too_many_hashtags" in x for x in r["issues"]))
        self.assertIn("missing_https_link", r["issues"])

    def test_weekly_retro_ranks_winners_and_drops_weak(self):
        posts = [
            {"hook_id": "H01", "impressions": 1000, "clicks": 40, "saves": 20, "likes": 30},
            {"hook_id": "H02", "impressions": 1000, "clicks": 35, "saves": 15, "likes": 25},
            {"hook_id": "H03", "impressions": 1000, "clicks": 20, "saves": 10, "likes": 15},
            {"hook_id": "H25", "impressions": 1000, "clicks": 2, "saves": 1, "likes": 4},
            {"hook_id": "H26", "impressions": 1000, "clicks": 1, "saves": 0, "likes": 2},
        ]
        r = H.weekly_retro(posts)
        self.assertEqual(r["posts_read"], 5)
        self.assertEqual(r["keep_top"], ["H01", "H02", "H03"])
        self.assertEqual(r["drop_weak"], ["H25", "H26"])

    def test_30d_queries_cover_all_7_products(self):
        self.assertGreaterEqual(len(H.NICHE_30D_QUERIES), 7)

    def test_scorer_demotes_ai_slop_captions(self):
        import scorer as S
        clean = "Map Story turns any history brief into a clean reel in 60 seconds."
        slop = "In today's fast-paced world, let's delve into this game-changer to unleash seamless experience!"
        self.assertGreater(S.score_post(clean), S.score_post(slop))


if __name__ == "__main__":
    unittest.main()
