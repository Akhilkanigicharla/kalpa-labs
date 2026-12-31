"""A622/A625: the craft + vendored skills load on their own (like humanizer), and each sends REAL rules, not section titles."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import craft as C


class CraftSkills(unittest.TestCase):
    # --- the core fix: agents get the real rules, not just the section titles ---
    def test_finance_block_carries_the_real_rules_not_titles(self):
        block = C.craft_rules("review", {"dept": "finance"})
        self.assertIn("finance-hygiene", block)                 # the skill is named
        self.assertIn("never fake a number", block)             # a real rule, not a heading
        self.assertIn("not registered under GST", block)        # the GST correction travels
        self.assertIn("no GSTIN field", block)                   # the concrete no-GST rule reaches the agent

    def test_cs_block_carries_a_real_rule(self):
        block = C.craft_rules("advice", {"dept": "customer"})
        self.assertIn("cs-quality", block)
        self.assertIn("differ for each product", block)         # per-product refunds
        self.assertIn("BotBhai is a full refund within 7 days", block)  # the correct BotBhai rule reaches the agent

    def test_legal_block_points_to_the_sourced_checklist(self):
        block = C.craft_rules("review", {"dept": "legal"})
        self.assertIn("legal-pages", block)
        self.assertIn("CHECKLIST.md", block)                    # points to the sourced checklist, no conflict

    def test_a_vendor_pack_sends_rule_text_not_only_its_name(self):
        block = C.craft_rules("mkt_reel", {"dept": "marketing"})
        self.assertIn("prompt-master", block)
        self.assertNotIn("version:", block)                     # frontmatter never leaks as a rule
        self.assertNotIn("license:", block)
        self.assertGreater(len(block), 200)                     # there is real rule text, not a bare label

    # --- the Kalpa limit travels with the outside marketing/sales packs ---
    def test_sales_offers_block_carries_the_kalpa_limit(self):
        block = C.craft_rules("advice", {"dept": "sales"})
        self.assertIn("offers", block)
        self.assertIn("proposals for Akhil", block)

    # --- fit fixes (A625) ---
    def test_content_reviewer_does_not_get_youtube_script_packs(self):
        block = C.craft_rules("review", {"dept": "content"})
        self.assertNotIn("yt-script", block)
        self.assertIn("verification-loop", block)

    def test_product_reviewer_does_not_get_the_coding_planning_packs(self):
        block = C.craft_rules("review", {"dept": "product"})
        self.assertNotIn("spec-driven-development", block)
        self.assertNotIn("planning-and-task-breakdown", block)
        self.assertIn("verification-loop", block)

    def test_design_image_job_keeps_the_image_skills_within_the_cap(self):
        block = C.craft_rules("mkt_image", {"dept": "design"})
        for s in ("prompt-master", "logo-design", "line-art-animation"):
            self.assertIn(s, block)

    def test_design_non_image_job_gets_the_ui_skills(self):
        block = C.craft_rules("review", {"dept": "design"})
        for s in ("frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"):
            self.assertIn(s, block)

    # --- the rest of the wiring still holds ---
    def test_coder_gets_domain_modeling(self):
        self.assertIn("domain-modeling", C.craft_rules("code", None))

    def test_security_dept_gets_security_audit(self):
        self.assertIn("security-audit", C.craft_rules("review", {"dept": "security"}))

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
        for kind in ("mkt_image", "mkt_copy", "code", "review", "mkt_reel", "advice"):
            for dept in ("design", "marketing", "eng", "quality", "security", "sales"):
                block = C.craft_rules(kind, {"dept": dept})
                n = block.count("\n- ") - block.count("\n- Kalpa limit:")  # the Kalpa guardrail line is extra, by design
                self.assertLessEqual(n, C.CAP, f"{dept}/{kind} over cap")

    def test_missing_skill_file_drops_out(self):
        self.assertEqual(C.skill_gist("no-such-skill-xyz"), "")

    def test_marketing_copy_job_gets_psychology_strategy_hooks_not_seo(self):
        block = C.craft_rules("mkt_copy", {"dept": "marketing"})
        for s in ("marketing-psychology", "growth-strategy", "yt-viral"):
            self.assertIn(s, block)
        self.assertNotIn("seo-technical", block)

    def test_marketing_seo_job_gets_the_seo_packs(self):
        block = C.craft_rules("mkt_seo", {"dept": "marketing"})
        for s in ("seo-geo", "seo-technical", "yt-seo"):
            self.assertIn(s, block)

    def test_content_dept_gets_youtube_packs_on_video_jobs(self):
        block = C.craft_rules("mkt_script", {"dept": "content"})
        for s in ("yt-script", "yt-shorts", "yt-retention"):
            self.assertIn(s, block)

    def test_exec_dept_gets_the_strategy_skill(self):
        self.assertIn("growth-strategy", C.craft_rules("reasoning", {"dept": "exec"}))

    def test_missing_vendor_file_drops_out(self):
        self.assertEqual(C.vendor_gist("no-pack", "no-skill"), "")


if __name__ == "__main__":
    unittest.main()
