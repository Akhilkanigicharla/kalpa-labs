"""A busy (5xx), slow or still-rate-limited model sits out the rest of an agents run (24 Dec 2026: in one day the agents
got 568 HTTP 503s and 175 timeouts, mostly Gemma on the Gemini API, because every task of a run asked the same busy model
again). Loaded by test_runner.py, so the agents CI runs it."""
import io, os, sys, unittest
sys.path.insert(0, os.path.dirname(__file__))
import runner as R


class RunSkip(unittest.TestCase):
    def setUp(self):
        R.USAGE.clear(); R.RUN_SKIP.clear()

    def tearDown(self):
        R.USAGE.clear(); R.RUN_SKIP.clear()

    def test_busy_or_slow_model_sits_out_the_rest_of_the_run(self):
        env, seen = {"GEMINI_API_KEY": "k", "GROQ_API_KEY": "k"}, []
        models = [("GEMINI_API_KEY", "u", "gemma"), ("GEMINI_API_KEY", "u", "slow"), ("GROQ_API_KEY", "u", "g")]

        def post(url, hdr, pay):
            seen.append(pay["model"])
            if pay["model"] == "gemma":
                raise R.urllib.error.HTTPError(url, 503, "busy", {}, io.BytesIO(b"high demand"))
            if pay["model"] == "slow":
                raise TimeoutError("The read operation timed out")
            return {"choices": [{"message": {"content": "ok"}}]}
        self.assertEqual(R.call(models, [], env, post), ("ok", "g"))
        self.assertEqual(R.call(models, [], env, post), ("ok", "g"))
        self.assertEqual(seen, ["gemma", "slow", "g", "g"])  # the second task goes straight to a model that answers

    def test_other_errors_do_not_bench_the_model(self):
        env, seen = {"GROQ_API_KEY": "k"}, []

        def post(url, hdr, pay):
            seen.append(1)
            raise R.urllib.error.HTTPError(url, 400, "bad", {}, io.BytesIO(b"bad request"))
        R.call([("GROQ_API_KEY", "u", "g")], [], env, post)
        R.call([("GROQ_API_KEY", "u", "g")], [], env, post)
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
