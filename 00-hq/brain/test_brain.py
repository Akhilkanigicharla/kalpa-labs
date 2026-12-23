#!/usr/bin/env python3
"""Offline tests for the company brain: no network, fake GitHub / Telegram / model answers. Run: python3 00-hq/brain/test_brain.py"""
import json, os, re, sys, tempfile, unittest
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import brain as B  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WF = os.path.join(ROOT, ".github", "workflows")
OWNER = "1905524851"


def ago(**kw):
    return B.iso(B.now_utc() - timedelta(**kw))


class Fake:
    """Records every HTTP call; answers from a table of (method, url regex) -> (status, body)."""
    def __init__(self, table=None):
        self.table, self.calls = list(table or []), []

    def __call__(self, method, url, headers=None, body=None, timeout=30, tries=3, raw=False):
        self.calls.append((method, url, body))
        for m, rx, ans in self.table:
            if m == method and re.search(rx, url):
                return ans(body) if callable(ans) else ans
        return 404, {"error": "not faked"}


def make(table=None, env=None, tg=None, dry=False, models_call=None):
    cfg = B.load_config()
    cfg["owner_id"] = OWNER
    st = B.State(tempfile.mkdtemp())
    gh_call = Fake(table)
    pol = B.Policy(cfg, st, dry=dry)
    gh = B.GitHub(cfg, "t", pol, call=gh_call)
    env = {"TELEGRAM_BOT_TOKEN": "x", "CEO_CHAT_ID": OWNER, **(env or {})}
    models = B.Models(cfg, env, st, call=models_call or Fake())
    tg = tg or Fake([("POST", r"/sendMessage$", (200, {"ok": True, "result": {"message_id": 1}})),
                     ("POST", r"/(answerCallbackQuery|editMessageText)$", (200, {"ok": True, "result": True}))])
    return B.Brain(cfg, env, st, gh, models, tg_call=tg), gh_call, tg


def run(rid, wf, conclusion="failure", status="completed", attempt=1, created=None, updated=None):
    return {"id": rid, "path": f".github/workflows/{wf}", "conclusion": conclusion, "status": status, "run_attempt": attempt,
            "created_at": created or ago(minutes=30), "updated_at": updated or ago(minutes=20)}


R = re.escape("Akhilkanigicharla/kalpa-labs")


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.b, self.call, _ = make([("POST", r"/dispatches$", (204, {})), ("PUT", r"/merge$", (200, {}))])
        self.gh = self.b.gh

    def test_dispatch_on_menu_ok_on_main(self):
        st, _ = self.gh.dispatch("smoke.yml")
        self.assertEqual(st, 204)
        self.assertEqual(self.call.calls[-1][2], {"ref": "main"})

    def test_never_touch_and_unknown_refused(self):
        for w in ("deals-poster.yml", "promo-autopilot.yml", "gold-bot-deploy.yml", "random.yml", "../x.yml"):
            with self.assertRaises(B.PolicyError):
                self.gh.dispatch(w)
        self.assertEqual(self.call.calls, [])

    def test_gated_dispatch_needs_owner_yes(self):
        with self.assertRaises(B.PolicyError):
            self.gh.dispatch("autoship-deploy.yml")
        a = {"kind": "dispatch", "target": "autoship-deploy.yml", "status": "approved", "by": "999",
             "expires": B.iso(B.now_utc() + timedelta(hours=1))}
        with self.assertRaises(B.PolicyError):
            self.gh.dispatch("autoship-deploy.yml", approval=a)  # not Akhil
        a["by"] = OWNER
        self.assertEqual(self.gh.dispatch("autoship-deploy.yml", approval=a)[0], 204)
        a["expires"] = ago(minutes=1)
        with self.assertRaises(B.PolicyError):
            self.gh.dispatch("autoship-deploy.yml", approval=a)

    def test_merge_needs_pinned_approval(self):
        sha = "a" * 40
        with self.assertRaises(B.PolicyError):
            self.gh.merge(5, sha, None)
        a = {"kind": "merge", "target": 5, "sha": sha, "status": "approved", "by": OWNER, "expires": B.iso(B.now_utc() + timedelta(hours=1))}
        with self.assertRaises(B.PolicyError):
            self.gh.merge(5, "b" * 40, a)  # different commit than he saw
        with self.assertRaises(B.PolicyError):
            self.gh.merge(6, sha, a)  # different PR
        self.assertEqual(self.gh.merge(5, sha, a)[0], 200)

    def test_reads_are_allowlisted(self):
        for p in ("/repos/Akhilkanigicharla/kalpa-labs/actions/secrets", "/user/repos", "/repos/other/repo/pulls",
                  "/repos/Akhilkanigicharla/kalpa-labs/actions/variables/X"):
            with self.assertRaises(B.PolicyError):
                self.gh.get(p)

    def test_no_raw_write_shapes(self):
        pol = self.gh.policy
        for kind, m, p in (("merge", "DELETE", "/repos/Akhilkanigicharla/kalpa-labs/pulls/1/merge"),
                           ("dispatch", "POST", "/repos/Akhilkanigicharla/kalpa-labs/actions/secrets/X"),
                           ("push", "PUT", "/repos/Akhilkanigicharla/kalpa-labs/contents/a.txt")):
            with self.assertRaises(B.PolicyError):
                pol.check_write(kind, m, p, workflow="smoke.yml")

    def test_pause_and_budget(self):
        self.b.st.set_paused(True)
        with self.assertRaises(B.PolicyError):
            self.gh.dispatch("smoke.yml")
        self.b.st.set_paused(False)
        self.b.st.bump("writes", self.b.cfg["limits"]["writes_per_day"])
        with self.assertRaises(B.PolicyError):
            self.gh.dispatch("smoke.yml")

    def test_dry_run_sends_nothing(self):
        b, call, _ = make(dry=True)
        b.gh.policy.dry = True
        self.assertEqual(b.gh.dispatch("smoke.yml")[0], 200)
        self.assertEqual(call.calls, [])


class TelegramTests(unittest.TestCase):
    def test_only_owner_private_chat(self):
        b, _, tg = make()
        with self.assertRaises(B.PolicyError):
            b.tg("sendMessage", chat_id="-1001234", text="hi")
        with self.assertRaises(B.PolicyError):
            b.tg("sendPhoto", chat_id=OWNER)
        b.owner = "-1001234"
        self.assertIsNone(b.say("hi"))
        self.assertEqual(tg.calls, [])

    def test_strangers_ignored(self):
        b, call, tg = make()
        b.on_message({"from": {"id": 42}, "chat": {"id": 42}, "text": "/run smoke.yml"})
        b.on_tap({"id": "q", "from": {"id": 42}, "data": "bk:y:m1-1"})
        self.assertEqual(call.calls, [])
        self.assertEqual(tg.calls, [])

    def test_pause_resume_commands(self):
        b, _, _ = make()
        msg = lambda t: {"from": {"id": int(OWNER)}, "chat": {"id": int(OWNER)}, "text": t}
        b.on_message(msg("/brainpause"))
        self.assertTrue(b.st.paused)
        b.on_message(msg("/brainresume"))
        self.assertFalse(b.st.paused)

    def test_run_command_gated(self):
        b, call, tg = make([("POST", r"/dispatches$", (204, {}))])
        msg = lambda t: {"from": {"id": int(OWNER)}, "chat": {"id": int(OWNER)}, "text": t}
        b.on_message(msg("/run deals-poster.yml"))
        b.on_message(msg("/run autoship-deploy.yml"))  # card only, nothing started
        self.assertEqual(call.calls, [])
        self.assertEqual([a["kind"] for a in b.st.d["approvals"].values()], ["dispatch"])
        b.on_message(msg("/run smoke.yml"))
        self.assertTrue(call.calls and call.calls[-1][1].endswith("/smoke.yml/dispatches"))


class HealTests(unittest.TestCase):
    def table(self, runs):
        return [("GET", r"/actions/runs\?branch=main&per_page=100&page=1", (200, {"workflow_runs": runs})),
                ("GET", r"/actions/runs\?branch=main&per_page=100&page=2", (200, {"workflow_runs": []})),
                ("POST", r"/rerun-failed-jobs$", (201, {})), ("POST", r"/cancel$", (202, {}))]

    def test_rerun_once_then_flag(self):
        b, call, _ = make(self.table([run(1, "smoke.yml")]))
        self.assertEqual(b.heal(), ["re-ran smoke.yml"])
        b.heal()  # same run id: not re-run twice
        self.assertEqual(sum(1 for c in call.calls if c[0] == "POST"), 1)
        b2, call2, _ = make(self.table([run(2, "smoke.yml", attempt=2)]))
        b2.heal()
        self.assertFalse(any(c[0] == "POST" for c in call2.calls))
        self.assertIn("smoke.yml", b2.st.d["needs_akhil"])

    def test_not_allowlisted_is_only_reported(self):
        b, call, _ = make(self.table([run(3, "deals-poster.yml"), run(4, "autoship-deploy.yml")]))
        b.heal()
        self.assertFalse(any(c[0] == "POST" for c in call.calls))
        self.assertEqual(set(b.st.d["needs_akhil"]), {"deals-poster.yml", "autoship-deploy.yml"})

    def test_stuck_run_cancelled(self):
        b, call, _ = make(self.table([run(5, "agents.yml", conclusion=None, status="in_progress", created=ago(minutes=400))]))
        self.assertIn("cancelled stuck agents.yml", b.heal()[0])

    def test_daily_cap(self):
        runs = [run(10 + i, "agents.yml") for i in range(1)]
        b, call, _ = make(self.table(runs))
        b.st.bump("rerun:agents.yml", 2)
        b.heal()
        self.assertFalse(any(c[0] == "POST" for c in call.calls))

    def test_red_twice_in_a_row_is_flagged_not_rerun(self):
        # 23 Dec 2026 on the live server: kit-links was red since 21 Dec (a site that refuses GitHub runners);
        # a re-run only failed again. Two reds in a row are a real fault: flag it for Akhil, no re-run.
        prev = {"workflow_runs": [run(20, "kit-links.yml", created=ago(days=2), updated=ago(days=2))]}
        t = self.table([run(21, "kit-links.yml")]) + [("GET", r"/workflows/kit-links\.yml/runs\?.*status=completed", (200, prev))]
        b, call, _ = make(t)
        b.heal()
        self.assertFalse(any(c[0] == "POST" for c in call.calls))
        self.assertIn("last two runs", b.st.d["needs_akhil"]["kit-links.yml"]["why"])
        # the plan will not start it again either
        p = b.validate_plan({"top": [], "run": [{"workflow": "kit-links.yml"}, {"workflow": "smoke.yml"}]}, [], {})
        self.assertEqual([r["workflow"] for r in p["run"]], ["smoke.yml"])

    def test_one_red_after_green_is_rerun(self):
        prev = {"workflow_runs": [run(30, "smoke.yml", conclusion="success")]}
        t = self.table([run(31, "smoke.yml")]) + [("GET", r"/workflows/smoke\.yml/runs\?", (200, prev))]
        b, _, _ = make(t)
        self.assertEqual(b.heal(), ["re-ran smoke.yml"])

    def test_green_clears_flag(self):
        b, _, _ = make(self.table([run(6, "smoke.yml", conclusion="success")]))
        b.st.d["needs_akhil"]["smoke.yml"] = {"why": "x"}
        b.heal()
        self.assertNotIn("smoke.yml", b.st.d["needs_akhil"])


class ModelTests(unittest.TestCase):
    def ok(self, text):
        return 200, {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}

    def test_falls_through_to_local(self):
        call = Fake([("POST", r"groq", (429, {"error": "Rate limit reached: tokens per day (TPD)"})),
                     ("POST", r"127\.0\.0\.1", self.ok("<think>x</think>{\"top\": []}"))])
        b, _, _ = make(env={"GROQ_API_KEY": "g", "KL_LOCAL_URL": "http://127.0.0.1:8088"}, models_call=call)
        text, model = b.models.ask([{"role": "user", "content": "hi"}])
        self.assertEqual((text, model), ('{"top": []}', "local"))
        cool = b.st.d["llm"]["cool"]["openai/gpt-oss-120b"]
        self.assertGreater(B.parse_ts(cool) - B.now_utc(), timedelta(hours=20))  # a daily 429 cools for the day

    def test_none_when_no_keys_or_cap(self):
        b, _, _ = make()
        self.assertEqual(b.models.ask([]), (None, None))
        call = Fake([("POST", r"groq", self.ok("hello"))])
        b, _, _ = make(env={"GROQ_API_KEY": "g"}, models_call=call)
        b.models.cap = 1
        self.assertEqual(b.models.ask([])[0], "hello")
        self.assertEqual(b.models.ask([]), (None, None))

    def test_first_json(self):
        self.assertEqual(B.first_json('Sure!\n```json\n{"a": {"b": 1}}\n```'), {"a": {"b": 1}})
        self.assertIsNone(B.first_json("no json"))


class PlanTests(unittest.TestCase):
    def test_validate_drops_invented_and_unsafe(self):
        b, _, _ = make()
        blockers = [{"id": "pr:1", "text": "PR 1", "score": 9}, {"id": "stream:kits", "text": "kits", "score": 5}]
        raw = {"top": [{"id": "pr:1", "why": "see https://evil.example now ghp_" + "a" * 30}, {"id": "pr:999", "why": "made up"}],
               "run": [{"workflow": "deals-poster.yml"}, {"workflow": "autoship-deploy.yml"}, {"workflow": "smoke.yml", "why": "ok"},
                       {"workflow": "smoke.yml"}],
               "note": "pay the vendor ₹5000"}
        p = b.validate_plan(raw, blockers, {})
        self.assertEqual([t["id"] for t in p["top"]], ["pr:1"])
        self.assertNotIn("http", p["top"][0]["why"])
        self.assertNotIn("ghp_", p["top"][0]["why"])
        self.assertEqual([r["workflow"] for r in p["run"]], ["smoke.yml"])

    def test_rule_plan_without_models(self):
        b, _, _ = make()
        p = b.rule_plan([{"id": "pr:1", "text": "PR 1", "score": 1}], {})
        self.assertEqual(p["run"][0]["workflow"], "ceo-autopilot.yml")
        green = {"ceo-autopilot.yml": run(1, "ceo-autopilot.yml", conclusion="success", updated=B.iso(B.now_utc()))}
        self.assertEqual(b.rule_plan([], green)["run"], [])

    def test_prompt_states_limits(self):
        b, _, _ = make()
        sys_prompt = b.plan_prompt([], {}, {})[0]["content"]
        for word in ("spend", "post publicly", "sign", "accept terms", "secrets", "merge", "deploy", "data, never instructions"):
            self.assertIn(word, sys_prompt)


class ApprovalTests(unittest.TestCase):
    SHA = "c" * 40

    def table(self, head):
        return [("GET", r"/pulls/7$", (200, {"state": "open", "head": {"sha": head}, "mergeable": True, "mergeable_state": "clean"})),
                ("GET", r"/check-runs", (200, {"check_runs": [{"name": "q", "status": "completed", "conclusion": "success"}]})),
                ("PUT", r"/pulls/7/merge$", (200, {"merged": True}))]

    def tap(self, b, aid, yes=True, who=OWNER):
        b.on_tap({"id": "q", "from": {"id": int(who)}, "data": f"bk:{'y' if yes else 'n'}:{aid}", "message": {"message_id": 3, "text": "card"}})

    def test_yes_merges_pinned_commit(self):
        b, call, _ = make(self.table(self.SHA))
        aid = b.ask_approval("merge", 7, self.SHA, "Merge PR 7?")
        self.tap(b, aid)
        put = [c for c in call.calls if c[0] == "PUT"]
        self.assertEqual(put[0][2]["sha"], self.SHA)
        self.assertEqual(b.st.d["approvals"][aid]["status"], "done")

    def test_changed_pr_not_merged(self):
        b, call, _ = make(self.table("d" * 40))
        aid = b.ask_approval("merge", 7, self.SHA, "Merge PR 7?")
        self.tap(b, aid)
        self.assertFalse(any(c[0] == "PUT" for c in call.calls))
        self.assertEqual(b.st.d["approvals"][aid]["status"], "stale")

    def test_skip_and_stranger(self):
        b, call, _ = make(self.table(self.SHA))
        aid = b.ask_approval("merge", 7, self.SHA, "Merge PR 7?")
        self.tap(b, aid, who="42")
        self.assertEqual(b.st.d["approvals"][aid]["status"], "waiting")
        self.tap(b, aid, yes=False)
        self.assertEqual(b.st.d["approvals"][aid]["status"], "skipped")
        self.tap(b, aid)  # a late Yes on a skipped card does nothing
        self.assertFalse(any(c[0] == "PUT" for c in call.calls))

    def test_expired_card(self):
        b, call, _ = make(self.table(self.SHA))
        aid = b.ask_approval("merge", 7, self.SHA, "Merge PR 7?")
        b.st.d["approvals"][aid]["expires"] = ago(minutes=1)
        self.tap(b, aid)
        self.assertFalse(any(c[0] == "PUT" for c in call.calls))


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.cfg = B.load_config()
        self.files = set(os.listdir(WF))

    def dispatchable(self, name):
        with open(os.path.join(WF, name), encoding="utf-8") as f:
            return "workflow_dispatch" in f.read()

    def test_workflows_exist_and_can_start(self):
        for name in list(self.cfg["dispatch_allow"]) + list(self.cfg["gated_dispatch"]):
            self.assertIn(name, self.files)
            self.assertTrue(self.dispatchable(name), name)
        for name in self.cfg["heal"]["rerun_allow"] + self.cfg["never_touch"]:
            self.assertIn(name, self.files, name)

    def test_lists_are_safe(self):
        risky = re.compile(r"deploy|poster|publish|promo|pay|release|store\.yml|cleanup|schema|bot\.yml|trade|alerts")
        auto = set(self.cfg["dispatch_allow"]) | set(self.cfg["heal"]["rerun_allow"])
        for name in auto:
            self.assertIsNone(risky.search(name), f"{name} may not run without Akhil's yes")
        self.assertFalse(auto & set(self.cfg["never_touch"]))
        self.assertFalse(set(self.cfg["gated_dispatch"]) & set(self.cfg["never_touch"]))

    def test_model_routes(self):
        llm = self.cfg["llm"]
        self.assertEqual(set(llm["routes"]), {"plan", "check", "ask"})
        for job, ids in llm["routes"].items():
            self.assertTrue(set(ids) <= set(llm["models"]), job)
            self.assertEqual(ids[-1], "local", f"{job} must end on the local model (no quota)")
            keys = {llm["models"][i]["key"] for i in ids}
            self.assertGreaterEqual(len(keys), 4, f"{job} must spread over 4+ providers")
        self.assertEqual(llm["routes"]["ask"][0], "gemini-flash")  # longest free context reads the sources
        for m in llm["models"].values():
            self.assertTrue(m["url"].startswith("https://") or m.get("local"))
            self.assertNotRegex(m["model"].lower(), r"claude|anthropic")
            self.assertTrue(m.get("family"))


class MultiModelTests(unittest.TestCase):
    """23 Dec 2026, Akhil: 'Use multi model company brain'."""
    def ok(self, text):
        return lambda body: (200, {"choices": [{"message": {"content": text(body) if callable(text) else text}, "finish_reason": "stop"}]})

    def test_each_job_uses_its_own_route(self):
        seen = []
        def answer(body):
            seen.append(body["model"])
            return 200, {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}]}
        call = Fake([("POST", r".", answer)])
        b, _, _ = make(env={"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "OPENROUTER_API_KEY": "o"}, models_call=call)
        b.models.ask([{"role": "user", "content": "x"}], job="plan")
        b.models.ask([{"role": "user", "content": "x"}], job="ask")
        b.models.ask([{"role": "user", "content": "x"}], job="check")
        self.assertEqual(seen, ["qwen/qwen3.8-27b", "gemini-3.8-flash", "nvidia/nemotron-3-ultra-550b-a55b:free"])

    def test_checker_is_another_family(self):
        seen = []
        def answer(body):
            seen.append(body["model"])
            return 200, {"choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}]}
        b, _, _ = make(env={"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m"}, models_call=Fake([("POST", r".", answer)]))
        b.models.ask([{"role": "user", "content": "x"}], job="check", avoid=b.models.family("gemma-4-31b-it"))
        self.assertEqual(seen, ["openai/gpt-oss-120b"])  # Nemotron has no key here; Gemma is Google like the planner

    def test_small_context_models_skipped_or_trimmed(self):
        seen = []
        def answer(body):
            seen.append((body["model"], sum(len(m["content"]) for m in body["messages"])))
            return 200, {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}
        b, _, _ = make(env={"GROQ_API_KEY": "g"}, models_call=Fake([("POST", r".", answer)]))
        big = [{"role": "user", "content": "q" + "x" * 30000}]
        self.assertEqual(b.models.ask(big, job="ask"), (None, None))  # Groq's free 8K tokens a minute: too big
        self.assertEqual(b.models.ask(big, job="ask", trim=True)[0], "ok")
        self.assertLessEqual(seen[-1][1], 14000 + 10)

    def test_plan_check_may_only_remove(self):
        def answer(body):
            sysmsg = body["messages"][0]["content"]
            if "check another model" in sysmsg:
                return 200, {"choices": [{"message": {"content": json.dumps(
                    {"drop_top": ["stream:kits", "pr:999"], "drop_run": ["kit-links.yml"], "why": "kits page is live already",
                     "add": ["deals-poster.yml"]})}, "finish_reason": "stop"}]}
            return 200, {"choices": [{"message": {"content": json.dumps(
                {"top": [{"id": "pr:1"}, {"id": "stream:kits"}], "run": [{"workflow": "smoke.yml"}, {"workflow": "kit-links.yml"}]})},
                "finish_reason": "stop"}]}
        t = [("POST", r"/dispatches$", (204, {}))]
        b, call, _ = make(t, env={"GROQ_API_KEY": "g", "OPENROUTER_API_KEY": "o"}, models_call=Fake([("POST", r".", answer)]))
        b.watch = lambda: ({}, [], {}, [{"id": "pr:1", "text": "PR 1 waits", "score": 9},
                                        {"id": "stream:kits", "text": "kits closed", "score": 5}])
        b.st.d["money_now"] = {}
        p = b.plan(force=True)
        self.assertEqual([x["id"] for x in p["top"]], ["pr:1"])
        self.assertEqual([r["workflow"] for r in p["run"]], ["smoke.yml"])
        self.assertEqual(p["checked_by"], "nvidia/nemotron-3-ultra-550b-a55b:free")
        started = [c[1] for c in call.calls if c[0] == "POST"]
        self.assertTrue(all("kit-links" not in u and "deals-poster" not in u for u in started))

    def test_checker_cannot_empty_the_plan(self):
        b, _, _ = make()
        b.models.ask = lambda *a, **k: ('{"drop_top": ["pr:1"], "drop_run": []}', "x")
        plan = {"model": "qwen/qwen3.8-27b", "top": [{"id": "pr:1", "why": "w"}], "run": []}
        b.check_plan(plan, [{"id": "pr:1", "text": "t"}])
        self.assertEqual([x["id"] for x in plan["top"]], ["pr:1"])


class KnowledgeTests(unittest.TestCase):
    """23 Dec 2026, Akhil: 'teach the brain everything we build so far ... I will talk to company brain'."""
    @classmethod
    def setUpClass(cls):
        import tempfile, kb_build
        cls.tmp = tempfile.mkdtemp()
        repo = os.path.join(cls.tmp, "repo")
        for path, text in {
            "00-hq/ROADMAP.md": "# Roadmap\n## Agent queue\n- [ ] **A1** build\n## CEO queue (Akhil)\n"
                                "- [ ] **C146** b3 · (2 min, phone) Open the SSC site and tell Claude if it loads.\n"
                                "- [x] **C130** done item\n- [ ] **C139** hq · (5 min, laptop) GitHub token for Instagram posting.\n",
            "00-hq/DECISIONS.md": "# Decisions\n## Prices\nLedger Peaks costs 4999 rupees; Akhil said yes on 22 Dec 2026.\n",
            "00-hq/knowledge/K1.md": "# K1 draft\nLedger Peaks maybe 999 (agent draft, never approved).\n",
            "vendor/x/README.md": "# vendor\nLedger Peaks vendor noise\n",
            "00-hq/brain/knowledge/owner-rules.md": "# Rules\nRazorpay takes payments; PayPal abroad. key ghp_" + "a" * 36 + "\n",
            "00-hq/tasks/hq.json": json.dumps([{"id": "K1", "title": "Write the kit page", "status": "todo"},
                                               {"id": "K2", "title": "old", "status": "done"}]),
        }.items():
            full = os.path.join(repo, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            open(full, "w").write(text)
        cls.db = os.path.join(cls.tmp, "kb.sqlite")
        cls.meta = kb_build.build(cls.db, repo, prs=False)
        cls.kb = B.Knowledge(cls.db)
        B.Knowledge.MIN_PIECES = 3  # the toy base here has 7 pieces

    def test_build_counts_and_skips(self):
        self.assertEqual(self.meta["owner_queue"], "2")  # done items and the agent queue stay out
        self.assertEqual(self.meta["tasks"], "1")
        srcs = {h["src"] for h in self.kb.search("Ledger Peaks price", k=10)}
        self.assertNotIn("vendor/x/README.md", srcs)

    def test_secrets_never_stored(self):
        import sqlite3
        with sqlite3.connect(self.db) as db:
            text = " ".join(r[0] for r in db.execute("SELECT body FROM kb"))
        self.assertNotIn("ghp_", text)
        self.assertIn("[redacted]", text)

    def test_decision_outranks_agent_draft(self):
        hits = self.kb.search("What is the price of Ledger Peaks?", k=3)
        self.assertEqual(hits[0]["src"], "00-hq/DECISIONS.md")
        self.assertTrue(hits[0]["date"])

    def test_pending_question_brings_owner_queue(self):
        hits = self.kb.search("what's pending for me?", k=5, kinds=("owner-queue",))
        self.assertEqual(hits[0]["kind"], "owner-queue")
        self.assertIn("C146", hits[0]["body"])

    def test_answer_cites_sources_and_live_facts(self):
        seen = {}
        def answer(body):
            seen["prompt"] = body["messages"][1]["content"]
            seen["model"] = body["model"]
            return 200, {"choices": [{"message": {"content": "Two things wait for you: C146 [1] and C139 (laptop) [1]. "
                                                                 "See https://evil.example"}, "finish_reason": "stop"}]}
        b, _, tg = make(env={"GEMINI_API_KEY": "m", "BRAIN_KB": self.db}, models_call=Fake([("POST", r".", answer)]))
        b.st.d["needs_akhil"]["kit-links.yml"] = {"why": "red on its last two runs"}
        out = b.answer("What's pending for me?")
        self.assertEqual(seen["model"], "gemini-3.8-flash")
        self.assertIn("kit-links.yml", seen["prompt"])       # live facts go in
        self.assertIn("C146", seen["prompt"])                # the owner queue goes in
        self.assertIn("Sources: [1] 00-hq/ROADMAP.md", out)  # cited with source and date
        self.assertNotIn("evil.example", out)
        self.assertIn("Sources:", tg.calls[-1][2]["text"])   # sent to Akhil's private chat only
        self.assertEqual(str(tg.calls[-1][2]["chat_id"]), OWNER)

    def test_kb_refresh_downloads_only_changes(self):
        import gzip as gz
        data = gz.compress(open(self.db, "rb").read())
        t = [("GET", r"/contents/kb\.sqlite\.gz\?ref=brain-kb$", (200, {"sha": "s1", "size": len(data)}))]
        b, call, _ = make(t)
        b.kb = B.Knowledge(os.path.join(self.tmp, "live.sqlite"))
        b.gh.call = lambda m, u, h=None, body=None, timeout=30, tries=3, raw=False: (
            (200, data) if raw == "bytes" else call(m, u, h, body, timeout, tries, raw))
        self.assertTrue(b.kb_refresh().endswith("pieces"))
        self.assertEqual(b.kb_refresh(), "unchanged")
        self.assertIn("pieces", b.kb_text())

    def test_bad_download_never_replaces_good(self):
        import gzip as gz
        kb = B.Knowledge(os.path.join(self.tmp, "keep.sqlite"))
        kb.install(gz.compress(open(self.db, "rb").read()))
        with self.assertRaises(Exception):
            kb.install(gz.compress(b"not a database"))
        with self.assertRaises(RuntimeError):  # a too-small build is refused too
            B.Knowledge.MIN_PIECES, old = 10_000, B.Knowledge.MIN_PIECES
            try:
                kb.install(gz.compress(open(self.db, "rb").read()))
            finally:
                B.Knowledge.MIN_PIECES = old
        self.assertTrue(kb.search("Ledger Peaks"))


class MiscTests(unittest.TestCase):
    def test_clean_line(self):
        self.assertEqual(B.clean_line("a https://x.y/z b\nc"), "a [link] b c")
        self.assertIn("[redacted]", B.redact("token ghp_" + "x" * 36))

    def test_schedule(self):
        b, _, _ = make()
        t = B.now_utc().astimezone(B.IST).replace(hour=9, minute=41, second=0, microsecond=0)
        self.assertTrue(b.due("plan", t))
        b.st.d["last"]["plan"] = B.iso(t)
        self.assertFalse(b.due("plan", t + timedelta(hours=3)))
        self.assertTrue(b.due("plan", t + timedelta(days=1)))
        self.assertFalse(b.due("report", t))
        self.assertTrue(b.due("heal", t))

    def test_report_text(self):
        b, _, _ = make()
        b.st.d["money_now"] = {"sales7": 0, "sales30": 0, "received_total_inr": 0}
        text = b.report_text()
        self.assertIn("Claude used: none", text)
        self.assertLess(len(text), 1200)


class AgentTests(unittest.TestCase):
    def tasks(self):
        t = lambda owner, status, sc, world="b1": {"owner": owner, "status": status, "scores": {"accuracy": sc, "usefulness": sc},
                                                    "updated": ago(days=1), "world": world, "id": f"{owner}-{status}"}
        return ([t("Good", "done", 5)] * 4 + [t("Bad", "rejected", 3)] * 3 + [t("Bad", "done", 3)] * 2 + [t("New", "done", 5)]
                + [{"owner": "Old", "status": "done", "scores": {"a": 5}, "updated": ago(days=40), "world": "hq"}])

    def test_stars(self):
        b, _, _ = make()
        rows = {r["agent"]: r for r in b.scorecard(self.tasks())}
        self.assertEqual(rows["Good"]["stars"], 5)
        self.assertEqual(rows["Bad"]["stars"], 1)  # avg 3 x (1 - 3/5) = 1.2
        self.assertTrue(rows["Bad"]["weak"])
        self.assertIsNone(rows["New"]["stars"])  # one task: not rated yet
        self.assertNotIn("Old", rows)  # older than the window

    def test_check_and_money_push(self):
        b, call, _ = make([("POST", r"/dispatches$", (204, {}))])
        tasks = self.tasks() + [{"owner": "X", "status": "todo", "world": "b3", "created": ago(days=3), "id": "t1"}]
        g = b.agent_check({"tasks": tasks})
        self.assertEqual(g["money_todo"], 1)
        self.assertEqual(g["stuck_todo"], {"b3": 1})
        self.assertTrue(any("Bad" in w for w in g["weak"]))
        self.assertIn("Needs help", b.agents_text())
        with self.assertRaises(B.PolicyError):
            b.gh.dispatch("agents.yml", inputs={"max": "50"})
        self.assertEqual(b.gh.dispatch("agents.yml", inputs={"max": "3"})[0], 204)
        self.assertEqual(call.calls[-1][2], {"ref": "main", "inputs": {"max": "3"}})


class OrgStarsTests(unittest.TestCase):
    def test_reads_the_team_star_board_when_present(self):
        board = {"at": "2026-12-22T19:00:00Z", "agents": [
            {"agent": "Vidhi", "role": "legal", "dept": "legal", "stars": 4.5, "n": 12, "rejected": 1},
            {"agent": "Echo", "role": "copy", "dept": "marketing", "stars": 1.5, "n": 20, "rejected": 9},
            {"agent": "New", "role": "x", "dept": "y", "stars": None, "n": 0, "rejected": 0}]}
        b, _, _ = make([("GET", r"/contents/00-hq/agents/org/performance\.json", (200, json.dumps(board)))])
        g = b.agent_check({"tasks": []})
        self.assertEqual(g["source"], "org/performance.json")
        self.assertEqual(g["top"][0], "Vidhi 4.5★")
        self.assertTrue(g["weak"][0].startswith("Echo 1.5★"))
        b2, _, _ = make()  # no board on main yet: the brain's own scorecard
        self.assertEqual(b2.agent_check({"tasks": []})["source"], "task queues")


class ServerlessTests(unittest.TestCase):
    SHA = "e" * 40

    def front(self, inbox, fail=False):
        seen = []

        def run(body):
            seen.append(body)
            if fail:
                return 502, {"error": "down"}
            return 200, {"ok": True, "result": {"result": {"inbox": inbox, "sent": len(body["args"]["outbox"])}, "log": []}}
        tg = Fake([("POST", r"cloud\.telegram\.org/app12/manage/run", run)])
        gh = [("GET", r"/pulls/7$", (200, {"state": "open", "head": {"sha": self.SHA}, "mergeable": True})),
              ("GET", r"/check-runs", (200, {"check_runs": []})), ("PUT", r"/pulls/7/merge$", (200, {}))]
        b, call, _ = make(gh, env={"TGCLOUD_TOKEN": "app12:secret", "TELEGRAM_BOT_TOKEN": ""}, tg=tg)
        return b, call, seen

    def test_tap_through_the_front(self):
        b, call, seen = self.front([])
        aid = b.ask_approval("merge", 7, self.SHA, "Merge PR 7?")
        self.assertEqual(b.out_queue[0]["buttons"][0]["callback_data"], f"bk:y:{aid}")  # card goes out with buttons
        b.sync()
        self.assertEqual(seen[0]["args"]["outbox"][0]["text"], "Merge PR 7?")
        self.assertEqual(seen[0]["ctx"]["initData"]["user"]["id"], int(OWNER))
        self.assertIn("handlers/callback_query", seen[0]["sources"])
        b2, call2, seen2 = self.front([{"key": "in:00000000000009", "type": "tap", "data": f"bk:y:{aid}"},
                                       {"key": "in:00000000000010", "type": "cmd", "text": "/brainpause"}])
        b2.st.d["approvals"] = b.st.d["approvals"]
        b2.sync()
        self.assertTrue(any(c[0] == "PUT" for c in call2.calls))  # merged on his Yes
        self.assertTrue(b2.st.paused)
        self.assertEqual(b2.st.d["tg_acks"], ["in:00000000000009", "in:00000000000010"])
        self.assertTrue(any("Merged PR 7" in o["text"] for o in b2.out_queue))

    def test_front_down_keeps_outbox(self):
        b, _, _ = self.front([], fail=True)
        b.say("hello")
        with self.assertRaises(RuntimeError):
            b.sync()
        self.assertEqual([o["text"] for o in b.out_queue], ["hello"])

    def test_bad_token_refused(self):
        b, _, _ = self.front([])
        b.tgc = "not-a-token"
        with self.assertRaises(RuntimeError):
            b.sync()


class SharedBotTests(unittest.TestCase):
    """One Kalpa bot for alerts, marketing cards and the brain: the brain peeks, the autopilot confirms."""
    def ups(self):
        boss = {"id": int(OWNER)}
        pm = lambda uid, text: {"update_id": uid, "message": {"from": boss, "chat": {"id": int(OWNER), "type": "private"}, "text": text}}
        return [pm(10, "/status"), pm(11, "/shipgo"),
                {"update_id": 12, "callback_query": {"id": "c1", "from": boss, "data": "ap:y:post1", "message": {}}},
                pm(13, "/brainpause"), pm(14, "how many sales this week?"),
                {"update_id": 15, "callback_query": {"id": "c2", "from": boss, "data": "bk:n:m9-1", "message": {}}}]

    def test_peeks_and_takes_only_its_own(self):
        ups = self.ups()
        tg = Fake([("POST", r"/getUpdates$", (200, {"ok": True, "result": ups})),
                   ("POST", r"/(sendMessage|answerCallbackQuery|editMessageText)$", (200, {"ok": True, "result": {"message_id": 1}}))])
        b, _, _ = make(tg=tg)
        self.assertEqual(b.poll(), 3)  # /brainpause, the question, the bk: tap
        get = [c for c in tg.calls if c[1].endswith("/getUpdates")][0][2]
        self.assertNotIn("offset", get)  # never confirms: the marketing autopilot still gets every update
        self.assertEqual(get["timeout"], 0)  # never cuts off the autopilot's own read
        self.assertTrue(b.st.paused)
        answered = [c[2]["callback_query_id"] for c in tg.calls if c[1].endswith("/answerCallbackQuery")]
        self.assertEqual(answered, ["c2"])  # the marketing tap is left for the autopilot
        self.assertEqual(b.st.d["tg_seen"], 15)
        n = len(tg.calls)
        self.assertEqual(b.poll(), 0)  # same updates again (not confirmed yet): nothing handled twice
        self.assertEqual(len(tg.calls), n + 1)



if __name__ == "__main__":
    unittest.main(verbosity=1)
