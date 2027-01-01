#!/usr/bin/env python3
"""Tests for handover.py with a real git inbox, no network and no model. Run: python3 00-hq/crew/test_handover.py"""
import datetime as dt, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bridge as B  # noqa: E402
import handover as H  # noqa: E402
from test_bridge import BridgeTests  # noqa: E402


def fields(**kw):
    return {"Task": "One final gold bot", "Urgent": "1", "Due": "2027-01-04", "Done": "rules written", "Files": "branch gold-x", "Questions for Akhil": "none",
            "Never": "change the stop steps", **kw}


class Handover(BridgeTests):
    def save(self, name="gold-brain", nxt=("build step two",), **kw):
        msg, bad = H.save(self.a, B, name, fields(**kw), list(nxt))
        self.assertEqual(bad, [])
        return msg

    def asks(self):
        return [m for m in B.inbox(self.b, "antigravity", unread=True) if m["thread"] == "handover"]

    def go(self, hours, now=None):
        """The heartbeat, with the last sign of Claude that many hours before now."""
        now = now or B.now()
        return H.run(self.a, B, now, now - dt.timedelta(hours=hours))

    def test_the_newest_note_counts_and_the_older_one_is_no_longer_unread(self):
        self.save()
        self.save(Done="bot built", nxt=("test it on other prices",))
        got, = H.notes(B.everything(self.b))
        self.assertEqual((got["Done"], got["next"], got["Urgent"]), ("bot built", ["test it on other prices"], "1"))
        self.assertEqual(len(B.inbox(self.b, "antigravity", unread=True)), 1)
        self.assertEqual(B.status(self.b)["unread"]["antigravity"], 1)

    def test_a_note_nobody_could_work_from_is_refused(self):
        for kw, nxt in (({"Done": ""}, ["x"]), ({"Never": " "}, ["x"]), ({"Urgent": "high"}, ["x"]), ({"Due": "Monday"}, ["x"]), ({}, [" "]), ({"Done": "a\nb"}, ["x"])):
            self.assertTrue(H.save(self.a, B, "gold", fields(**kw), nxt)[1], (kw, nxt))
        self.assertTrue(H.save(self.a, B, "Gold bot!", fields(), ["x"])[1])
        self.assertTrue(H.save(self.a, B, "gold", fields(Files="ask someone@mail-host.net"), ["x"])[1])   # the list is public
        self.assertEqual(B.everything(self.a), [])

    def test_while_claude_works_nothing_is_asked(self):
        self.save()
        self.assertEqual(self.go(1), [])
        self.assertEqual(self.asks(), [])

    def test_when_claude_is_out_the_most_urgent_comes_first_and_it_is_asked_once(self):
        self.save("map-story", Urgent="2", Due="", Task="Trip video")
        self.save("brain", Urgent="1", Due="2027-01-09", Task="The record")
        self.save("gold-brain", **{"Private Doc": "handover-gold in the gold folder"})
        now, last = B.now(), B.now() - dt.timedelta(hours=3.5)
        self.assertIn("gold-brain first", H.run(self.a, B, now, last)[0])
        self.assertEqual(H.run(self.a, B, now + dt.timedelta(minutes=24), last), [])
        ask, = self.asks()
        order = [ask["body"].index(x) for x in ("1. gold-brain", "2. brain", "3. map-story")]
        self.assertEqual(order, sorted(order))
        for must in ("handover-gold", "real-money", "secret", "site deploy", "server", "Akhil's own yes"):
            self.assertIn(must, ask["body"])

    def test_it_is_asked_again_the_next_day_and_taken_back_when_claude_returns(self):
        self.save()
        self.go(4)
        tomorrow = B.now() + dt.timedelta(hours=25)
        self.assertEqual(len(H.run(self.a, B, tomorrow, B.now() - dt.timedelta(hours=4))), 1)
        self.assertEqual(len(self.asks()), 1)                                       # only the newest still waits
        self.assertEqual(self.go(0.1, tomorrow), ["Claude is back, the ask is taken back"])
        self.assertEqual(self.asks(), [])
        self.assertEqual(self.go(0.1, tomorrow), [])

    def test_a_finished_one_is_gone_and_no_note_means_no_ask(self):
        m = self.save()
        B.ack(self.a, m["id"], "claude", "finished")
        self.assertEqual(H.notes(B.everything(self.a)), [])
        self.assertEqual(self.go(5), [])
        self.assertEqual(H.run(self.a, B, B.now(), None), [])

    def test_a_full_list_fits_in_one_message(self):
        for i in range(7):
            self.save(f"work-{i}", nxt=("n" * 300,), Task="t" * 200, **{"Private Doc": "d" * 100})
        self.assertEqual(len(self.go(5)), 1)
        self.assertLessEqual(len(self.asks()[0]["body"]), B.MAX_BODY)


if __name__ == "__main__":
    s = unittest.TestSuite(Handover(m) for m in vars(Handover) if m.startswith("test_"))
    sys.exit(0 if unittest.TextTestRunner().run(s).wasSuccessful() else 1)
