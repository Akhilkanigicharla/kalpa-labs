#!/usr/bin/env python3
"""Tests for answers.py and doc_notes.py with a real git inbox, no network and no model. Run: python3 00-hq/crew/test_answers.py"""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import answers as A  # noqa: E402
import bridge as B  # noqa: E402
import doc_notes as N  # noqa: E402
import open_work as W  # noqa: E402
from test_bridge import BridgeTests  # noqa: E402

GOOD = "Result: works. Ran: python3 test_x.py, 12 of 12 pass.\nWorst fault: none found"
BAD = "Result: fails. Worst fault: 00-hq/site/restore-box.js:57 swallows the error."
DOC = f"""2026-12-31T19:08Z claude to antigravity (reply, thread read-420). Please read again.
It stays in its own conversation.2027-01-01T03:36Z | antigravity to claude | thread: read-420

{GOOD}


2027-01-01T11:36Z | antigravity to claude | thread: gold-fourteen

Summary: every row gave 41 dollars.
"""


class Loop(BridgeTests):
    def ask(self, no=420, sha="78bcc6522", sender="brain"):
        m, bad = B.send(self.a, sender, "antigravity", "ask", f"Read pull request {no} at commit {sha}.", thread=f"read-{no}", pr=no, commit=sha)
        self.assertEqual(bad, [])
        return m

    def answer(self, ask, body, **kw):
        m, bad = B.send(self.b, "antigravity", ask["from"], "reply", body, thread=ask["thread"], reply_to=ask["id"], pr=ask["pr"], commit=ask["commit"], **kw)
        self.assertEqual(bad, [])
        return m

    def go(self, paused=False):
        return A.run(self.a, B, W, B.now(), paused)

    def test_works_gets_a_receipt_and_is_collected_once(self):
        m = self.answer(self.ask(), GOOD)
        self.assertEqual(self.go(paused=True), [])
        self.assertEqual(self.go(), ["read-420: works, it names what it ran"])
        self.assertEqual(self.go(), [])
        self.assertEqual([x["acked_by"] for x in B.everything(self.a) if x["id"] == m["id"]], [["brain"]])
        self.assertEqual(W.items(self.a), [])

    def test_a_fault_becomes_a_job_for_claude(self):
        self.answer(self.ask(), BAD)
        self.assertEqual(len(self.go()), 2)
        job, = W.items(self.a)
        self.assertEqual((job["waits"], job["status"]), ("claude", "open"))
        self.assertIn("read-420", job["next"][0])

    def test_an_opinion_is_no_check_and_is_asked_for_once_more_only_once(self):
        first = self.ask()
        self.answer(first, "Result: works. The code looks clean and professional.")
        self.assertIn("asked once more", self.go()[-1])
        again = [m for m in B.everything(self.a) if m["kind"] == "ask"][-1]
        self.assertEqual((again["commit"], again["from"]), (first["commit"], "brain"))
        self.answer(again, "Result: works. Trust me.")
        self.assertEqual(self.go(), ["read-420: unknown, it says works but names no run"])

    def test_what_each_wording_is_worth(self):
        for body, want in ((GOOD, "works"), (BAD, "fails"), ("**Result:** Fails. I ran node test.mjs and 2 tests fail.", "fails"), ("Result: fails. It feels slow.", "unknown"),
                           ("Result: couldn't check. Local data is absent.", "unknown"), ("Result: works. No tests were run, python3 x.py would pass.", "unknown"),
                           ("All good!", "unknown"), ("I read it. Worst fault: 00-hq/site/restore-box.js line 57. It reloads.", "fails"),
                           ("Result: works. Ran: node a.test.mjs, 7 pass.\nCouldn't check: a real phone.", "works"), ("Worst fault: none found, see a.js:3", "unknown"), ("Works.\nRan: node a.test.mjs, 7 pass", "works"), ("It works well for most people and I ran out of time", "unknown")):
            self.assertEqual(A.worth(body)[0], want, body)

    def test_the_doc_is_filed_once_and_gold_only_as_a_pointer(self):
        ask = self.ask(sender="claude")
        late = DOC.replace("2027-01-01T03:36Z", f"{B.now() + dt.timedelta(minutes=1):%Y-%m-%dT%H:%MZ}")
        did = N.file_all(self.a, B, late)
        self.assertEqual(sorted(x.split(": ")[-1] for x in did), ["filed", "filed as a pointer"])
        self.assertEqual(N.file_all(self.a, B, late), [])
        msgs = [m for m in B.everything(self.b) if m["from"] == "antigravity"]
        read = next(m for m in msgs if m["thread"] == "read-420")
        gold = next(m for m in msgs if m["thread"] == "gold-fourteen")
        self.assertEqual((read["reply_to"], read["pr"], read["commit"], read["to"]), (ask["id"], 420, "78bcc6522", "claude"))
        self.assertNotIn("41", gold["body"])
        self.assertEqual(self.go(), ["read-420: works, it names what it ran"])   # gold is no read, so nothing is judged

    def test_a_long_note_is_cut_and_read_as_one(self):
        ask = self.ask()
        body = "\n".join(["Result: fails."] + [f"Line {i} says something about the change." for i in range(90)] + ["Worst fault: a/b.js:57"])
        text = f"{B.now() + dt.timedelta(minutes=1):%Y-%m-%dT%H:%MZ} | antigravity to claude | thread: {ask['thread']}\n\n{body}\n"
        self.assertGreater(len(N.file_all(self.a, B, text)), 1)
        self.assertEqual(N.file_all(self.a, B, text), [])
        self.assertEqual(len([x for x in self.go() if "fails" in x]), 1)
        self.assertEqual(len(W.items(self.a)), 1)
        self.assertEqual(len([e for e in A.entries(B.everything(self.a), B.now()) if e["who"]["kind"] == "antigravity"]), 1)

    def test_a_note_with_something_private_stays_in_the_doc(self):
        did = N.file_all(self.a, B, "2027-01-01T03:36Z | antigravity to claude | thread: read-7\n\nWrite to someone@mail-host.net about it.\n")
        self.assertEqual(did, ["read-7 2027-01-01T03:36Z: filed as a pointer"])
        self.assertNotIn("mail-host", str(B.everything(self.a)))

    def test_entries_have_the_records_own_form_and_silence_is_no_pass(self):
        a = self.ask()
        self.answer(a, BAD)
        self.ask(no=431, sha="665ac5c9e")
        fresh = A.entries(B.everything(self.a), B.now())
        self.assertEqual([(e["result"], e["where"]) for e in fresh], [("fails", ["PR420"])])
        late = A.entries(B.everything(self.a), B.now() + dt.timedelta(days=4))
        self.assertEqual([(e["result"], e["who"]["kind"]) for e in late], [("fails", "antigravity"), ("unknown", "brain")])
        for e in late:
            self.assertRegex(e["id"], r"^\d{8}T\d{6}Z-[a-z0-9-]{1,110}$")
            self.assertTrue(all(e[k] for k in ("id", "at", "who", "asked", "changed", "where", "proof", "result", "known")))
            self.assertEqual(e["checked_by"], "")


if __name__ == "__main__":
    s = unittest.TestSuite(Loop(m) for m in vars(Loop) if m.startswith("test_"))
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
