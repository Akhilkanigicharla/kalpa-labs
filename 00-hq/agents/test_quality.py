"""A479 tests: per-task model routing, judge from another family, OpenRouter soft caps, claim check, rubric, early stop.
Run: KL_RETRY_WAIT=0 python3 00-hq/agents/test_quality.py"""
import os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
import facts_check as F
from test_runner import fake_post


class Routing(unittest.TestCase):
    def test_kinds(self):
        k = R.task_kind
        self.assertEqual(k({"title": "Fix the kit-pay bug in pay-core.mjs", "owner": "Kavi"}), "code")
        self.assertEqual(k({"title": "Proof-read the chat busy message in 5 languages", "owner": "Kavi"}), "indic")
        self.assertEqual(k({"title": "Gym post", "owner": "Forge"}), "code")
        self.assertEqual(k({"title": "Post in English and Tenglish", "owner": "Kavi"}), "indic")
        self.assertEqual(k({"title": "Goldfish review of PLAN.md", "owner": "Goldfish"}), "review")
        self.assertEqual(k({"title": "Weekly scorecard as a table of numbers", "owner": "Kavi"}), "extract")
        self.assertEqual(k({"title": "Pricing plan for gyms", "owner": "Kavi"}), "reasoning")
        self.assertEqual(k({"title": "Instagram caption", "owner": "Kavi"}), "copy")
        self.assertEqual(k({"title": "x", "context_chars": 30000}), "long")
        self.assertEqual(k({"title": "x", "kind": "indic"}), "indic")  # explicit kind wins
        self.assertEqual(k({"title": "x", "kind": "nonsense"}), "copy")

    def test_every_route_crosses_providers_and_is_free(self):
        for kind, route in R.ROUTES.items():
            self.assertGreaterEqual(len({m[0] for m in route}), 2, kind)  # a provider outage never stops a job type
            for m in route:
                if m[0] == R.OR:
                    self.assertTrue(m[2].endswith(":free"), m[2])  # OpenRouter only on free ids
        self.assertNotIn(R.GQ, {m[0] for m in R.ROUTES["long"]})  # Groq free 8k tokens/min can't take long context
        # A530 bake-off: Gemma 4 31B (Google, free) writes first where it scored best; Groq Qwen3.8 follows (Nemotron 404 fallback last)
        self.assertEqual(R.ROUTES["code"][0][2], "gemma-4-31b-it")
        self.assertEqual(R.ROUTES["code"][1][0], R.GQ)

    def test_judge_from_another_family(self):
        self.assertEqual(R.family("openai/gpt-oss-120b"), "openai")
        self.assertEqual(R.family("google/gemma-4-31b-it:free"), "google")
        self.assertEqual(R.judges_for("openai/gpt-oss-120b")[0][2], "qwen/qwen3.8-27b")
        self.assertEqual(R.judges_for("qwen/qwen3.8-27b")[0][2], "openai/gpt-oss-120b")
        for writer in ("gemini-3.8-flash", "nvidia/nemotron-3-ultra-550b-a55b:free", "openai/gpt-oss-20b"):
            self.assertTrue(all(R.family(j[2]) != R.family(writer) for j in R.judges_for(writer)))

    def test_soft_cap_saves_openrouter_for_code(self):
        R.RUN_SKIP.clear()
        R.USAGE.clear()
        R.USAGE.update({"date": R.today(), "calls": {"OPENROUTER_API_KEY|x:free": 25}, "spent": [], "base": {}})
        seen = []
        def post(url, headers, pay):
            seen.append(pay["model"])
            return {"choices": [{"message": {"content": "ok"}}]}
        env = {"OPENROUTER_API_KEY": "o", "GROQ_API_KEY": "g"}
        self.assertEqual(R.call(R.ROUTES["copy"], [], env, post)[1], "openai/gpt-oss-120b")  # copy stops at 20
        self.assertEqual(R.call(R.ROUTES["code"], [], {"OPENROUTER_API_KEY": "o"}, post)[1], "nvidia/nemotron-3-ultra-550b-a55b:free")
        self.assertNotIn("google/gemma-4-31b-it:free", seen)
        R.USAGE.clear()

    def test_gemini_flash_daily_cap(self):
        R.USAGE.clear()
        R.USAGE.update({"date": R.today(), "calls": {"GEMINI_API_KEY|gemini-3.8-flash": 20}, "spent": [], "base": {}})
        self.assertTrue(R.at_cap(R.GM, "gemini-3.8-flash"))
        self.assertFalse(R.at_cap(R.GM, "gemini-3.5-flash-lite"))
        R.USAGE.clear()


class Quality(unittest.TestCase):
    def setUp(self):
        R.RUN_SKIP.clear(); R.USAGE.clear()
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "00-hq/agents/sops"))
        open(os.path.join(self.root, "00-hq/agents/sops/bookkeeper.md"), "w").write("SOP: count only received.csv.")
        open(os.path.join(self.root, "OFFER.md"), "w").write("BotBhai Standard is ₹2,999 setup.")
        self.env = {"GROQ_API_KEY": "g"}
        self.task = {"id": "T9", "title": "Instagram caption", "owner": "Kavi", "status": "todo", "read": ["OFFER.md"]}

    def test_claim_check_sends_invented_price_back_without_a_judge_call(self):
        post = fake_post(["Standard costs ₹2,999. Launch offer ₹349 for the first 200 buyers!"])
        res = R.work(self.task, self.env, post, self.root)
        self.assertEqual(res["vmodel"], "facts_check")
        self.assertIn("349", res["verdict"])
        self.assertEqual(len(post.calls), 1)
        self.assertEqual(R.apply(self.task, res, self.root), "todo")
        # same flags again: Vigil judges them (a code check can be wrong), so a false alarm never blocks a task
        post = fake_post(["Standard costs ₹2,999. Launch offer ₹349 for the first 200 buyers!", "SCORES accuracy=4 usefulness=4 complete=4 rules=4\nPASS"])
        res = R.work(self.task, self.env, post, self.root)
        self.assertEqual(len(post.calls), 2)
        self.assertIn("349", post.calls[1][1]["messages"][0]["content"])
        self.assertEqual(R.apply(self.task, res, self.root), "review")
        self.assertEqual(self.task["scores"]["accuracy"], 4)
        self.assertNotIn("lint_last", self.task) if not res.get("lint") else self.assertIn("lint_last", self.task)

    def test_rubric_low_score_turns_pass_into_fix(self):
        v, sc = R.parse_verdict("SCORES accuracy=5 usefulness=2 complete=4 rules=5\nPASS")
        self.assertTrue(v.startswith("FIX"))
        self.assertIn("usefulness", v)
        self.assertFalse(R.vigil_ok("SCORES accuracy=5 usefulness=2 complete=4 rules=5\nPASS"))
        self.assertTrue(R.vigil_ok("SCORES accuracy=4 usefulness=3 complete=4 rules=5\n**PASS**"))
        self.assertTrue(R.vigil_ok("PASS"))  # old one-word answers still work

    def test_same_fix_twice_stops_early(self):
        for i, expect in enumerate(["todo", "rejected"]):
            res = {"draft": "d", "model": "openai/gpt-oss-120b", "verdict": "FIX:\n- add the gym price list (not in repo)", "vmodel": "qwen/qwen3.8-27b"}
            self.assertEqual(R.apply(self.task, res, self.root), expect)
        self.assertIn("same fix", self.task["last_error"])
        self.assertEqual(self.task["tries"], 2)

    def test_sop_playbook_first(self):
        self.assertIn("received.csv", R.playbook("bookkeeper", self.root))


class FactsCheck(unittest.TestCase):
    A = {"2999", "1499", "199", "499"}

    def test_flags(self):
        c = lambda t, ctx="": F.check(t, ctx, allowed=self.A | F._nums(ctx))
        self.assertEqual(c("Standard: ₹2,999 setup + ₹1,499/month."), [])
        self.assertTrue(c("Only ₹349 this week")[0].startswith("price"))
        self.assertEqual(c("Only ₹349 this week (UNVERIFIED)"), [])
        self.assertEqual(c("e.g. a ₹500 item at 20% off"), [])
        self.assertTrue(any("whatsapp" in i for i in c("Built on the official WhatsApp Business API.")))
        self.assertEqual(c("Built on the official WhatsApp Business API.", "built on the official whatsapp business api"), [])
        self.assertTrue(any("guarantee" in i for i in c("We guarantee more bookings.")))
        self.assertEqual(c("Postgres gives ACID guarantees."), [])
        self.assertTrue(any("savings" in i for i in c("Salons save 30% on no-shows.")))
        self.assertEqual(c("Increase text size to 200%."), [])
        self.assertTrue(any("customers" in i for i in c("Trusted by 500+ salons in Hyderabad.")))
        self.assertTrue(any("placeholder" in i for i in c("Price: ₹[PRICE] per month")))
        self.assertEqual(c("Hi [Name], your slot is ready."), [])
        self.assertEqual(c("Don't write: 'we guarantee 30% more bookings'"), [])
        self.assertEqual(F.check("Fee ₹34.50", "", allowed=set(), kind="code"), [])


class CompanyFacts(unittest.TestCase):
    """12 Dec 2026: every agent and every judge reads the locked company facts; nothing priced may be called on sale."""
    def test_real_facts_file_has_the_decisions(self):
        f = R.company_facts()
        for must in ("NOTHING", "₹999 per campaign", "₹4,999 per website", "$4 a month", "$36 lifetime", "₹299 / $9",
                     "₹499 / $15", "20-minute call", "7 days", "₹99", "₹399", "$9.99", "all 6 kits"):
            self.assertIn(must, f)
        raw = open(os.path.join(R.ROOT, R.FACTS_FILE), encoding="utf-8").read()
        self.assertLessEqual(len(raw), 3300, "company-facts.md is over the 3300 cap; company_facts() would cut it silently. Trim the file.")  # read the RAW file, not the already-capped company_facts() output, so growth past the cap actually fails this test
        self.assertIn("SEBI", f)  # the "Always" guardrails must survive the cap
        self.assertLess(raw.find("## Always"), 400, "the Always guardrails must sit at the top of company-facts.md so the cap can never cut them off")

    def test_writer_and_judge_both_see_the_facts(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "00-hq/agents"))
        with open(os.path.join(root, R.FACTS_FILE), "w") as fh:
            fh.write("ON SALE TODAY: NOTHING. Photo Studio ₹99.")
        post = fake_post(["Photo Studio costs ₹99 and opens soon.", "SCORES accuracy=4 usefulness=4 complete=4 rules=4\nPASS"])
        R.RUN_SKIP.clear(); R.USAGE.clear()
        res = R.work({"id": "T5", "title": "Photo Studio caption", "owner": "Kavi"}, {"GROQ_API_KEY": "g"}, post, root)
        writer, judge = (" ".join(m["content"] for m in post.calls[i][1]["messages"]) for i in (0, 1))
        self.assertIn("ON SALE TODAY: NOTHING", writer)
        self.assertIn("ON SALE TODAY: NOTHING", judge)
        self.assertTrue(R.vigil_ok(res["verdict"]))

    def test_fixed_part_opens_every_prompt(self):  # A529: same opening words for every agent and judge, so hosts cache them
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "00-hq/agents"))
        with open(os.path.join(root, R.FACTS_FILE), "w") as fh:
            fh.write("ON SALE TODAY: NOTHING.")
        sys_msgs = []
        for owner in ("Kavi", "Vidhi"):
            post = fake_post(["Fine draft.", "SCORES accuracy=4 usefulness=4 complete=4 rules=4\nPASS"])
            R.RUN_SKIP.clear(); R.USAGE.clear()
            R.work({"id": "T6", "title": "Caption", "owner": owner}, {"GROQ_API_KEY": "g"}, post, root)
            sys_msgs.append(post.calls[0][1]["messages"][0]["content"])
            self.assertNotIn("ON SALE TODAY", post.calls[1][1]["messages"][1]["content"])  # judge: facts in its fixed system part
            self.assertIn("ON SALE TODAY", post.calls[1][1]["messages"][0]["content"])
        head = os.path.commonprefix(sys_msgs)
        self.assertIn("ON SALE TODAY: NOTHING", head)
        self.assertTrue(head.startswith("KALPA RULES"))

    def test_sale_claim_next_to_a_price_is_flagged(self):
        c = lambda t: F.check(t, "", allowed={"99", "199"})
        self.assertTrue(any(i.startswith("sale claim") for i in c("Photo Studio ₹99 - buy now!")))
        self.assertTrue(any(i.startswith("sale claim") for i in c("Kits at ₹199, available now")))
        self.assertEqual(c("The free tracker is available now."), [])  # free, no price
        self.assertEqual(c("Photo Studio ₹99, opens soon."), [])
        self.assertEqual(F.check("Pro is $2.99 a month (₹149)", "", root=F.ROOT), [])  # prices from company-facts.md


if __name__ == "__main__":
    unittest.main()
