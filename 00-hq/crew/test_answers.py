#!/usr/bin/env python3
"""Tests for answers.py and doc_notes.py with a real git inbox, no network and no model. Run: python3 00-hq/crew/test_answers.py"""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import answers as A  # noqa: E402
import bridge as B  # noqa: E402
import doc_notes as N  # noqa: E402
import open_work as W  # noqa: E402
from test_bridge import BridgeTests  # noqa: E402

OLD = "Result: works. Ran: python3 test_x.py, 12 of 12 pass.\nWorst fault: none found"
GOOD = OLD + "\nTried: an empty order, the same order twice, the shop's server down.\nImprove: none, because every case I tried already has its own test"
IDEA = GOOD.split("\nImprove")[0] + "\nImprove: say which order was found, in a.js:12; a test that reads the sentence shows it."
LINE_ONLY = "Result: fails. Worst fault: 00-hq/site/restore-box.js:57 swallows the error."
BAD = LINE_ONLY + "\nRan: node restore-box.test.mjs, 1 test fails."
DOC = f"""2026-12-31T19:08Z claude to antigravity (reply, thread read-420). Please read again.
It stays in its own conversation.2027-01-01T03:36Z | antigravity to claude | thread: read-420

{GOOD}


2027-01-01T11:36Z | antigravity to claude | thread: gold-fourteen

Summary: every row gave 41 dollars.
"""


A.SINCE = dt.datetime(2027, 1, 1, 13, 0, tzinfo=dt.timezone.utc)   # so these tests mean the same at any hour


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
        self.assertEqual(self.go(), ["read-420: works, it names what it ran, what it attacked and what would be better"])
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
            self.assertEqual(A.worth(body, both=False)[0], want, body)
        for body, want in ((GOOD, "works"), (IDEA, "works"), (OLD, "unknown"), (BAD, "fails"), (LINE_ONLY, "partial"), (GOOD.replace("Tried: an", "Tried: nothing, an"), "unknown"),
                           (GOOD.split("\nImprove")[0] + "\nImprove: none", "unknown"), ("Result: works. I agree with all of it.", "unknown"), ("Result: couldn't check.", "unknown")):
            self.assertEqual(A.worth(body)[0], want, body)
        self.assertEqual([A.gives(x) for x in (IDEA, GOOD, OLD)], [True, False, False])

    def test_every_ask_names_the_five_lines_the_measure_looks_for(self):
        here = os.path.dirname(os.path.abspath(__file__))
        with open(os.path.join(here, "..", "antigravity", "agy_read.py"), encoding="utf-8") as f:
            server = f.read()
        for label in ("Result:", "Tried:", "Ran:", "Worst fault:", "Improve:"):
            self.assertIn(label, A.FORM)
            self.assertIn(label, server)

    def test_an_improvement_goes_to_the_owner_also_when_the_work_holds(self):
        self.answer(self.ask(), IDEA)
        self.assertEqual(len(self.go()), 2)
        job, = W.items(self.a)
        self.assertTrue(job["title"].endswith("answer the improvement"), job)

    def test_a_fault_with_only_its_line_is_a_job_and_its_test_is_asked_for(self):
        self.answer(self.ask(), LINE_ONLY)
        did = self.go()
        self.assertEqual((len(W.items(self.a)), did[-1]), (1, "read-420: asked once more"))
        self.assertIn("no test that shows it", [m for m in B.everything(self.a) if m["kind"] == "ask"][-1]["body"])

    def test_claude_is_measured_the_same_way_and_antigravity_answers_for_its_own_work(self):
        ask, bad = B.send(self.a, "brain", "claude", "ask", "Read pull request 433 at commit 9a1df6afb.", thread="read-433", pr=433, commit="9a1df6afb")
        self.assertEqual(bad, [])
        say = lambda who, body, to: B.send(self.b, who, "brain", "reply", body, thread="read-433", reply_to=to, pr=433, commit="9a1df6afb")[0]  # noqa: E731
        say("claude", "Result: works. Looks fine to me.", ask["id"])
        self.assertIn("asked once more", self.go()[-1])
        again = B.inbox(self.a, "claude")[-1]
        self.assertEqual((again["kind"], again["from"]), ("ask", "brain"))
        say("claude", BAD.replace("restore-box", "speed") + "\nImprove: keep the last answer for a minute, in a.py:3; test_speed.py shows the second ask is free.", again["id"])
        self.assertIn("Antigravity asked to answer the fault and the improvement", self.go()[-1])
        note = B.inbox(self.a, "antigravity")[-1]
        self.assertEqual((note["kind"], note["thread"]), ("review_note", "read-433"))
        say("antigravity", "Done, both, with a test.", note["id"])        # the owner's words are no read, so they aren't measured
        self.assertEqual(self.go(), [])
        self.assertEqual(W.items(self.a), [])
        self.assertEqual({e["who"]["name"] for e in A.entries(B.everything(self.a), B.now())}, {"Claude"})

    def test_an_answer_from_before_the_standard_keeps_the_old_measure(self):
        self.answer(self.ask(), OLD)
        msgs = B.everything(self.a)
        self.assertEqual(A.entries(msgs, B.now())[0]["result"], "unknown")
        for m in msgs:
            m["at"] = "2027-01-01T12:28:32+00:00"
        self.assertEqual(A.entries(msgs, B.now())[0]["result"], "works")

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
        self.assertEqual(self.go(), ["read-420: works, it names what it ran, what it attacked and what would be better"])   # gold is no read, so nothing is judged

    def test_a_long_note_is_cut_and_read_as_one(self):
        ask = self.ask()
        body = "\n".join(["Result: fails."] + [f"Line {i} says something about the change." for i in range(90)] + ["Worst fault: a/b.js:57", "Ran: node b.test.mjs, 1 fails"])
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
