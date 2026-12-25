#!/usr/bin/env python3
"""The company record (record.py, 25 Dec 2026, Akhil: "Company brain needs to know everything that happens"): each source
read by plain code, one dated line per event on the server, nothing written twice, a quiet source shows "no news since",
an unreadable one "not read", and the answering model sees the lines in its live facts."""
import json, os, tempfile, unittest
from datetime import datetime, timezone
from unittest import mock

import record
from testkit import R, make

NOW = datetime(2026, 12, 25, 8, 0, tzinfo=timezone.utc)  # 13:30 IST


def at(h, m=0, d=25):
    return f"2026-12-{d}T{h:02d}:{m:02d}:00Z"


def table(money_fail=False):
    pulls = [{"number": 330, "title": "Brain: free limits and clocks", "merged_at": at(7, 36), "user": {"login": "Akhilkanigicharla"}},
             {"number": 200, "title": "Old one", "merged_at": at(1, 0, d=20), "user": {"login": "Akhilkanigicharla"}},
             {"number": 340, "title": "Not merged", "merged_at": None, "user": {"login": "x"}}]
    runs = {"workflow_runs": [{"id": 9, "name": "promo-autopilot", "event": "schedule", "created_at": at(6, 15)}]}
    listing = [{"name": "map-story-faq.json", "sha": "s1"}, {"name": "done-one.json", "sha": "s2"}, {"name": "state.json", "sha": "s3"}]
    files = {"map-story-faq.json": {"title": "Map Story FAQ draft", "waits": "team", "status": "open", "next": ["draft five answers"],
                                    "touched": at(5, 0)},
             "done-one.json": {"title": "Old job", "status": "done"}}
    money = {"date": "2026-12-25", "money": {"n7": 0, "n30": 0, "refunds30": 0}}
    return [("GET", rf"/repos/{R}/pulls\?state=closed", (200, pulls)),
            ("GET", rf"/repos/{R}/actions/runs\?branch=main&status=failure", (200, runs)),
            ("GET", rf"/repos/{R}/contents\?ref=open-work", (200, listing)),
            ("GET", rf"/repos/{R}/contents/([\w.-]+)\?ref=open-work", None),
            ("GET", rf"/repos/{R}/contents/00-hq/status/money\.json", (502, {}) if money_fail else (200, json.dumps(money))),
            ], files


def brain(money_fail=False):
    t, files = table(money_fail)
    b, gh, _ = make(t)
    b.st.dir = tempfile.mkdtemp()
    gh.table[3] = ("GET", rf"/repos/{R}/contents/[\w.-]+\?ref=open-work",
                   lambda _: (200, json.dumps(files[gh.calls[-1][1].rsplit("/", 1)[1].split("?")[0]])))
    b.st.d["approvals"] = {"m346-1": {"kind": "merge", "target": 346, "status": "done", "at": at(7, 10)}}
    with open(os.path.join(b.st.dir, "jobs-2026-12-25-am.json"), "w", encoding="utf-8") as fh:
        json.dump({"at": at(2, 35), "hours": 12, "jobs": {"map-story-orders.yml": {"state": "late", "on_time": 2, "planned": 48},
                                                           "agents.yml": {"state": "works"}}}, fh)
    return b, gh


class Record(unittest.TestCase):
    def test_every_source_lands_once_with_its_date_and_source(self):
        b, gh = brain()
        with mock.patch.object(record, "now_utc", lambda: NOW):
            got = record.collect(b, NOW)
            self.assertEqual(record.collect(b, NOW), {k: 0 for k in got})  # nothing is written twice
        self.assertEqual(got, {"merges": 1, "failed runs": 1, "missed jobs": 1, "decisions": 1 + len(b.cfg["company"]["decisions"]),
                               "open work": 1, "sales": 1})
        rows = [json.loads(x) for x in open(record.path(b, "2026-12-25"), encoding="utf-8")]
        self.assertTrue(all({"at", "what", "where", "who", "result", "next", "source"} <= set(r) for r in rows))
        whats = [r["what"] for r in rows]
        self.assertIn("PR 330 merged: Brain: free limits and clocks", whats)
        self.assertNotIn("PR 200 merged: Old one", whats)  # older than 48 hours
        self.assertIn("open: Map Story FAQ draft", whats)
        self.assertFalse([w for w in whats if "Old job" in w])  # done work is not open work

    def test_owner_questions_answered_from_the_record(self):
        """What an owner asks, and the line in the record that answers it (checked here against the faked sources)."""
        b, _ = brain()
        with mock.patch.object(record, "now_utc", lambda: NOW):
            record.collect(b, NOW)
            lines = "\n".join(record.recent(b, 48, now=NOW))
        for question, answer in (("What got merged today?", "PR 330 merged"), ("What failed last night?", "promo-autopilot failed"),
                                 ("Which job is running late?", "map-story-orders.yml late: 2 of 48"),
                                 ("What did I approve and is it done?", "Akhil said Yes to merge 346"),
                                 ("How many sales this week?", "sales: 0 in 7 days"),
                                 ("What is open for the teams?", "open: Map Story FAQ draft"),
                                 ("What are my rules for the kits?", "his rule for kits")):
            with self.subTest(question):
                self.assertIn(answer, lines)
        self.assertIn("13:06 IST · PR 330 merged", lines)  # times shown in IST

    def test_a_source_that_fails_says_not_read_and_the_rest_go_on(self):
        b, _ = brain(money_fail=True)
        got = record.collect(b, NOW)
        self.assertTrue(got["sales"].startswith("not read"))
        self.assertEqual(got["merges"], 1)
        self.assertIn("sales: not read (RuntimeError)", record.recent(b, 48, now=NOW))

    def test_a_quiet_source_shows_no_news_since(self):
        b, _ = brain()
        record.collect(b, NOW)
        later = datetime(2026, 12, 26, 9, 0, tzinfo=timezone.utc)
        record.collect(b, later)
        text = record.recent(b, 48, now=later)
        self.assertTrue([t for t in text if t.startswith("merges: no news since 25 Dec 13:30 IST")], text)

    def test_the_answering_model_sees_the_record(self):
        b, _ = brain()
        record.collect(b, NOW)
        with mock.patch.object(record, "now_utc", lambda: NOW):
            facts = b.live_facts()
        self.assertTrue(any("PR 330 merged" in x for x in facts["company_record_last_48h"]))


if __name__ == "__main__":
    unittest.main()
