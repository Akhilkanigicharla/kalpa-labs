"""Tests for the review loop (A620). No network, no model. Run: python3 00-hq/crew/test_review.py"""
import contextlib, copy, io, json, os, subprocess, sys, tempfile, unittest, unittest.mock, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import review, standin  # noqa: E402

FILES = {"a/pay.py": "def pay(x):\n    return x * 2  # always doubles\n", "b/note.py": "print('hello world')\n"}
JOB = {"id": "A1", "title": "Pay", "words": ["make it pay twice"], "built": "a pay function", "commit": "x", "files": list(FILES), "tested": ["test_pay"], "rounds": []}
GOOD = {"severity": "High", "kind": "Bug", "file": "a/pay.py", "quote": "2|     return x * 2  # always doubles", "problem": "p", "proof": "q", "fix": "f"}


class Loop(unittest.TestCase):
    def job(self):
        return copy.deepcopy(JOB)

    def test_the_pack_carries_his_words_and_every_line(self):
        text = review.pack(self.job(), 0, FILES)[0]
        for want in ("> make it pay twice", "2|     return x * 2", "### b/note.py", "round 1 of at most 3"):
            self.assertIn(want, text)

    def test_a_small_model_gets_parts_and_no_line_is_lost(self):
        files = {"big.py": "\n".join(f"line number {i}" for i in range(400))}
        parts = review.pack(self.job(), 1500, files)
        self.assertGreater(len(parts), 3)
        for i in range(400):
            self.assertEqual(sum(f"\n{i + 1}| line number {i}\n" in p for p in parts), 1, i)
        self.assertTrue(all("> make it pay twice" in p for p in parts))

    def test_a_few_lines_of_a_big_file_keep_their_numbers(self):
        job = self.job()
        with unittest.mock.patch.object(review, "git", lambda *a: "one\ntwo\nthree sheep\nfour"):
            job["files"] = ["x/big.py:2-3"]
            self.assertIn("2| two\n3| three sheep\n```", review.pack(job)[0])
            row = review.accept(job, {"findings": [{**GOOD, "file": "x/big.py", "quote": "three sheep"}]}, "r")[0]
        self.assertTrue(row["proven"])

    def test_answers_are_read_from_messy_text(self):
        body = json.dumps({"findings": [GOOD]})
        for text in (body, f"```json\n{body}\n```", f"Here {{it}} is:\n{body}\nDone", f"<think>{{}}</think>{body}", "if (x) { y } " * 50 + body):
            self.assertEqual(len(review.parse(text)["findings"]), 1)
        for text in ("", None, "no json", '{"findings": "none"}', "{broken"):
            self.assertIsNone(review.parse(text))

    def test_a_finding_without_a_real_quote_is_not_proven(self):
        job = self.job()
        bad = [{**GOOD, "quote": "return x * 3"}, {**GOOD, "file": "b/note.py"}, {**GOOD, "quote": "x"}, "nonsense"]
        rows = review.accept(job, {"findings": [GOOD] + bad}, "stand-in", FILES)
        self.assertEqual([r["proven"] for r in rows], [True, False, False, False])
        self.assertEqual((rows[0]["severity"], rows[0]["kind"]), ("high", "bug"))

    def test_report_waits_for_answers_tests_and_a_second_look(self):
        job = self.job()
        self.assertEqual(review.blockers(job), ["nobody has reviewed this yet"])
        row = review.accept(job, {"findings": [GOOD]}, "stand-in", FILES)[0]
        self.assertIn("no answer", review.blockers(job)[0])
        row["answer"] = "fixed"
        self.assertIn("names no test", review.blockers(job)[0])
        row.update(test="test_pay fails before, passes after", note="now adds")
        self.assertIn("send it round again", review.blockers(job)[0])
        self.assertIn("Builder's answer: fixed. now adds", review.pack(job, 0, FILES)[0])
        review.accept(job, {"findings": []}, "stand-in", FILES)
        self.assertEqual(review.blockers(job), [])
        self.assertIn("1 fixed, 0 refused", review.report(job))
        row.update(answer="refused", note="")
        self.assertIn("gives no reason", review.blockers(job)[0])

    def test_three_rounds_and_no_more(self):
        job = self.job()
        for _ in range(3):
            review.accept(job, {"findings": []}, "r", FILES)
        with self.assertRaises(SystemExit):
            review.accept(job, {"findings": []}, "r", FILES)

    def test_secrets_and_addresses_stop_a_pack(self):
        for text in ("k = 'gsk_" + "a" * 30 + "'", "-----BEGIN RSA PRIVATE" + " KEY-----", "mail ravi@shop.in"):
            self.assertTrue(review.sensitive(text), text)
        self.assertEqual(review.sensitive("x@example.test and 1+me@users.noreply.github.com and info@fake.in", ["fake.in"]), [])
        self.assertTrue(review.sensitive("info@fake.in.com", ["fake.in"]))

    def test_money_ranks_above_docs(self):
        r = review.risk
        self.assertGreater(r(["00-hq/site/pay/core.mjs"]), r(["00-hq/sales/desk/desk.py"]))
        self.assertGreater(r(["00-hq/sales/desk/desk.py"]), r(["05-deals/site/src/x.ts"]))
        self.assertEqual(r(["docs/payments.md", "x/test_pay.py"]), 0)

    def test_the_stand_in_moves_on_and_never_keeps_half_a_review(self):
        def call(entry, messages, env):
            model = entry[2]
            if model == "dead":
                return None
            if model == "half" and "part 2" in messages[1]["content"]:
                return "sorry"
            return json.dumps({"findings": [GOOD], "verdict": "fix first"})
        files = {"a/pay.py": FILES["a/pay.py"] * 60}
        out = standin.run(self.job(), "orders", call, [("K", "u", "dead", 0), ("K", "u", "half", 900), ("K", "u", "one", 0), ("K", "u", "two", 0), ("K", "u", "three", 0)], 2, files)
        self.assertEqual([a["model"] for a in out["answers"]], ["one", "two"])
        self.assertEqual([t["answered"] for t in out["tried"]], [False, False, True, True])

    def test_busy_is_worth_waiting_for_and_a_used_up_day_is_not(self):
        def answers(*codes):
            left = list(codes)

            def once(entry, messages, env):
                code, why = left.pop(0) if left else (200, "")
                if code != 200:
                    raise urllib.error.HTTPError("u", code, "x", {}, io.BytesIO(why.encode()))
                return "ok"
            waits = []
            with contextlib.redirect_stderr(io.StringIO()):
                return standin.call(("K", "u", "m", 0), [], {"K": "1"}, once, waits.append), len(waits)
        self.assertEqual(answers((503, "busy"), (429, "slow down")), ("ok", 2))
        self.assertEqual(answers((429, "free-models-per-day")), (None, 0))
        self.assertEqual(answers(*[(503, "")] * 9), (None, 5))
        self.assertIsNone(standin.call(("K", "u", "m", 0), [], {}, None))
        self.assertTrue(all(e[1] in standin.ROOM for e in standin.CHAIN + [standin.LOCAL]))

    def test_only_the_asking_session_can_read_the_answer(self):
        with tempfile.TemporaryDirectory() as d:
            key, cert = os.path.join(d, "k.pem"), os.path.join(d, "c.pem")
            subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "2", "-subj", "/CN=t"], check=True, capture_output=True)
            box = standin.encrypt('{"hole": "secret"}', cert)
            self.assertNotIn("hole", box)
            back = subprocess.run(["openssl", "cms", "-decrypt", "-inform", "PEM", "-inkey", key], input=box.encode(), capture_output=True, check=True).stdout
            self.assertEqual(back.decode(), '{"hole": "secret"}')


if __name__ == "__main__":
    unittest.main()
