"""The video worker's model use: written to the shared usage file, and capped per order (service/usage_log.py).
Run: python3 08-microapps/map-story/tests/test_usage_log.py"""
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_service import BRIEF, ENV, NOW, QUIET, FakeBlobs, fake_render, worker  # noqa: E402
import usage_log  # noqa: E402

SHORT = {"title": "x", "scenes": [{"duration": 3, "view": "India", "subtitle": "Too short."}]}   # always sent back: under 20 s


class GroqEmptyDay:
    """Groq answers 429 (its day is spent); Cloudflare writes a story the code checks always send back."""
    def __init__(self):
        self.calls, self.sent = [], []

    def __call__(self, url, headers, payload):
        if "api.telegram.org" in url:
            self.sent.append(payload["text"])
            return {"ok": True}
        self.calls.append((url.split("/")[2], payload["model"]))
        if "groq" in url:
            raise urllib.error.HTTPError(url, 429, "Rate limit reached: tokens per day (TPD)", {}, io.BytesIO(b"per day"))
        return {"choices": [{"message": {"content": json.dumps(SHORT)}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 4000, "completion_tokens": 1500, "neurons": 230.0}}


class OrderCap(unittest.TestCase):
    def setUp(self):
        self.sleep, worker.time.sleep = worker.time.sleep, lambda s: None

    def tearDown(self):
        worker.time.sleep = self.sleep

    def test_an_order_that_fails_three_times_on_a_groq_empty_day_stays_inside_its_part(self):
        b = FakeBlobs({"order:pay_GROQ00": {"brief": BRIEF, "state": "queued", "at": 1, "revisions": 0}})
        models = GroqEmptyDay()
        meter = usage_log.Meter(models, os.path.join(tempfile.mkdtemp(), "usage", "mapstory.json"))
        world, states = worker.World(), []
        for _ in range(worker.MAX_ATTEMPTS):
            (key, order, etag), = worker.queue(b) or [(None, None, None)]
            if key is None:
                break
            states.append(worker.process(key, order, etag, b, ENV, world, meter, now=NOW, log=QUIET, render_fn=fake_render))
        self.assertEqual(states[-1], "needs_help")
        o, _ = b.get("order:pay_GROQ00")
        calls, neurons = o["use"]["CLOUDFLARE_API_TOKEN"]
        cap_calls, cap_neurons = usage_log.PER_ORDER["CLOUDFLARE_API_TOKEN"]
        self.assertLessEqual(calls, cap_calls)
        self.assertLessEqual(neurons, cap_neurons)          # never more than the room kept for one order
        cf = [m for h, m in models.calls if "cloudflare" in h]
        self.assertEqual(len(cf), calls)                   # every Cloudflare answer was counted
        self.assertIn("OverBudget", o["last_error"])       # the third try found the order's part used up
        self.assertTrue(models.sent)                       # and a person was told
        meter.save()
        with open(meter.path) as fh:
            day = json.load(fh)
        self.assertEqual(sum(n for k, n in day["calls"].items() if k.startswith("CLOUDFLARE")), calls)
        self.assertTrue(any(k.startswith("GROQ_API_KEY|") and k.endswith("|429") for k in day["refused"]))
        self.assertFalse([k for k in day["calls"] if k.startswith("GROQ")])   # refused calls are not counted as spent

    def test_the_file_adds_up_over_runs_and_starts_again_on_a_new_day(self):
        path = os.path.join(tempfile.mkdtemp(), "mapstory.json")
        ok = lambda u, h, p: {"choices": [{"message": {"content": "x"}}], "usage": {"prompt_tokens": 100, "completion_tokens": 50}}  # noqa: E731
        for _ in range(2):
            m = usage_log.Meter(ok, path)
            m("https://api.groq.com/openai/v1/chat/completions", {}, {"model": "openai/gpt-oss-120b"})
            m.save()
        with open(path) as fh:
            d = json.load(fh)
        self.assertEqual(d["calls"]["GROQ_API_KEY|openai/gpt-oss-120b"], 2)
        self.assertEqual(d["tokens"]["GROQ_API_KEY|openai/gpt-oss-120b"], [200, 100, 0])
        d["date"] = "2000-01-01"
        with open(path, "w") as fh:
            json.dump(d, fh)
        m = usage_log.Meter(ok, path)
        m("https://api.groq.com/openai/v1/chat/completions", {}, {"model": "openai/gpt-oss-120b"})
        m.save()
        with open(path) as fh:
            self.assertEqual(json.load(fh)["calls"]["GROQ_API_KEY|openai/gpt-oss-120b"], 1)

    def test_the_agents_read_the_file_like_their_own(self):
        sys.path.insert(0, os.path.join(usage_log.ROOT, "00-hq", "agents"))
        import runner  # noqa: E402
        d = tempfile.mkdtemp()
        m = usage_log.Meter(lambda u, h, p: {"choices": [{}], "usage": {"prompt_tokens": 1000, "completion_tokens": 500}},
                            os.path.join(d, "mapstory.json"))
        m("https://api.groq.com/openai/v1/chat/completions", {}, {"model": "qwen/qwen3.8-27b"})
        m.save()
        tot = runner.day_totals(d)
        self.assertEqual(tot["GROQ_API_KEY|qwen/qwen3.8-27b"], 1)
        self.assertEqual(tot["tok|GROQ_API_KEY|qwen/qwen3.8-27b"], 1500)

    def test_no_file_without_its_setting(self):
        m = usage_log.Meter(lambda u, h, p: {"choices": [{}]}, None)
        m("https://api.groq.com/x", {}, {"model": "m"})
        self.assertFalse(m.save())

    def test_other_calls_pass_untouched(self):
        m = usage_log.Meter(lambda u, h, p: {"ok": True}, None)
        m.order({"CLOUDFLARE_API_TOKEN": [99, 99_999]})
        self.assertEqual(m("https://api.telegram.org/bot/sendMessage", {}, {"text": "hi"}), {"ok": True})
        with self.assertRaises(usage_log.OverBudget):
            m("https://api.cloudflare.com/client/v4/accounts/a/ai/v1/chat/completions", {}, {"model": "@cf/openai/gpt-oss-20b"})


if __name__ == "__main__":
    unittest.main(verbosity=1)
