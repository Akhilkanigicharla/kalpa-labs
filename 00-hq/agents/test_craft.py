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

    def test_finance_legal_customer_get_our_own_checklist_skill(self):
        self.assertIn("finance-hygiene", C.craft_rules("review", {"dept": "finance"}))
        self.assertIn("legal-pages", C.craft_rules("legal", {"dept": "legal"}))
        self.assertIn("cs-quality", C.craft_rules("advice", {"dept": "customer"}))

    def test_an_unknown_department_still_gets_no_block(self):
        self.assertEqual(C.craft_rules("reasoning", None), "")
        self.assertEqual(C.craft_rules("extract", {"dept": "no-such-dept"}), "")

    def test_quality_and_eng_reviewers_get_review_craft(self):
        q = C.craft_rules("review", {"dept": "quality"})
        self.assertIn("code-review-and-quality", q)
        self.assertIn("verification-loop", q)
        e = C.craft_rules("code", {"dept": "eng"})
        for s in ("test-driven-development", "code-review-and-quality"):
            self.assertIn(s, e)

    def test_any_writing_job_gets_the_reel_copy_packs(self):
        for dept in ("sales", "content", "customer", "marketing"):
            block = C.craft_rules("copy", {"dept": dept})
            self.assertIn("copywriting", block)
            self.assertIn("copy-editing", block)

    def test_image_and_reel_jobs_get_prompt_master_and_video_edit(self):
        self.assertIn("prompt-master", C.craft_rules("mkt_image", {"dept": "design"}))
        reel = C.craft_rules("mkt_reel", {"dept": "marketing"})
        self.assertIn("prompt-master", reel)
        self.assertIn("video-edit", reel)

    def test_block_never_exceeds_the_cap(self):
        for kind in ("mkt_image", "mkt_copy", "code", "review", "mkt_reel"):
            for dept in ("design", "marketing", "eng", "quality", "security"):
                n = C.craft_rules(kind, {"dept": dept}).count("\n- ")
                self.assertLessEqual(n, C.CAP, f"{dept}/{kind} over cap")

    def test_missing_skill_file_drops_out(self):
        self.assertEqual(C.skill_gist("no-such-skill-xyz"), "")

    def test_marketing_copy_job_gets_psychology_strategy_hooks_not_seo(self):
        block = C.craft_rules("mkt_copy", {"dept": "marketing"})
        for s in ("marketing-psychology", "growth-strategy", "yt-viral"):
            self.assertIn(s, block)
        self.assertNotIn("seo-technical", block)  # a caption job does not need SEO packs

    def test_marketing_seo_job_gets_the_seo_packs(self):
        block = C.craft_rules("mkt_seo", {"dept": "marketing"})
        for s in ("seo-geo", "seo-technical", "yt-seo"):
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
