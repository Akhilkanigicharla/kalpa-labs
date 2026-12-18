#!/usr/bin/env python3
"""Offline tests for the marketing ML agents (no network). python3 00-hq/marketing/ml/test_ml.py
The training tests run only where scikit-learn is installed (the marketing-ml workflow installs it)."""
import datetime as dt
import json
import os
import pathlib
import random
import shutil
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "autopilot"))
import abtest  # noqa: E402
import features as F  # noqa: E402
import learner  # noqa: E402
import safety  # noqa: E402
import scorer  # noqa: E402
import timing  # noqa: E402
import train_hooks  # noqa: E402
import trends  # noqa: E402

try:
    import sklearn  # noqa: F401
    HAVE_SK = True
except ImportError:
    HAVE_SK = False
try:
    import numpy  # noqa: F401
    HAVE_NP = True
except ImportError:
    HAVE_NP = False


class Tmp(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class Features(unittest.TestCase):
    def test_dense_reads_the_signals_studies_use(self):
        d = F.dense("5 mistakes you make before the TGPSC exam? #TGPSC")
        self.assertEqual((d["has_number"], d["starts_number"], d["question"], d["you"], d["hashtags"]), (1, 1, 1, 1, 1))
        self.assertEqual(d["neg_words"], 1)
        self.assertEqual(set(d), set(F.DENSE))

    def test_scripts_and_hashing_are_stable(self):
        te = "తెలంగాణ చరిత్ర గుర్తుంచుకునే మూడు చిట్కాలు"
        self.assertGreater(F.dense(te)["telugu_share"], 0.9)
        self.assertGreater(F.dense("भारत का संविधान")["devanagari_share"], 0.9)
        self.assertEqual(F.hashed(te), F.hashed(te))
        self.assertTrue(all(0 <= k < F.HASH_DIM for k in F.hashed(te)))
        self.assertEqual(F.dense(""), F.dense(None))


class Scorer(Tmp):
    def test_prior_prefers_calm_specific_hooks(self):
        ranked = scorer.rank_hooks(["AMAZING TRICKS!!!", "Why do you forget what you read? 3 fixes", "Tips", "tips"])
        self.assertEqual(ranked[0][1], "Why do you forget what you read? 3 fixes")
        self.assertEqual(ranked[-1][1], "AMAZING TRICKS!!!")
        self.assertEqual(len(ranked), 3, "duplicates are dropped")

    def test_trained_model_replaces_the_prior_and_post_limits_hold(self):
        self.assertEqual(scorer.active("hook", str(self.tmp))["name"], "prior")
        (self.tmp / "hook_model.json").write_text(json.dumps({"name": "hook_model", "dense": {"question": 2.0}, "hash": {}}))
        self.assertEqual(scorer.active("post", str(self.tmp))["name"], "hook_model")
        self.assertGreater(scorer.score("Why?", scorer.active("hook", str(self.tmp))), 0.85)
        self.assertEqual(scorer.score_post("x" * 300, ["bluesky"], str(self.tmp)), 0.0, "over Bluesky's 280")
        (self.tmp / "post_model.json").write_text("not json")
        self.assertEqual(scorer.active("post", str(self.tmp))["name"], "hook_model", "a broken file is ignored")


class Safety(unittest.TestCase):
    def test_flags(self):
        self.assertEqual(safety.flags("Close the book and recall 3 points. Join t.me/kalpalabs", ["telegram"]), [])
        f = safety.flags("100% selection, only Rs 199 at https://bit.ly/x #a #b #c #d", ["bluesky"])
        self.assertEqual(len(f), 4)
        self.assertTrue(safety.flags("Rs 199 only", product=False))
        self.assertFalse(safety.flags("Rs 199 at https://kalpalabs.dpdns.org/kits", product=True,
                                      extra_links=["https://kalpalabs.dpdns.org/kits"]))
        self.assertTrue(safety.flags("Rank 1 guaranteed"))


class Timing(Tmp):
    def test_no_results_means_no_change(self):
        st = timing.load(str(self.tmp / "t.json"))
        self.assertIsNone(timing.choose(st, "telegram", dt.date(2026, 12, 21)))
        res = timing.plan(dt.date(2026, 12, 18), ["telegram"], path=str(self.tmp / "t.json"))
        self.assertEqual(res["by_date"], {})

    def test_priors_and_learning(self):
        st = timing.load(str(self.tmp / "t.json"))
        m = timing.means(st, "instagram")
        self.assertGreater(m["weekday|13-16"], m["weekday|07-10"], "study-backed slots start ahead")
        ist = dt.timezone(dt.timedelta(hours=5, minutes=30))
        for _ in range(30):
            timing.update(st, "telegram", dt.datetime(2026, 12, 21, 11, 0, tzinfo=ist), True)   # Monday 11:00 wins
            timing.update(st, "telegram", dt.datetime(2026, 12, 21, 20, 0, tzinfo=ist), False)  # Monday 20:00 loses
        self.assertFalse(timing.update(st, "telegram", dt.datetime(2026, 12, 21, 2, 0, tzinfo=ist), True), "night is not an arm")
        picks = [timing.choose(st, "telegram", dt.date(2026, 12, 22), random.Random(i)) for i in range(50)]
        self.assertGreater(picks.count("11:45"), 35)
        timing.save(st, str(self.tmp / "t.json"))
        res = timing.plan(dt.date(2026, 12, 18), ["telegram"], path=str(self.tmp / "t.json"), rng=random.Random(1))
        self.assertEqual(sorted(res["by_date"]), ["2026-12-19", "2026-12-20", "2026-12-21"])
        self.assertTrue(set(res["by_date"].values()) <= set(timing.BLOCKS.values()))

    def test_autopilot_uses_kaal_time_only_for_the_campaign_slot(self):
        import autopilot
        keep = autopilot.SLOT_TIMES
        try:
            autopilot.SLOT_TIMES = self.tmp / "slot_times.json"
            day = dt.datetime(2026, 12, 19)
            slot = {"source": "outbox", "time": "19:30"}
            self.assertEqual(autopilot.slot_time(slot, day), "19:30")
            autopilot.SLOT_TIMES.write_text(json.dumps({"by_date": {"2026-12-19": "11:45", "2026-12-20": "25:99"}}))
            self.assertEqual(autopilot.slot_time(slot, day), "11:45")
            self.assertEqual(autopilot.slot_time(slot, dt.datetime(2026, 12, 20)), "19:30", "a bad time is ignored")
            self.assertEqual(autopilot.slot_time({"time": "08:30", "source": "kit-notes"}, day), "08:30")
        finally:
            autopilot.SLOT_TIMES = keep


class AB(unittest.TestCase):
    def test_compare_and_best(self):
        self.assertEqual(abtest.compare(10, 1000, 40, 1000)["decision"], "B")
        self.assertEqual(abtest.compare(5, 50, 6, 50)["decision"], "keep testing")
        best = abtest.best_of({"a": (5, 100), "b": (30, 100)})
        self.assertGreater(best["b"], 0.95)
        with self.assertRaises(ValueError):
            abtest.compare(5, 0, 1, 10)


class Trends(Tmp):
    def hist(self):
        days = {}
        for i in range(1, 8):
            d = (dt.date(2026, 12, 10) + dt.timedelta(days=i)).isoformat()
            days[d] = {"en.wikipedia": [["Constitution_of_India", 3000], ["Some_actor", 90000], ["Warangal", 800],
                                        ["Special:Search", 999999]],
                       "te.wikipedia": [["తెలంగాణ_చరిత్ర", 400]]}
        days["2026-12-17"]["en.wikipedia"] += [["Fundamental_Rights_in_India", 20000], ["Election_in_Bihar", 90000],
                                               ["Plane_crash", 70000]]
        return days

    def test_blocklist_is_whole_word(self):
        block = trends.pillars()["blocklist"]
        self.assertFalse(trends.blocked("Warangal", block))
        self.assertTrue(trends.blocked("War_in_Sudan", block))
        self.assertTrue(trends.blocked("Special:Search", block))
        self.assertTrue(trends.blocked("2026_Bihar_election", block))

    def test_rank_keeps_on_pillar_growing_topics(self):
        exams = self.tmp / "exams.json"
        exams.write_text(json.dumps([{"exam": "GATE 2027 CS", "event": "Exam day", "status": "CONFIRMED", "date": "2027-02-06"},
                                     {"exam": "X", "event": "y", "status": "NOT_ANNOUNCED", "date": None}]))
        res = trends.rank(self.hist(), dt.date(2026, 12, 18), use_embed=False, exams_path=str(exams))
        names = [t["topic"] for t in res["topics"]]
        self.assertEqual(names[0], "Fundamental Rights in India", "new and on-pillar comes first")
        self.assertNotIn("Plane crash", names)
        self.assertNotIn("Election in Bihar", names)
        self.assertNotIn("Some actor", names, "popular but off-pillar")
        self.assertEqual([e["exam"] for e in res["exams"]], ["GATE 2027 CS"])
        self.assertEqual(res["relevance"], "char-3gram")

    @unittest.skipUnless(HAVE_NP, "numpy not installed (the marketing-ml workflow installs it)")
    def test_embedding_only_reranks_and_never_lets_off_topic_in(self):
        import numpy as np

        def embed(texts):  # a fake embedder that rates EVERYTHING as on-pillar, like e5-small did on 18 Dec
            return np.ones((len(texts), 3)) / np.sqrt(3)
        hist = {"2026-12-17": {"en.wikipedia": [["XHamster", 90000], ["Gadi_Eisenkot", 9000], ["Fundamental_Rights_in_India", 500]],
                               "hi.wikipedia": [["मुखपृष्ठ", 99999], ["विशेष:खोज", 5000]]}}
        res = trends.rank(hist, dt.date(2026, 12, 18), embed=embed, exams_path=str(self.tmp / "none.json"))
        self.assertEqual([t["topic"] for t in res["topics"]], ["Fundamental Rights in India"])
        self.assertIn("multilingual-e5-small", res["relevance"])

    def test_syllabus_watch_spikes(self):
        self.assertIsNone(trends.spike([5, 6, 7]))
        self.assertLess(trends.spike([100] * 14 + [101]), 1.0)
        self.assertGreater(trends.spike([100, 90, 110, 95, 105, 100, 98, 102, 97, 103, 99, 101, 100, 96, 900]), 3)
        hist = {"2026-12-17": {"_watch": {"en.wikipedia": {"Constitution_of_India": [1000] * 14 + [5000],
                                                          "Telangana": [800] * 15}}}}
        res = trends.rank(hist, dt.date(2026, 12, 18), use_embed=False, exams_path=str(self.tmp / "none.json"))
        self.assertEqual([(t["topic"], t["source"]) for t in res["topics"]], [("Constitution of India", "syllabus watch")])

    def test_watch_series_reads_per_article_views(self):
        import io

        def opener(req, timeout):
            self.assertIn("/per-article/en.wikipedia/all-access/user/Goods_and_Services_Tax_%28India%29/daily/20261203/20261217",
                          req.full_url)
            return io.BytesIO(json.dumps({"items": [{"views": 3}, {"views": 4}]}).encode())
        got = trends.watch_series(dt.date(2026, 12, 17), {"en.wikipedia": ["Goods_and_Services_Tax_(India)"]}, opener=opener)
        self.assertEqual(got, {"en.wikipedia": {"Goods_and_Services_Tax_(India)": [3, 4]}})

    def test_fetch_reads_the_api_shape_and_survives_errors(self):
        import io
        import urllib.error

        def opener(req, timeout):
            if "hi.wikipedia" in req.full_url:
                raise urllib.error.URLError("down")
            self.assertIn("KalpaLabsTrendRadar", req.get_header("User-agent"))
            return io.BytesIO(json.dumps({"items": [{"articles": [{"article": "A", "views": 5, "rank": 1}]}]}).encode())
        got = trends.fetch(dt.date(2026, 12, 17), opener=opener)
        self.assertEqual(got, {"en.wikipedia": [["A", 5]], "te.wikipedia": [["A", 5]]})
        hist = trends.add_day({f"2026-11-{d:02d}": {} for d in range(1, 30)}, dt.date(2026, 12, 17), got)
        self.assertEqual(len(hist), trends.KEEP_DAYS)


class Learner(Tmp):
    def rows(self, n=6):
        lines = []
        for i in range(n):
            at = dt.datetime(2026, 12, 1, 5, 30, tzinfo=dt.timezone.utc) + dt.timedelta(days=i)
            lines.append(json.dumps({"post_id": f"M-tips-b3-2026w{40 + i // 3}-en{1 + i % 3}", "channel": "telegram",
                                     "posted_at": at.isoformat(), "reach": 100, "engaged": 5 + i, "text": f"post {i}"}))
        lines += ["not json", json.dumps({"post_id": "x", "channel": "myspace", "posted_at": "2026-12-01T00:00:00Z",
                                          "reach": 1, "engaged": 0}),
                  json.dumps({"post_id": "y", "channel": "telegram", "posted_at": "2026-12-01T00:00:00Z", "reach": 10, "engaged": 11})]
        p = self.tmp / "results.jsonl"
        p.write_text("\n".join(lines))
        return p

    def test_results_update_timing_once_and_report(self):
        rows, bad = learner.read_results(str(self.rows()))
        self.assertEqual((len(rows), bad), (6, 3))
        st = timing.load(str(self.tmp / "t.json"))
        self.assertEqual(learner.update_timing(rows, st), 5, "the first post of a channel has no median yet")
        self.assertEqual(learner.update_timing(rows, st), 0, "counted once")
        self.assertEqual(st["results"]["telegram"], 5)
        model, metrics = learner.train_post_model(rows)
        self.assertIsNone(model)
        self.assertEqual(metrics["needed"], learner.MIN_POSTS_FOR_MODEL)
        text = learner.report(st, rows, 3, 5, metrics)
        self.assertIn("## Kaal (timing)", text)
        self.assertIn("chance each is best", text)


class TrainHooks(unittest.TestCase):
    def synthetic(self, n=400):
        rng, rows = random.Random(3), []
        for t in range(n):
            day = dt.date(2015, 1, 1) + dt.timedelta(days=t)
            topic = rng.choice(["exam", "study", "notes", "revision", "memory"])
            # the winner differs only in a word the hand prior cannot see, so only a trained model can tell them apart
            good, bad = f"Your {topic} plan: 3 fixes that work", f"Your {topic} plan: 3 steps that work"
            for h, rate in ((good, 0.03 + rng.random() * 0.01), (bad, 0.01 + rng.random() * 0.01)):
                rows.append({"clickability_test_id": f"t{t}", "headline": h, "impressions": "2000",
                             "clicks": str(int(2000 * rate)), "created_at": f"{day} 10:00:00"})
        rows.append({"clickability_test_id": "bad", "headline": "x", "impressions": "2000", "clicks": "9",
                     "created_at": "2013-08-01 00:00:00"})  # inside the archive's warned window: dropped
        return rows

    def test_tests_and_pairs(self):
        tests = train_hooks.tests_from(self.synthetic(10))
        self.assertEqual(len(tests), 10)
        prs = train_hooks.pairs(tests, random.Random(1))
        self.assertEqual(len(prs), 10)
        for a, b, lab in prs:
            self.assertEqual(lab == 1, "fixes" in a)
        self.assertEqual(len(train_hooks.tests_from(self.synthetic(10) + self.synthetic(10))), 10, "repeats merge")

    @unittest.skipUnless(HAVE_SK, "scikit-learn not installed (the workflow installs it)")
    def test_train_keeps_only_a_model_that_beats_the_prior(self):
        model, metrics = train_hooks.train(train_hooks.tests_from(self.synthetic()))
        self.assertGreater(metrics["test_pair_accuracy"], 0.9)
        self.assertLess(metrics["prior_pair_accuracy"], 0.6)
        self.assertIsNotNone(model)
        self.assertEqual(model["name"], "hook_model")
        self.assertGreater(scorer.score("Exam plan: 3 fixes", model), scorer.score("Exam plan: 3 steps", model))
        # on data where the prior already does as well, nothing is kept
        same = self.synthetic()
        for r in same:
            r["headline"] = r["headline"].replace("3 steps that work", "STEPS!!!")
        self.assertIsNone(train_hooks.train(train_hooks.tests_from(same))[0])
        json.dumps(model)  # a plain JSON file


if __name__ == "__main__":
    unittest.main(verbosity=1)
