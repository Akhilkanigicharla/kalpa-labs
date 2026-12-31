"""A530 tests: the specialist org, its department gates, stars, stage gates and the idea backlog. No network."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "org"))
import runner  # noqa: E402
import org  # noqa: E402
import performance  # noqa: E402
import pipeline  # noqa: E402
import ideas  # noqa: E402

ROOT = runner.ROOT
FAKE_KEY = "gsk" + "_" + "abcdefghijklmnopqrstuvwxyz" + "123456"  # built at run time so no key-shaped text sits in the code
ENV = {"GROQ_API_KEY": "k", "GEMINI_API_KEY": "k", "OPENROUTER_API_KEY": "k", "KL_RETRY_WAIT": "0"}


class FakePost:
    """Writer answers `draft`; any later call (the judge) answers PASS with good scores."""
    def __init__(self, draft):
        self.draft, self.calls = draft, []

    def __call__(self, url, hdr, pay):
        self.calls.append(pay)
        text = self.draft if len(self.calls) == 1 else "SCORES accuracy=5 usefulness=5 complete=5 rules=5\nPASS"
        return {"choices": [{"message": {"content": text}, "finish_reason": "stop"}], "usage": {}}


def run(role, draft, title="Task"):
    task = {"id": "T-1", "world": "hq", "owner": "Someone", "role": role, "title": title, "details": "", "read": []}
    post = FakePost(draft)
    return runner.work(task, ENV, post, ROOT), post


class Org(unittest.TestCase):
    def test_org_is_valid_and_large(self):
        self.assertEqual(org.check(kinds=set(runner.ROUTES)), [])
        rs = org.roles()
        self.assertGreaterEqual(len(rs), 95)
        self.assertEqual(len(org.load()["departments"]), 13)
        self.assertIn("rnd", org.load()["departments"])  # the money-research department Sir asked for
        for r in rs.values():
            self.assertNotEqual(r["reviewer"], r["id"])
            self.assertIn(r["kind"], runner.ROUTES)

    def test_old_agent_names_map_to_roles(self):
        self.assertEqual(org.role_for({"owner": "Vidhi"})["id"], "legal-contracts")
        self.assertEqual(org.role_for({"owner": "Bhasha"})["id"], "content-translator")
        self.assertEqual(org.role_for({"role": "sec-appsec", "owner": "Vidhi"})["id"], "sec-appsec")

    def test_owner_alias_only_counts_for_its_own_kind(self):
        self.assertEqual(runner.task_kind({"title": "Fix the kit-pay bug in pay-core.mjs", "owner": "Kavi"}), "code")
        self.assertIsNone(runner.org_role({"title": "Fix the kit-pay bug in pay-core.mjs", "owner": "Kavi"}))
        self.assertEqual(runner.task_kind({"title": "Write anything", "role": "eng-backend"}), "code")

    def test_role_skill_reaches_the_writer(self):
        res, post = run("content-copywriter", "A clear offer: the TGPSC kit costs ₹199 and has 400 questions.")
        sys_msg = post.calls[0]["messages"][0]["content"]
        self.assertIn("the Copywriter of Kalpa Labs", sys_msg)
        self.assertIn("one clear promise, no fake urgency", sys_msg)


class Gates(unittest.TestCase):
    """Department gates reject weak work in code, before any judge call (0 tokens)."""
    BAD = [
        ("content-fact-checker", "Claim 1 is true. Claim 2 is true. Everything checks out.", "source link"),
        ("content-copywriter", "Guaranteed results! Act now, only 3 left at this price.", "hype"),
        ("sales-sdr", "Hi " + "very long message " * 60, "too long"),
        ("eng-backend", "I would change the webhook to verify the signature.", "no code"),
        ("product-pricing", "We should charge a fair price for every market. https://example.com/p", "no numbers"),
        ("content-translator", "Hello, see our repo github.com/akhilkanigicharla/kalpa-labs for details", "repository"),
        ("cs-support", "Use key " + FAKE_KEY + " to log in", "secret"),
        ("product-pm-kits", "We will build a kit. It will be good.", "Acceptance"),
        ("qa-exploratory", "The page broke when I tapped pay.", "numbered steps"),
        ("rnd-market-validator", "People want this. https://a.example/x https://b.example/y", "3 source"),
    ]

    def test_bad_work_is_rejected_without_a_judge(self):
        for role, draft, why in self.BAD:
            with self.subTest(role=role):
                res, post = run(role, draft)
                self.assertEqual(res["vmodel"], "gate", res)
                self.assertTrue(res["verdict"].startswith("FIX"))
                self.assertIn(why.lower(), res["verdict"].lower())
                self.assertEqual(len(post.calls), 1)  # the writer only
                task = {"id": "T-1", "status": "todo", "title": "t"}
                self.assertEqual(runner.apply(task, res, tempfile.mkdtemp()), "todo")  # sent back, a try used
                self.assertEqual(task["tries"], 1)

    def test_good_work_goes_to_the_department_judge(self):
        good = ("Verified: the TS DSC SGT notification is dated 2026-11-02 https://schooledu.telangana.gov.in/a "
                "and lists 6 papers https://tspsc.gov.in/b; Praveen Sir's summary agrees https://youtube.com/watch?v=c")
        res, post = run("content-fact-checker", good)
        self.assertEqual(len(post.calls), 2)
        judge = post.calls[1]["messages"][0]["content"]
        self.assertIn("FACT CHECKER", judge.upper())
        self.assertIn("three sources for key claims", judge)
        self.assertTrue(res["verdict"].endswith("PASS"))

    def test_gate_reviewer_is_never_the_maker(self):
        for r in org.roles().values():
            self.assertNotEqual(org.roles()[r["reviewer"]]["id"], r["id"])


class Stars(unittest.TestCase):
    def test_quality_score(self):
        q = performance.quality
        self.assertIsNone(q({"status": "todo"}))
        self.assertEqual(q({"status": "review", "scores": {"a": 5, "b": 5}, "tries": 0}), 1.0)
        self.assertEqual(q({"status": "rejected", "scores": {"a": 1}, "tries": 3}), 0.0)
        self.assertLessEqual(q({"status": "review", "scores": {"a": 5}, "tries": 0, "sir_vote": "down"}), 0.4)
        self.assertEqual(q({"status": "review", "scores": {"a": 5}, "incident": "INC001"}), 0.0)
        self.assertGreater(q({"status": "review", "scores": {"a": 3}, "tries": 1, "outcome": "sale"}),
                           q({"status": "review", "scores": {"a": 3}, "tries": 1}))

    def _queue(self, root, tasks):
        os.makedirs(os.path.join(root, "00-hq", "tasks"))
        json.dump(tasks, open(os.path.join(root, "00-hq", "tasks", "hq.json"), "w"))

    def test_stars_retrain_swap_and_more_work(self):
        root = tempfile.mkdtemp()
        bad = [{"id": f"b{i}", "role": "content-copywriter", "status": "rejected", "tries": 3, "scores": {"a": 1}} for i in range(12)]
        good = [{"id": f"g{i}", "role": "mkt-seo", "status": "review", "tries": 0, "scores": {"a": 5}, "sir_vote": "up"} for i in range(35)]
        new = [{"id": "n1", "role": "design-ui", "status": "review", "tries": 0, "scores": {"a": 5}}]
        self._queue(root, bad + good + new)
        p = performance.build(root)
        self.assertEqual(p["roles"]["content-copywriter"]["action"], "retrain")
        self.assertLess(p["roles"]["content-copywriter"]["score"], 2.5)
        self.assertEqual(p["roles"]["mkt-seo"]["action"], "more work")
        self.assertEqual(p["work_weight"]["mkt-seo"], 1.5)
        self.assertTrue(p["roles"]["design-ui"]["provisional"])
        self.assertLess(p["roles"]["design-ui"]["stars"], 5)  # 1 good task is shrunk toward the department average
        self.assertGreater(p["roles"]["mkt-seo"]["rank_score"], p["roles"]["design-ui"]["rank_score"])  # Wilson: 35 of 35 beats 1 of 1
        prev = {"roles": {"content-copywriter": {"action": "retrain", "retrains": 2}}}
        self.assertEqual(performance.build(root, previous=prev)["roles"]["content-copywriter"]["action"], "swap")
        self.assertIn("Copywriter", performance.leaderboard(p))

    def test_sir_vote_and_work_weight_order(self):
        root = tempfile.mkdtemp()
        self._queue(root, [{"id": "x1", "role": "mkt-seo", "status": "review"}])
        self.assertTrue(performance.vote("x1", "down", root))
        self.assertEqual(json.load(open(os.path.join(root, "00-hq", "tasks", "hq.json")))[0]["sir_vote"], "down")
        q = [{"id": "a", "status": "todo", "priority": "P1", "created": "1", "role": "content-copywriter"},
             {"id": "b", "status": "todo", "priority": "P1", "created": "2", "role": "mkt-seo"}]
        self.assertEqual([t["id"] for t in runner.pick(q, 2, {"mkt-seo": 1.5})], ["b", "a"])


class StageGates(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.p = pipeline.Pipeline(self.dir)
        self.p.open_item("I1", "Sell the syllabus API", "eng-api", "syllabus-api", "rnd-gate", at="2026-12-01T00:00:00Z")

    def walk_to(self, stage):
        signs = {"G0 idea": ("rnd-gate", "RICE 120"), "G1 research": ("content-fact-checker", ["https://a.x/1", "https://b.x/2", "https://c.x/3"]),
                 "G2 spec": ("product-gate", "spec ok"), "G3 build": ("eng-api", "branch api-v1"), "G4 review": ("eng-code-reviewer", "diff ok"),
                 "G5 qa": ("qa-regression-gate", "tests green"), "G6 security": ("sec-appsec", "scan clean"), "G7 staging": ("eng-release", "preview ok")}
        while self.p.data["items"]["I1"]["stage"] != stage:
            who, ev = signs[self.p.data["items"]["I1"]["stage"]]
            self.p.sign("I1", who, "go", ev)

    def test_full_path_needs_sir_and_a_version(self):
        self.walk_to("G8 approval")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "exec-ceo", "go", "looks fine")  # no agent can approve for Sir
        self.p.sign("I1", "sir", "go", "Sir tapped Approve in Telegram")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "eng-release", "go", "tagged", version="one")
        self.p.sign("I1", "eng-release", "go", "tagged", version="v1.0.0")
        self.assertEqual(self.p.data["items"]["I1"]["state"], "released")
        self.p.open_item("I2", "API v2", "eng-api", "syllabus-api", "rnd-gate")
        self.p.data["items"]["I2"]["stage"] = "G9 release"
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I2", "eng-release", "go", "tagged", version="v0.9.0")  # versions only go up
        self.assertTrue(self.p.verify())

    def test_four_eyes_evidence_and_sources(self):
        self.p.sign("I1", "rnd-gate", "go", "RICE 120")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "content-fact-checker", "go", ["https://a.x/1"])  # research needs 3 links
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "content-fact-checker", "go", "")  # no evidence
        self.p.sign("I1", "content-fact-checker", "go", ["https://a.x/1", "https://b.x/2", "https://c.x/3"])
        self.p.sign("I1", "product-gate", "go", "spec ok")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "eng-code-reviewer", "go", "built")  # only the owner builds
        self.p.sign("I1", "eng-api", "go", "branch api-v1")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "eng-api", "go", "I reviewed my own diff")  # wrong signer at review

    def test_incident_blocks_release_until_postmortem(self):
        self.walk_to("G7 staging")
        inc = self.p.incident("syllabus-api", 1, "API down 2 hours", "eng-sre")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "eng-release", "go", "preview ok")
        self.p.postmortem(inc["id"], "eng-sre", "00-hq/postmortems/INC001.md")
        self.p.sign("I1", "eng-release", "go", "preview ok")
        self.assertEqual(self.p.data["items"]["I1"]["stage"], "G8 approval")

    def test_audit_trail_detects_edits_and_overdue(self):
        self.p.sign("I1", "rnd-gate", "go", "RICE 120")
        self.assertTrue(self.p.verify())
        lines = open(self.p.audit_path).read().splitlines()
        lines[0] = lines[0].replace("Sell the syllabus API", "Something else")
        open(self.p.audit_path, "w").write("\n".join(lines) + "\n")
        self.assertFalse(self.p.verify())
        late = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")  # a fixed day here passed on 30 Dec 2026
        self.assertEqual([i for i, _, _ in self.p.overdue(late)], ["I1"])

    def test_kill_and_recycle(self):
        self.p.sign("I1", "rnd-gate", "recycle", "needs a clearer buyer")
        self.assertEqual(self.p.data["items"]["I1"]["stage"], "G0 idea")
        self.p.sign("I1", "rnd-gate", "kill", "no demand found")
        with self.assertRaises(pipeline.GateError):
            self.p.sign("I1", "rnd-gate", "go", "again")


class Ideas(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "ideas.json")

    def test_scored_vs_needs_data_and_refusals(self):
        a, _ = ideas.propose({"title": "Sell a syllabus-diff API to coaching centres", "kind": "api", "reach": 200, "impact": 2,
                              "confidence": 0.8, "effort_weeks": 2, "sources": ["https://a.example/1", "https://b.example/2"]}, "rnd-idea-generator", self.path)
        b, _ = ideas.propose({"title": "A Telugu flashcard app for TET", "kind": "app", "reach": 5000, "impact": 3, "confidence": 1,
                              "effort_weeks": 1}, "rnd-idea-generator", self.path)
        self.assertEqual(a["status"], "scored")
        self.assertEqual(a["rice"], 160.0)
        self.assertEqual(b["status"], "needs data")  # big numbers, no source: never ranked above evidence
        self.assertEqual(ideas.ranked(ideas.load(self.path))[0]["id"], a["id"])
        dup, probs = ideas.propose({"title": "Sell a syllabus-diff API to coaching centres!", "reach": 1, "impact": 1}, "rnd-idea-generator", self.path)
        self.assertIsNone(dup)
        self.assertIn("duplicate", probs[0])
        bad, probs = ideas.propose({"title": "Leak idea with key " + FAKE_KEY, "reach": 1, "impact": 1}, "rnd-idea-generator", self.path)
        self.assertIsNone(bad)
        one_src, _ = ideas.propose({"title": "Gym BotBhai upsell bundle", "reach": 100, "impact": 1, "confidence": 1, "effort_weeks": 1,
                                    "sources": ["https://a.example/3"]}, "sales-closer", self.path)
        self.assertEqual(one_src["rice"], 50.0)  # confidence capped at 0.5 with one source

    def test_promote_opens_g0_and_generate_parses_model_json(self):
        ideas.propose({"title": "Sell a syllabus-diff API to coaching centres", "kind": "api", "reach": 200, "impact": 2, "confidence": 0.8,
                       "effort_weeks": 2, "sources": ["https://a.example/1", "https://b.example/2"]}, "rnd-idea-generator", self.path)
        p = pipeline.Pipeline(os.path.dirname(self.path))
        self.assertEqual(ideas.promote(3, p, self.path), ["IDEA0001"])
        self.assertEqual(p.data["items"]["IDEA0001"]["stage"], "G0 idea")
        reply = json.dumps([{"title": "Weekly exam-change alert email", "kind": "service", "reach": 300, "impact": 1, "confidence": 0.8,
                             "effort_weeks": 1, "sources": ["https://c.example/x", "https://d.example/y"]}, {"title": "x"}])
        post = lambda u, h, pay: {"choices": [{"message": {"content": "Here: " + reply}, "finish_reason": "stop"}], "usage": {}}
        added, refused = ideas.generate("content", ENV, post, "SGT kit sold 3", self.path)
        self.assertEqual(len(added), 1)
        self.assertEqual(len(refused), 1)


if __name__ == "__main__":
    unittest.main()
