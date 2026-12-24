"""A622: the 6 developer-session skills load on their own for the work they fit (like humanizer)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import craft as C


class CraftSkills(unittest.TestCase):
    def test_coder_gets_domain_modeling(self):
        self.assertIn("domain-modeling", C.craft_rules("code", None))

    def test_design_roles_get_the_ui_skills(self):
        block = C.craft_rules("mkt_image", {"dept": "design"})
        for s in ("frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"):
            self.assertIn(s, block)

    def test_security_dept_gets_security_audit(self):
        self.assertIn("security-audit", C.craft_rules("review", {"dept": "security"}))

    def test_a_plain_reviewer_gets_no_block(self):
        self.assertEqual(C.craft_rules("review", {"dept": "quality"}), "")

    def test_missing_skill_file_drops_out(self):
        self.assertEqual(C.skill_gist("no-such-skill-xyz"), "")

    def test_marketing_dept_gets_vendored_seo_and_strategy(self):
        block = C.craft_rules("mkt_copy", {"dept": "marketing"})
        for s in ("seo-geo", "yt-seo", "marketing-psychology", "growth-strategy"):
            self.assertIn(s, block)

    def test_content_dept_gets_youtube_packs(self):
        block = C.craft_rules("mkt_script", {"dept": "content"})
        for s in ("yt-script", "yt-shorts", "yt-retention"):
            self.assertIn(s, block)

    def test_exec_dept_gets_the_strategy_skill(self):
        self.assertIn("growth-strategy", C.craft_rules("reasoning", {"dept": "exec"}))

    def test_missing_vendor_file_drops_out(self):
        self.assertEqual(C.vendor_gist("no-pack", "no-skill"), "")


if __name__ == "__main__":
    unittest.main()
