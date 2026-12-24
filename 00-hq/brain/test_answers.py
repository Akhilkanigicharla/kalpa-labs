#!/usr/bin/env python3
"""Answers rebuilt 23 Dec 2026 (Akhil: "it says I don't know and or zero"): meaning search (emb.py), hybrid search
fused by rank, the live company facts, question rewriting and the no-bare-"I don't know" rule. Run: python3 test_answers.py"""
import json, os, random, sqlite3, tempfile, unittest

from testkit import B, Fake, R, make
import emb


def toy_kb(path, rows, words):
    """A tiny knowledge base with made-up word vectors: words in the same group point the same way."""
    db = sqlite3.connect(path)
    db.execute("CREATE VIRTUAL TABLE kb USING fts5(title, body, src UNINDEXED, kind UNINDEXED, date UNINDEXED, tokenize='porter unicode61')")
    db.execute("CREATE TABLE meta (k TEXT PRIMARY KEY, v TEXT)")
    db.executemany("INSERT INTO kb (title, body, src, kind, date) VALUES (?,?,?,?,?)", rows)
    db.execute("CREATE TABLE tok (t TEXT PRIMARY KEY, s REAL, v BLOB)")
    db.execute("CREATE TABLE vec (rowid INTEGER PRIMARY KEY, s REAL, v BLOB)")
    rnd, axes = random.Random(7), {}
    for word, group in words.items():
        base = axes.setdefault(group, [rnd.gauss(0, 1) for _ in range(16)])
        db.execute("INSERT INTO tok VALUES (?,?,?)", (word, *emb.pack([x + rnd.gauss(0, 0.05) for x in base])))
    e = emb.Embedder(None, db)
    for rowid, text in db.execute("SELECT rowid, title || ' ' || body FROM kb").fetchall():
        v = e.embed(text)
        if v:
            db.execute("INSERT INTO vec VALUES (?,?,?)", (rowid, *emb.pack(v)))
    db.commit()
    db.close()


class EmbTests(unittest.TestCase):
    def test_wordpiece_and_split(self):
        vocab = {"tab", "life", "##boat", "price"}
        self.assertEqual(emb.basic_split("Tab-Lifeboat's PRICE?"), ["tab", "-", "lifeboat", "'", "s", "price", "?"])
        self.assertEqual(emb.wordpieces("lifeboat", vocab.__contains__), ["life", "##boat"])
        self.assertEqual(emb.wordpieces("zzz", vocab.__contains__), [None])

    def test_pack_round_trip(self):
        v = [0.5, -1.0, 0.25, 0.0]
        back = emb.unpack(*emb.pack(v))
        self.assertTrue(all(abs(a - b) < 0.01 for a, b in zip(v, back)))

    def test_meaning_finds_a_synonym(self):
        path = os.path.join(tempfile.mkdtemp(), "kb.sqlite")
        toy_kb(path, [("Sales so far", "received money from buyers", "00-hq/revenue.md", "doc", "2026-12-23"),
                      ("Gold bot", "trading demo backtest", "07-trading/x.md", "doc", "2026-12-23")],
               {"sales": "m", "received": "m", "money": "m", "buyers": "m", "revenue": "m", "so": "x", "far": "x", "from": "x",
                "gold": "g", "bot": "g", "trading": "g", "demo": "g", "backtest": "g"})
        e = emb.Embedder(path)
        self.assertTrue(e.ok())
        best = e.nearest("revenue", k=1)
        e.close()
        with sqlite3.connect(path) as db:
            src = db.execute("SELECT src FROM kb WHERE rowid = ?", (best[0][0],)).fetchone()[0]
        self.assertEqual(src, "00-hq/revenue.md")  # "revenue" is in no piece, but means what that piece says


class HybridTests(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "kb.sqlite")
        toy_kb(self.path, [
            ("PR 204 (open, not merged): SearchMyAIChats: Pro abroad is $9.99 once", "price change", "PR 204", "pr", "2026-12-23"),
            ("Research notes", "pro abroad pricing ideas pro abroad", "00-hq/research/x.md", "research", "2026-11-01"),
            ("Owner rules", "pages use a white theme", "00-hq/brain/knowledge/owner-rules.md", "owner", "2026-12-23")],
            {"white": "w", "theme": "w", "colour": "w", "pages": "p", "pro": "p"})
        self.kb = B.Knowledge(self.path)

    def test_named_pull_request_comes_first(self):
        hits = self.kb.search("what is PR 204 about?", k=2)
        self.assertEqual(hits[0]["src"], "PR 204")

    def test_meaning_and_preferred_kind(self):
        hits = self.kb.search("Which colour should we use?", k=1, prefer=["owner"])
        self.assertEqual(hits[0]["src"], "00-hq/brain/knowledge/owner-rules.md")

    def test_no_vectors_still_searches(self):
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TABLE vec")
        self.assertTrue(self.kb.search("white theme", k=1))


def reply(text):
    return 200, {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


class AnswerTests(unittest.TestCase):
    def brain(self, answer_text, table=()):
        path = os.path.join(tempfile.mkdtemp(), "kb.sqlite")
        toy_kb(path, [("Kits", "exam kit page closed until the kit email works", "03-kits/delivery.md", "doc", "2026-12-23")] * 1
               + [(f"Doc {i}", "filler", f"d{i}.md", "doc", "2026-12-01") for i in range(3)], {"kit": "k"})
        prompts = []
        def model(body):
            prompts.append(body["messages"])
            sysmsg = body["messages"][0]["content"]
            return reply('{"terms": ["sales", "kit page"]}' if "search words" in sysmsg else answer_text)
        files = {"money.json": {"date": "2026-12-23", "money": {"n7": 0, "n30": 0, "d30": {}},
                                "streams": [{"name": "Exam kits (₹199)", "page": "closed"}]},
                 "scorecard.json": {"days": [{"day": "2026-12-23", "members": {"ok": True, "channels": {"Kalpa Labs channel": 2}}}]},
                 "worlds.json": {"worlds": [{"name": "HQ", "live": "Website kalpalabs.dpdns.org"}]}}
        tbl = [("GET", rf"/repos/{R}/pulls\?state=open", (200, [{"number": 214, "title": "Gold research", "draft": True}])),
               ("GET", rf"/repos/{R}/pulls\?state=closed", (200, [{"number": 217, "title": "Brain v2", "merged_at": B.iso(B.now_utc())}]))]
        tbl += [("GET", rf"/contents/00-hq/status/{k}", (200, json.dumps(v))) for k, v in files.items()] + list(table)
        b, gh, tg = make(table=tbl, env={"GEMINI_API_KEY": "m", "BRAIN_KB": path}, models_call=Fake([("POST", r".", model)]))
        return b, gh, tg, prompts

    def test_company_now_reaches_the_model(self):
        b, _, _, prompts = self.brain("0 sales so far [live].")
        b.answer("How much money have we made?")
        user = prompts[-1][1]["content"]
        for fact in ("PR 214 (draft): Gold research", "PR 217: Brain v2", "Exam kits (₹199)", "closed",
                     "Kalpa Labs channel", "kalpalabs.dpdns.org"):
            self.assertIn(fact, user)
        self.assertIn("A zero is a real answer", prompts[-1][0]["content"])

    def test_same_question_within_an_hour_reuses_the_answer(self):  # 24 Dec 2026: "Stay fully free"
        b, _, _, prompts = self.brain("0 sales so far [live].")
        first = b.answer("How much money have we made?")
        n = len(prompts)
        again = b.answer("how much money  have we made")
        self.assertEqual(len(prompts), n)  # no new model call
        self.assertTrue(again.startswith(first) and "answer reused" in again)
        b.st.d["asks_log"][-1]["at"] = "2000-01-01T00:00:00"
        b.answer("How much money have we made?")
        self.assertGreater(len(prompts), n)  # an old answer is not reused

    def test_rewrite_words_search_too(self):
        b, _, _, prompts = self.brain("ok")
        _, user, hits = b.context("why is nobody paying us?")  # no topic word: a small model rewrites it
        self.assertIn("03-kits/delivery.md", [h["src"] for h in hits])  # found by the rewritten "kit page"
        n = len(prompts)
        b.context("why no money?")  # a topic word is enough: no model call spent on the rewrite
        self.assertEqual(len(prompts), n)

    def test_bare_dont_know_shows_what_was_checked(self):
        b, _, tg, _ = self.brain("I don't know.")
        out = b.answer("What is our best seller?")
        self.assertIn("I checked:", out)
        self.assertIn("pull requests", out)

    def test_no_model_still_answers_from_the_records(self):
        b, _, _, _ = self.brain("unused")
        b.models.call = Fake([("POST", r".", (429, {"error": {"message": "limit: 20 per day"}}))])
        out = b.answer("Is PR 214 merged?")
        self.assertIn("straight from the records", out)
        self.assertIn("PR 214 (draft): Gold research", out)
        out = b.answer("How many sales this month?")
        self.assertIn("Exam kits (₹199)", out)

    def test_local_model_gets_a_short_prompt_when_hosted_models_are_out(self):
        b, _, _, _ = self.brain("x")
        b.env["KL_LOCAL_URL"] = "http://127.0.0.1:8088"
        b.models.env["KL_LOCAL_URL"] = "http://127.0.0.1:8088"
        sent = []
        def call(body):
            sent.append(body)
            if body["model"] != "local":
                return 429, {"error": {"message": "limit: 20 per day"}}
            return reply("0 sales so far [live].\nThe kits page is closed.")
        b.models.call = Fake([("POST", r".", call)])
        out = b.answer("How much money have we made?")
        local = [x for x in sent if x["model"] == "local"]
        self.assertEqual(len(local), 1)
        self.assertLess(len(local[0]["messages"][1]["content"]), 8000)
        self.assertIn("0 sales so far", out)
        self.assertIn("(local)", out)

    def test_long_answer_is_kept_not_dropped(self):
        long = "0 sales so far [live].\nKits page is closed.\nPayPal waits on a bank check.\nhalf a li"
        b, _, _, _ = self.brain("x")
        b.models.call = Fake([("POST", r".", (200, {"choices": [{"message": {"content": long}, "finish_reason": "length"}]}))])
        out = b.answer("How much money have we made?")
        self.assertIn("PayPal waits on a bank check.\n(cut short)", out)
        self.assertNotIn("half a li", out)

    def test_company_now_is_cached_and_survives_errors(self):
        b, gh, _, _ = self.brain("x", table=[])
        b.company_now()
        n = len(gh.calls)
        b.company_now()
        self.assertEqual(len(gh.calls), n)  # read once per 10 minutes, not per question
        b2, _, _, _ = self.brain("x")
        b2.gh.pulls = lambda: (_ for _ in ()).throw(RuntimeError("down"))
        self.assertIn("could not read", json.dumps(b2.company_now()))

    def test_questions_are_kept_off_the_journal(self):
        b, _, _, _ = self.brain("0 [live]")
        b.answer("How much money did my private client pay?")
        with open(os.path.join(b.st.dir, "actions.jsonl")) as f:
            self.assertNotIn("private client", f.read())
        self.assertEqual(b.st.d["asks_log"][-1]["q"], "How much money did my private client pay?")


class CheckTests(unittest.TestCase):
    def test_window_finds_the_number_deep_in_a_note(self):
        import answers
        body = "intro " * 400 + "The advisory desk rule made $10,775 against $9,498." + " tail" * 50
        self.assertIn("10,775", answers.window(body, ["advisory", "desk"], 300))

    def test_fact_check_flags_numbers_it_was_not_given(self):
        import answers
        ctx = "v1.9 made $9,498; the desk rule made $10,775; PR 214 is a draft"
        self.assertEqual(answers.unsupported("The desk rule made $10,775 (PR 214).", ctx, "q"), [])
        self.assertEqual(answers.unsupported("It made $12,400 last year.", ctx, "q"), ["$12,400"])

    def test_basics_reach_the_model_and_odd_numbers_are_flagged(self):
        path = os.path.join(tempfile.mkdtemp(), "kb.sqlite")
        toy_kb(path, [("Company basics", "Website: kalpalabs.dpdns.org", "00-hq/brain/knowledge/company-basics.md", "owner", "2026-12-23")]
               + [(f"Doc {i}", "filler words", f"d{i}.md", "doc", "2026-12-01") for i in range(3)], {"site": "s"})
        seen = []
        def model(body):
            seen.append(body["messages"][1]["content"])
            return reply("Our site is kalpalabs.dpdns.org and it had 4,321 visits.")
        b, _, _ = make(env={"GEMINI_API_KEY": "m", "BRAIN_KB": path}, models_call=Fake([("POST", r".", model)]))
        b.company_now = lambda max_age_min=10: {}
        out = b.answer("What is our website address?")
        self.assertIn("kalpalabs.dpdns.org", seen[-1])
        self.assertIn("could not find 4,321", out)


class EvalSetTests(unittest.TestCase):
    def test_question_set(self):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_questions.json")) as f:
            qs = json.load(f)["questions"]
        self.assertGreaterEqual(len(qs), 50)
        self.assertEqual(len({q["id"] for q in qs}), len(qs))
        self.assertTrue(all(q["expect"] and all(g for g in q["expect"]) for q in qs))


if __name__ == "__main__":
    unittest.main()
