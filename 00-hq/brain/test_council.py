#!/usr/bin/env python3
"""The council (council.py, Karpathy's llm-council method on free models), quick questions and the threaded service
loop (serve.py), 24 Dec 2026. Run: python3 test_council.py"""
import threading, unittest

from testkit import B, Fake, make
import council
import serve


def reply(text):
    return 200, {"choices": [{"message": {"content": text}, "finish_reason": "stop"}]}


class CouncilTests(unittest.TestCase):
    def setUp(self):
        self.env = {"GROQ_API_KEY": "g", "GEMINI_API_KEY": "m", "ZAI_API_KEY": "z", "OPENROUTER_API_KEY": "o"}

    def models(self, answer):
        b, _, _ = make(env=self.env, models_call=Fake([("POST", r".", answer)]))
        return b.models, b.cfg["council"]

    def test_four_families_answer_rank_and_a_chair_writes(self):
        seen = []

        def answer(body):
            seen.append(body["model"])
            text = body["messages"][-1]["content"]
            if "chair a council" in body["messages"][0]["content"]:
                return reply("Final: PR 296 is open [1].")
            if "one judge on a council" in body["messages"][0]["content"]:
                return reply("A is fine.\nRANKING:\n1. Answer B\n2. Answer A\n3. Answer C")
            return reply(f"Answer from {body['model']} about: {text[:20]}")
        models, cfg = self.models(answer)
        text, label, notes = council.convene(models, cfg, "records", "question?")
        self.assertEqual(text, "Final: PR 296 is open [1].")
        self.assertEqual(len(notes["members"]), 4)
        fams = {models.models[m]["family"] for m in notes["members"]}
        self.assertEqual(len(fams), 4)  # four model families (Karpathy: four)
        self.assertEqual(len(seen), 9)  # 4 answers + 4 rankings + 1 chairman
        self.assertIn("chair", label)
        best = notes["members"][1]  # every judge put Answer B first
        self.assertEqual(min(notes["ranks"], key=notes["ranks"].get), best)

    def test_one_member_free_is_no_council(self):
        def answer(body):
            return reply("only me") if body["model"] == "glm-4.7-flash" else (503, {"error": "busy"})
        models, cfg = self.models(answer)
        text, label, notes = council.convene(models, cfg, "records", "q")
        self.assertEqual(text, "only me")
        self.assertIn("only glm-zai answered", label)

    def test_a_busy_member_is_replaced(self):
        def answer(body):
            if body["model"] == "glm-4.7-flash":
                return 429, {"error": "busy"}
            if "chair a council" in body["messages"][0]["content"]:
                return reply("Final [1].")
            if "one judge on a council" in body["messages"][0]["content"]:
                return reply("RANKING:\n1. Answer A\n2. Answer B\n3. Answer C")
            return reply(f"from {body['model']}")
        models, cfg = self.models(answer)
        text, label, notes = council.convene(models, cfg, "records", "q")
        self.assertEqual(len(notes["answered"]), 4)  # the busy Z.ai seat goes to a ready family (Nemotron on OpenRouter)
        self.assertNotIn("glm-zai", notes["answered"])
        self.assertIn("4 of 4 answered", label)
        models.env.pop("OPENROUTER_API_KEY")
        models.state.d["llm"] = {"date": "x", "calls": {}, "cool": {}}
        text, label, notes = council.convene(models, cfg, "records", "q")
        self.assertIn("3 of 4 answered", label)  # fewer families ready: the reply says so, never hides it

    def test_ranking_parser(self):
        self.assertEqual(council.ranking("blah Answer A\nRANKING:\n1. Answer C\n2. Answer A", "ABC"), ["C", "A"])
        self.assertEqual(council.ranking("Answer B beats Answer A", "AB"), ["B", "A"])


class QuickTests(unittest.TestCase):
    def test_a_busy_model_gets_no_second_try_when_akhil_waits(self):
        calls = []

        def answer(body):
            calls.append(body["model"])
            return (503, {"error": "busy"}) if len(calls) == 1 else reply("fast")
        b, _, _ = make(env={"GEMINI_API_KEY": "m", "ZAI_API_KEY": "z"}, models_call=Fake([("POST", r".", answer)]))
        b.models.sleep = lambda s: self.fail("a quick question must not wait")
        text, _ = b.models.ask([{"role": "user", "content": "q"}], job="ask", quick=True, local=False)
        self.assertEqual(text, "fast")
        self.assertEqual(len(calls), 2)
        self.assertNotEqual(calls[0], calls[1])  # the busy one was not asked twice


class ServeTests(unittest.TestCase):
    def test_questions_are_read_while_the_jobs_run(self):
        b, _, _ = make()
        polls, ticked, release = [], threading.Event(), threading.Event()
        b.poll = lambda timeout=0: polls.append(1) or 0

        def slow_tick(force=False):  # a long plan: the chat must keep reading meanwhile
            ticked.set()
            release.wait(5)
        b.tick = slow_tick
        stop = threading.Event()
        worker = serve.serve(b, read_every=0.01, stop=stop, rounds=5)
        self.assertTrue(ticked.is_set())
        self.assertEqual(len(polls), 5)
        release.set()
        worker.join(5)

    def test_state_saves_from_two_threads(self):
        b, _, _ = make()
        b.st.d["big"] = {}

        def grow():
            for i in range(3000):
                b.st.d["big"][str(i)] = i
        t = threading.Thread(target=grow)
        t.start()
        for _ in range(20):
            b.st.save()
        t.join()
        b.st.save()
        self.assertEqual(len(B.State(b.st.dir).d["big"]), 3000)


if __name__ == "__main__":
    unittest.main(verbosity=1)
