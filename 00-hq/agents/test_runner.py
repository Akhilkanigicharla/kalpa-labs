import io, json, os, re, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(__file__))
import runner as R
from runner import family; from test_run_skip import RunSkip  # noqa: F401,E702  RunSkip runs with this file

def fake_post(script):
    calls = []
    def post(url, headers, payload):
        calls.append((url, payload))
        item = script.pop(0)
        if isinstance(item, Exception):
            raise item
        if isinstance(item, tuple):  # (content, finish_reason)
            return {"choices": [{"message": {"content": item[0]}, "finish_reason": item[1]}]}
        return {"choices": [{"message": {"content": item}}]}
    post.calls = calls
    return post

class Runner(unittest.TestCase):
    def setUp(self):
        R.RUN_SKIP.clear()
        self.root = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.root, "00-hq/vendor/agency-agents/sales"))
        open(os.path.join(self.root, "00-hq/vendor/agency-agents/sales/deal-closer.md"), "w").write("Close deals kindly.")
        open(os.path.join(self.root, "OFFER.md"), "w").write("BotBhai pilot is free.")
        self.env = {"GROQ_API_KEY": "g", "OPENROUTER_API_KEY": "o"}
        self.task = {"id": "T1", "title": "Write pilot pitch", "owner": "Kavi", "status": "todo", "priority": "P0",
                     "read": ["OFFER.md", "../etc/passwd"], "playbook": "deal-closer"}

    def test_pick_orders_p0_first(self):
        q = [{"id": "a", "status": "todo", "priority": "P2"}, {"id": "b", "status": "review", "priority": "P0"},
             {"id": "c", "status": "todo", "priority": "P0"}]
        self.assertEqual([t["id"] for t in R.pick(q, 3)], ["c", "a"])

    def test_pass_writes_knowledge_and_reads_repo_and_playbook(self):
        post = fake_post(["<thought>x</thought><think>x</think>Pitch: free 14-day pilot.", "PASS"])
        res = R.work(self.task, self.env, post, self.root)
        self.assertEqual(R.apply(self.task, res, self.root), "review")
        out = open(os.path.join(self.root, self.task["output"])).read()
        self.assertIn("free 14-day pilot", out)
        self.assertFalse("<think>" in out or "<thought>" in out)
        prompt = post.calls[0][1]["messages"]
        self.assertIn("Close deals kindly.", prompt[0]["content"])
        self.assertIn("BotBhai pilot is free.", prompt[1]["content"])
        self.assertIn("(not found)", prompt[1]["content"])  # path escape refused
        self.assertIn("BotBhai pilot is free.", post.calls[1][1]["messages"][1]["content"])  # Vigil sees the repo facts

    def test_fix_goes_back_then_rejected_after_3(self):  # 31 Dec: one move to another model first
        for i in range(5):
            post = fake_post(["draft", "FIX: invented price"])
            st = R.apply(self.task, R.work(self.task, self.env, post, self.root), self.root)
        self.assertEqual(st, "rejected")
        self.assertIn("invented price", self.task["vigil_notes"])

    def test_retry_edits_the_best_draft_then_forgets_it(self):  # A529: Self-Refine, revise in place, keep the best round
        post = fake_post(["Draft one: items 1-5.", "SCORES accuracy=4 usefulness=3 complete=2 rules=5\nFIX:\n- 5 of 10 items"])
        self.assertEqual(R.apply(self.task, R.work(self.task, self.env, post, self.root), self.root), "todo")
        self.assertEqual(self.task["draft_prev"], "Draft one: items 1-5.")
        post = fake_post(["Draft two: worse.", "SCORES accuracy=2 usefulness=2 complete=2 rules=5\nFIX:\n- invented price"])
        R.apply(self.task, R.work(self.task, self.env, post, self.root), self.root)
        self.assertIn("<<<LAST DRAFT\nDraft one: items 1-5.\nLAST DRAFT>>>", post.calls[0][1]["messages"][1]["content"])
        self.assertEqual(self.task["draft_prev"], "Draft one: items 1-5.")  # the worse round 2 is not what round 3 edits
        post = fake_post(["Draft three: items 1-10.", "PASS"])
        self.assertEqual(R.apply(self.task, R.work(self.task, self.env, post, self.root), self.root), "review")
        self.assertIn("Draft one: items 1-5.", post.calls[0][1]["messages"][1]["content"])
        self.assertNotIn("draft_prev", self.task)
        self.assertNotIn("best_rank", self.task)
        post = fake_post(["x", "PASS"])  # revise=False (old way): the last draft is never sent
        t = dict(self.task, vigil_notes="FIX: y", draft_prev="old words", status="todo")
        R.work(t, self.env, post, self.root, revise=False)
        self.assertNotIn("old words", post.calls[0][1]["messages"][1]["content"])

    def test_legal_quotes_put_back_to_exact_words(self):  # A529: attribute-first in code
        open(os.path.join(self.root, "PAGE.md"), "w").write("Refunds within **7 days** of payment, at our sole discretion.")
        t = {"id": "L1", "title": "Legal review of PAGE.md", "owner": "Vidhi", "kind": "legal", "status": "todo", "read": ["PAGE.md"]}
        draft = ('1. P1 · L9 · "Refunds within 7 day of payment at our sole discretion" · Fix: name the cases\n'
                 '2. P0 · L12 · "Refunds within 30 days of payment" · Fix: x\nNot legal advice: checked against Kalpa checks L1-L30 only.\n'
                 'Lawyer read: none needed for these findings')
        res = R.work(t, {"GEMINI_API_KEY": "m"}, fake_post([draft, "PASS"]), self.root)
        self.assertEqual(res["repaired"], 1)
        self.assertIn('"Refunds within 7 days of payment, at our sole discretion"', res["draft"])
        self.assertIn("30 days", res["draft"])  # a different number is never 'repaired'
        self.assertEqual(res["vmodel"], "facts_check")  # ...so it still fails the quote check
        self.assertTrue(any("line 2" in i for i in res["lint"]))

    def test_model_fallback_and_no_keys(self):
        env = dict(self.env, GEMINI_API_KEY="m")  # copy route: Gemini 3.8 Flash, OpenRouter Gemma 4 31B, Groq gpt-oss-120b, Flash-Lite
        post = fake_post([RuntimeError("429"), RuntimeError("down"), "ok draft", "PASS"])
        res = R.work(self.task, env, post, self.root)
        self.assertEqual(res["model"], "openai/gpt-oss-120b")
        self.assertEqual(res["kind"], "copy")
        self.assertEqual(family(post.calls[3][1]["model"]) != "openai", True)  # judge from another family
        self.assertIsNone(R.work(self.task, {}, fake_post([]), self.root))
        self.assertEqual(R.apply(self.task, None, self.root), "skipped")
        self.assertEqual(self.task["status"], "todo")

    def test_cut_off_or_unclosed_think_tries_next_model(self):
        post = fake_post([("half a dra", "length"), "<think>still thinking", "full draft", "PASS"])
        res = R.work(self.task, dict(self.env, GEMINI_API_KEY="m"), post, self.root)
        self.assertEqual(res["draft"], "full draft")
        self.assertEqual(len(post.calls), 6)  # 3 drafting tries + a 3-judge council (copy is high-stakes)

    def test_gemini_gets_low_reasoning_and_more_room(self):
        env = {"GEMINI_API_KEY": "x"}
        post = fake_post(["draft", "PASS"])
        R.work(self.task, env, post, self.root)
        url, pay = post.calls[0]
        self.assertIn("generativelanguage", url)
        self.assertEqual((pay["max_tokens"], pay.get("reasoning_effort")), (8000, "low"))

    def test_gemma_on_gemini_api_gets_no_reasoning_effort(self):
        post = fake_post(["ok"])
        R.call([("GEMINI_API_KEY", R.GM_URL, "gemma-4-26b-a4b-it")], [{"role": "user", "content": "hi"}], {"GEMINI_API_KEY": "x"}, post)
        self.assertNotIn("reasoning_effort", post.calls[0][1])

    def test_min_items_sends_short_drafts_back(self):
        self.task["min_items"] = 20
        short = "\n".join(f"{i}. row" for i in range(1, 13))
        res = R.work(self.task, self.env, fake_post([short]), self.root)
        self.assertTrue(res["verdict"].startswith("FIX: incomplete, 12 of 20"))
        self.assertEqual(R.apply(self.task, res, self.root), "todo")
        full = "\n".join(f"| {i} | Pattern | done |" for i in range(1, 21))
        res = R.work(self.task, self.env, fake_post([full, "PASS"]), self.root)
        self.assertEqual(res["verdict"], "PASS")
        self.assertEqual(R.count_items("**1.** a\n2) b\n- 3. c\n| 4 | d |\n10. e"), 5)

    def test_vigil_unavailable_never_passes(self):
        n = len(R.VIGIL_MODELS)
        post = fake_post(["draft"] + [RuntimeError("down")] * n)
        res = R.work(self.task, self.env, post, self.root)
        self.assertIsNone(res["verdict"])
        self.assertEqual(R.apply(self.task, res, self.root), "todo")
        self.assertEqual(self.task.get("tries", 0), 0)
        self.assertEqual(self.task["last_error"], "vigil unavailable")
        self.assertFalse(os.path.exists(os.path.join(self.root, "00-hq/knowledge/T1.md")))
        R.apply(self.task, {"draft": "d", "model": "m", "verdict": "PASS", "vmodel": "v"}, self.root)
        self.assertEqual(self.task["status"], "review")
        self.assertNotIn("last_error", self.task)

    def test_humanizer_rules_reach_the_worker(self):
        rules = R.style_rules()
        self.assertIn("not x but y", rules)
        self.assertGreater(rules.count(";"), 20)
        post = fake_post(["draft", "PASS"])
        R.work(self.task, self.env, post, self.root)  # temp root has no skill: still works
        self.assertNotIn("humanizer", post.calls[0][1]["messages"][0]["content"])

    def test_groq_always_first_then_preferred_provider(self):  # A229: Groq has 1,000/day per model, OpenRouter free only 50/day
        for prefer in ["gemini", "openrouter", "groq", ""]:
            self.assertEqual(R.ordered(R.MODELS, prefer)[0][0], "GROQ_API_KEY")
            self.assertEqual(R.ordered(R.VIGIL_MODELS, R.VIGIL_FOR.get(prefer, ""))[0][0], "GROQ_API_KEY")
            self.assertEqual(sorted(R.ordered(R.MODELS, prefer)), sorted(R.MODELS))  # nothing lost
        after_groq = [m for m in R.ordered(R.MODELS, "gemini") if m[0] != "GROQ_API_KEY"]
        self.assertEqual(after_groq[0][0], "GEMINI_API_KEY")
        self.assertEqual([m for m in R.ordered(R.MODELS, "openrouter") if m[0] != "GROQ_API_KEY"][0][0], "OPENROUTER_API_KEY")
        self.assertTrue(all("googleapis.com" in m[1] for m in R.MODELS if m[0] == "GEMINI_API_KEY"))

    def test_real_queues_are_valid(self):
        q, ids = [], []
        for w in R.WORLDS:
            p = os.path.join(R.TASKS, w + ".json")
            if os.path.exists(p):
                part = json.load(open(p))
                self.assertTrue(w == "recipes" or all(t["world"] == w for t in part), w)  # written jobs serve several worlds
                q += part
        for t in q:  # numbers must be numbers, or the runner crashes adding to them (K076/K077, 12 Nov)
            for k in ("tries", "context_chars", "min_items"):
                self.assertTrue(k not in t or isinstance(t[k], int), f'{t["id"]}.{k} must be a number')
        ids = [t["id"] for t in q]
        self.assertGreater(len(ids), 0)
        self.assertEqual(len(ids), len(set(ids)))
        for t in q:
            self.assertIn(t["status"], ("todo", "review", "rejected", "done", "replaced"))
            self.assertIn(t["priority"], ("P0", "P1", "P2"))

    def test_context_limit_per_task(self):
        big = os.path.join(self.root, "big.md")
        open(big, "w").write("x" * 30000)
        self.assertLess(len(R.read_context(["big.md"], self.root)), R.MAX_CONTEXT + 50)
        self.assertGreater(len(R.read_context(["big.md"], self.root, 25000)), 24000)
        self.assertEqual(R.context_limit({"context_chars": 999999}), R.MAX_CONTEXT_CAP)
        self.assertEqual(R.context_limit({}), R.MAX_CONTEXT)

    def test_read_line_range(self):
        # A418, 10 Dec 2026: goldfish reviews of notes deep in a 140 KB file only ever saw its head; "path#L3-L4" reads lines 3-4
        open(os.path.join(self.root, "n.json"), "w").write("a\nb\nc\nd\ne\n")
        out = R.read_context(["n.json#L3-L4"], self.root)
        self.assertIn("--- n.json#L3-L4 ---\nc\nd", out)
        self.assertNotIn("b", out.split("---\n", 1)[1])
        self.assertIn("(not found)", R.read_context(["../x#L1-L2", "n.json#L9-L"], self.root))
    def test_lessons_are_stored_and_recalled(self):
        R.apply(self.task, {"draft": "d", "model": "m", "verdict": "FIX:\n- mark the pilot price UNVERIFIED", "vmodel": "v"}, self.root)
        self.task.pop("vigil_notes", None)
        post = fake_post(["draft", "PASS"])
        R.work(self.task, self.env, post, self.root)
        prompt = post.calls[0][1]["messages"][1]["content"]
        self.assertIn("LESSONS FROM PAST TASKS", prompt)
        self.assertIn("pilot price UNVERIFIED", prompt)

class CloudflareBackupTest(unittest.TestCase):
    def test_cloudflare_url_and_skip(self):
        import runner
        cf = [m for m in runner.MODELS if m[0] == "CLOUDFLARE_API_TOKEN"]
        self.assertTrue(cf)
        seen = []
        def post(url, hdr, pay):
            seen.append(url)
            return {"choices": [{"message": {"content": "ok"}}]}
        self.assertEqual(runner.call(cf, [], {"CLOUDFLARE_API_TOKEN": "t"}, post), (None, None))  # no account id: skipped
        text, model = runner.call(cf, [], {"CLOUDFLARE_API_TOKEN": "t", "CLOUDFLARE_ACCOUNT_ID": "abc"}, post)
        self.assertEqual(text, "ok")
        self.assertEqual(seen[0], "https://api.cloudflare.com/client/v4/accounts/abc/ai/v1/chat/completions")

class DailyCountTest(unittest.TestCase):  # A229: count calls per day, skip a provider at its free daily cap
    def setUp(self):
        self.d = tempfile.mkdtemp()
        R.USAGE.clear()
        R.RUN_SKIP.clear()

    def tearDown(self):
        R.USAGE.clear()

    def test_counts_calls_and_skips_at_cap(self):
        models = [("OPENROUTER_API_KEY", "https://openrouter.ai/x", "a:free"), ("GROQ_API_KEY", "https://api.groq.com/x", "g")]
        env = {"OPENROUTER_API_KEY": "k", "GROQ_API_KEY": "k"}
        R.USAGE.update({"date": R.today(), "calls": {"OPENROUTER_API_KEY|b:free": 50}})  # OpenRouter's 50/day shared by all free models
        seen = []
        def post(url, hdr, pay):
            seen.append(pay["model"])
            return {"choices": [{"message": {"content": "ok"}}]}
        self.assertEqual(R.call(models, [], env, post), ("ok", "g"))
        self.assertEqual(seen, ["g"])  # OpenRouter skipped, no wasted request
        self.assertEqual(R.USAGE["calls"]["GROQ_API_KEY|g"], 1)

    def test_daily_429_marks_provider_spent_and_usage_files_merge(self):
        env = {"KL_RETRY_WAIT": "0", "OPENROUTER_API_KEY": "k"}
        models = [("OPENROUTER_API_KEY", "u", "a:free"), ("OPENROUTER_API_KEY", "u", "b:free")]
        n = []
        def post(url, hdr, pay):
            n.append(1)
            raise R.urllib.error.HTTPError(url, 429, "limit", {}, io.BytesIO(b'{"error":{"message":"Rate limit exceeded: free-models-per-day"}}'))
        self.assertEqual(R.call(models, [], env, post), (None, None))
        self.assertEqual(len(n), 2)  # first model: try + one retry; second model skipped as spent
        R.save_usage("b1", self.d)
        json.dump({"date": R.today(), "calls": {"GROQ_API_KEY|g": 7}}, open(os.path.join(self.d, "b2.json"), "w"))
        json.dump({"date": "2000-01-01", "calls": {"GROQ_API_KEY|g": 999}}, open(os.path.join(self.d, "b3.json"), "w"))
        tot = R.day_totals(self.d)
        self.assertEqual(tot["GROQ_API_KEY|g"], 7)  # old days ignored
        self.assertGreaterEqual(tot["OPENROUTER_API_KEY"], 50)
        R.USAGE.clear()
        R.load_usage("b1", self.d)
        self.assertEqual(R.used("GROQ_API_KEY", "g"), (7, 7))  # other worlds' calls count toward shared caps

    def test_busy_429_skips_provider_this_run_only(self):
        """A per-minute 429 must not burn the whole day (10 Dec 2026: spent after 3 of 50 calls)."""
        env = {"KL_RETRY_WAIT": "0", "OPENROUTER_API_KEY": "k", "GEMINI_API_KEY": "m"}
        models = [("OPENROUTER_API_KEY", "u", "a:free"), ("OPENROUTER_API_KEY", "u", "b:free"), ("GEMINI_API_KEY", "u", "g")]
        seen = []
        def post(url, hdr, pay):
            seen.append(pay["model"])
            if pay["model"].endswith(":free"):
                raise R.urllib.error.HTTPError(url, 429, "busy", {}, io.BytesIO(b'{"error":{"message":"limit: 20 requests per minute"}}'))
            return {"choices": [{"message": {"content": "ok"}}]}
        self.assertEqual(R.call(models, [], env, post), ("ok", "g"))
        self.assertEqual(seen, ["a:free", "a:free", "g"])  # b:free skipped for this run, Gemini answered
        self.assertNotIn("OPENROUTER_API_KEY", R.USAGE["spent"])  # not spent for the day
        R.load_usage("b1", self.d)  # next run starts clean
        seen.clear()
        self.assertEqual(R.call(models[1:2], [], env, post), (None, None))
        self.assertEqual(seen, ["b:free", "b:free"])  # OpenRouter tried again next run

    def test_tokens_logged_with_cache_hits(self):  # A529: tokens per model, and how many the host served from its cache
        R.load_usage("b1", self.d)
        def post(url, hdr, pay):
            return {"choices": [{"message": {"content": "ok"}}],
                    "usage": {"prompt_tokens": 1200, "completion_tokens": 300, "prompt_tokens_details": {"cached_tokens": 1024}}}
        R.call([("GROQ_API_KEY", "u", "openai/gpt-oss-120b")], [], {"GROQ_API_KEY": "g"}, post)
        R.call([("GROQ_API_KEY", "u", "openai/gpt-oss-120b")], [], {"GROQ_API_KEY": "g"}, post)
        R.save_usage("b1", self.d)
        saved = json.load(open(os.path.join(self.d, "b1.json")))
        self.assertEqual(saved["tokens"]["GROQ_API_KEY|openai/gpt-oss-120b"], [2400, 600, 2048])
        R.load_usage("b1", self.d)
        self.assertEqual(R.USAGE["tokens"]["GROQ_API_KEY|openai/gpt-oss-120b"], [2400, 600, 2048])

    def test_groq_day_tokens_and_long_retry_after(self):  # A529: Groq's 200K tokens/day per model run out before 1,000 calls
        R.load_usage("autoship", self.d)
        R.USAGE["tokens"]["GROQ_API_KEY|openai/gpt-oss-120b"] = [150_000, 0, 20_000]  # cached are free: 130K counted (under (200K - one order's 28K) x 85% x 95%)
        self.assertFalse(R.at_cap("GROQ_API_KEY", "openai/gpt-oss-120b"))
        R.USAGE["tokens"]["GROQ_API_KEY|openai/gpt-oss-120b"] = [200_000, 0, 0]
        self.assertTrue(R.at_cap("GROQ_API_KEY", "openai/gpt-oss-120b"))
        self.assertFalse(R.at_cap("GROQ_API_KEY", "qwen/qwen3.8-27b"))  # per model, not per provider
        R.load_usage("b2", self.d)
        seen = []
        def post(url, hdr, pay):
            seen.append(pay["model"])
            if pay["model"] == "qwen/qwen3.8-27b":
                raise R.urllib.error.HTTPError(url, 429, "limit", {"retry-after": "3600"}, io.BytesIO(b"{}"))
            return {"choices": [{"message": {"content": "ok"}}]}
        env = {"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "KL_RETRY_WAIT": "999"}  # a wait would hang the test
        models = [("GROQ_API_KEY", "u", "qwen/qwen3.8-27b"), ("GEMINI_API_KEY", "u", "gemini-3.5-flash-lite")]
        self.assertEqual(R.call(models, [], env, post), ("ok", "gemini-3.5-flash-lite"))
        self.assertEqual(seen, ["qwen/qwen3.8-27b", "gemini-3.5-flash-lite"])  # no retry on a daily 429
        R.save_usage("b2", self.d)
        R.load_usage("b3", self.d)  # another world the same day skips it without a call
        seen.clear()
        self.assertEqual(R.call(models, [], env, post), ("ok", "gemini-3.5-flash-lite"))
        self.assertEqual(seen, ["gemini-3.5-flash-lite"])

    def test_every_route_ends_on_sambanova_free(self):  # A529: one more free pool, 20 calls a day per model
        for kind, route in R.ROUTES.items():
            self.assertEqual(route[-2][0], "SAMBANOVA_API_KEY", kind)
            self.assertEqual(route[-1], R.LOCAL, kind)  # then the no-quota model on the runner itself
        self.assertEqual(R.CAP_MODEL_ID["gemma-4-31B-it"], 20)
        R.load_usage("b4", self.d)
        R.USAGE["calls"]["SAMBANOVA_API_KEY|gpt-oss-120b"] = 20
        self.assertTrue(R.at_cap("SAMBANOVA_API_KEY", "gpt-oss-120b"))
        self.assertFalse(R.at_cap("GROQ_API_KEY", "openai/gpt-oss-120b"))  # Groq's model of the same name is counted apart

    def test_every_role_has_a_skill(self):  # A529: one SKILL.md per task kind; every agent's task maps to a kind
        for kind in R.ROUTES:
            path = os.path.join(R.ROOT, R.SKILLS, kind, "SKILL.md")
            self.assertTrue(os.path.isfile(path), kind)
            text = open(path, encoding="utf-8").read()
            self.assertTrue(text.startswith(f"---\nname: {kind}\ndescription: "), kind)
            for head in ("## Method", "## Quality bar", "## Models", "## Open-source tools to copy from", "## Standards and references"):
                self.assertIn(head, text, f"{kind}: {head}")
            for ref in re.findall(r"^- `([^`]+)`$", text, re.M):
                self.assertTrue(os.path.exists(os.path.join(R.ROOT, ref)), f"{kind}: {ref}")
            core = R.skill_core(kind)
            self.assertIn("## Quality bar", core)
            self.assertNotIn("## Models", core)
            self.assertLessEqual(len(core), 1500)
        for f in os.listdir(os.path.join(R.ROOT, "00-hq/tasks")):  # every queued task lands on a role that has a skill
            for t in json.load(open(os.path.join(R.ROOT, "00-hq/tasks", f), encoding="utf-8")):
                self.assertIn(R.task_kind(t), R.ROUTES, t.get("id"))

    def test_skill_core_reaches_the_writer(self):
        post = fake_post(["Legal draft.", "PASS"])
        R.work({"id": "L9", "title": "Legal review", "owner": "Vidhi", "kind": "legal", "status": "todo"}, {"GEMINI_API_KEY": "m"}, post)
        self.assertIn("YOUR ROLE SKILL (legal)", post.calls[0][1]["messages"][0]["content"])
        self.assertIn("Copy the exact words from the file first", post.calls[0][1]["messages"][0]["content"])

    def test_local_fallback_and_defer_when_all_pools_are_spent(self):  # A529
        seen = []
        def post(url, hdr, pay):
            seen.append((url, hdr["Authorization"], pay["model"]))
            return {"choices": [{"message": {"content": "local ok"}}]}
        self.assertEqual(R.call([R.LOCAL], [], {}, post), (None, None))  # not started: skipped, no call
        env = {"KL_LOCAL_URL": "http://127.0.0.1:8080"}
        self.assertEqual(R.call([R.LOCAL], [], env, post), ("local ok", "local/gemma-4-e4b"))
        self.assertEqual(seen[0][:2], ("http://127.0.0.1:8080/v1/chat/completions", "Bearer local"))
        self.assertNotIn("local", [R.family(j[2]) for j in R.judges_for("local/gemma-4-e4b")])  # never judges itself
        self.assertNotIn("google", [R.family(j[2]) for j in R.judges_for("local/gemma-4-e4b")])

    def test_429_near_cap_counts_as_daily(self):
        env = {"KL_RETRY_WAIT": "0", "OPENROUTER_API_KEY": "k"}
        R.used("OPENROUTER_API_KEY", "")  # start today's counters
        R.USAGE["calls"]["OPENROUTER_API_KEY|x:free"] = 40  # 80% of the 50 a day already used
        def post(url, hdr, pay):
            raise R.urllib.error.HTTPError(url, 429, "limit", {}, None)  # no body at all
        R.call([("OPENROUTER_API_KEY", "u", "a:free")], [], env, post)
        self.assertIn("OPENROUTER_API_KEY", R.USAGE["spent"])

if __name__ == "__main__":
    unittest.main()
