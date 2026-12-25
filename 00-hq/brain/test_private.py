"""Nothing private reaches the public open-work list or the company record's text (25 Dec 2026). Run: python3 test_private.py
The private samples are built from pieces so no scanner reads them as real ones."""
import json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "crew"))
import private as P  # noqa: E402
import record  # noqa: E402
import open_work as W  # noqa: E402
from test_record import NOW, brain  # noqa: E402

PRIVATE = {"a key": "key gsk_" + "a" * 30,
           "a password, code or key": "pass" + "word: hunter2",
           "an e-mail address": "mail " + "someone" + "@" + "shop.in",
           "a phone number": "call +91 98" + "765 43210",
           "an account number": "a/c no " + "1234" + "56789012",
           "a bank code": "IFSC " + "HDFC" + "0001234",
           "an ID number": "PAN " + "ABCDE" + "1234F",
           "a street address": "lives at 12 MG " + "Road",
           "a card number": "card 4111 " + "1111 1111 1111"}
PUBLIC = ("run 51748632132 failed on 2026-12-25", "PR 349 merged as 4e70bb6", "43 jobs, 18 late, 952 MB free",
          "llama.cpp v1.2.0 build", "Akhil said Yes to merge PR 349", "the account page shows 3 open items")


class Private(unittest.TestCase):
    def test_each_kind_is_found_and_masked(self):
        for kind, text in PRIVATE.items():
            self.assertIn(kind, P.found(text), text)
            self.assertNotIn(text.split()[-1], P.mask(text), text)

    def test_run_ids_dates_and_counts_pass(self):
        for text in PUBLIC:
            self.assertEqual(P.found(text), [], text)
            self.assertEqual(P.mask(text), text)

    def test_the_open_work_list_refuses_every_kind(self):
        ok = {"id": "j1", "title": "a job", "next": ["one step"], "waits": "claude", "status": "open"}
        self.assertEqual(W.problems(ok, W.HERE), [])
        for text in PRIVATE.values():
            self.assertTrue([p for p in W.problems({**ok, "next": [text]}, W.HERE) if "public" in p], text)
            self.assertTrue([p for p in W.problems({**ok, "title": text}, W.HERE) if "public" in p], text)

    def test_the_record_writes_none_of_them(self):
        b, gh = brain()
        b.st.dir = tempfile.mkdtemp()
        files = {f"p{i}.json": {"title": f"job {i}: {t}", "waits": "akhil", "status": "open", "next": [t], "touched": "2026-12-25T07:00:00Z"}
                 for i, t in enumerate(PRIVATE.values())}
        gh.table[2] = ("GET", r"/contents\?ref=open-work", (200, [{"name": n, "sha": n} for n in files]))
        gh.table[3] = ("GET", r"/contents/[\w.-]+\?ref=open-work",
                       lambda _: (200, json.dumps(files[gh.calls[-1][1].rsplit("/", 1)[1].split("?")[0]])))
        with mock.patch.object(record, "now_utc", lambda: NOW):
            got = record.collect(b, NOW)
            shown = "\n".join(record.recent(b, 48, now=NOW))
        self.assertEqual(got["waiting on Akhil"], len(PRIVATE))  # every job that waits for him is recorded
        written = open(record.path(b, "2026-12-25"), encoding="utf-8").read()
        for text in PRIVATE.values():
            secret = text.split()[-1]
            self.assertNotIn(secret, written, text)
            self.assertNotIn(secret, shown, text)
        self.assertIn("waits for Akhil: job 0", written)
        self.assertIn("step on job 0", written)  # each save is a step


if __name__ == "__main__":
    unittest.main()
