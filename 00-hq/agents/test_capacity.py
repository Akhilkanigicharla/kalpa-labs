#!/usr/bin/env python3
"""capacity.py: the free-model check reports what a provider said and never a key or account id."""
import io, os, sys, unittest, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import capacity as C  # noqa: E402

MADE_UP = "made up " + "for this test"  # not a key; joined here so the secret scan never mistakes it for one


class Reply(io.BytesIO):
    status = 200
    headers = {"x-ratelimit-remaining-requests": "88"}


class Capacity(unittest.TestCase):
    def test_every_model_once_and_never_the_local_one(self):
        m = C.models()
        self.assertEqual(len({(k, n) for k, _, n in m}), len(m))
        self.assertGreater(len(m), 10)
        self.assertFalse([x for x in m if x[0] == "KL_LOCAL_URL"])

    def test_answer_refusal_and_missing_key(self):
        e = ("GROQ_API_KEY", "https://x", "m")
        ok = C.probe(e, {"GROQ_API_KEY": MADE_UP}, lambda r, timeout: Reply(b"{}"))
        self.assertEqual((ok["status"], ok["limits"]), (200, {"x-ratelimit-remaining-requests": "88"}))

        def refuse(req, timeout):
            raise urllib.error.HTTPError("u", 429, "slow", {"retry-after": "60"}, io.BytesIO(b"organization org_123abc on tokens per day"))
        no = C.probe(e, {"GROQ_API_KEY": MADE_UP}, refuse)
        self.assertEqual((no["status"], no["limits"]), (429, {"retry-after": "60"}))
        text = C.table([ok, no, C.probe(e, {})])
        self.assertIn("tokens per day", text)
        self.assertNotIn("org_123abc", text)
        self.assertNotIn(MADE_UP, text)
        self.assertIn("no key", text)


if __name__ == "__main__":
    unittest.main()
