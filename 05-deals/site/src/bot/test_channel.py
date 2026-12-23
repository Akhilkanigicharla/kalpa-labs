"""Tests for the scheduled deals channel poster (A58). Run: python3 -m unittest -v test_channel.py"""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import channel  # noqa: E402
import post  # noqa: E402
import verdict  # noqa: E402

DAY = "2026-10-25"  # a Sunday, so the weekly tip slot exists
MONDAY = "2026-10-26"


def product(i, **kw):
    d = {"id": f"p{i}", "kind": "product", "title_te": f"ఇయర్‌బడ్స్ మోడల్ {i}", "store": "Amazon",
         "link": f"https://www.amazon.in/dp/X{i}", "price": "1299", "price_as_of": f"{DAY} 08:30",
         "discount_pct": 40, "history_source": "own-log",
         "history": [{"date": "2026-10-01", "price": 1499}, {"date": "2026-10-10", "price": 1399},
                     {"date": "2026-10-20", "price": 1599}]}
    d.update(kw)
    return d


def card(**kw):
    d = {"id": "c1", "kind": "credit_card", "title_te": "షాపింగ్ క్యాష్‌బ్యాక్ కార్డ్",
         "link": "https://earnkaro.com/card/X", "joining_fee": 500, "annual_fee": 500,
         "eligibility": "వయసు 21–60, నెల జీతం ₹25,000+", "terms_url": "https://www.example.com/terms",
         "lifetime_free": False}
    d.update(kw)
    return d


TIPS = [{"id": "t1", "te": "అత్యవసర నిధి ఉంచండి.", "en": "Keep an emergency fund."},
        {"id": "t2", "te": "OTP ఎవరికీ చెప్పకండి.", "en": "Never share an OTP."}]


class Base(unittest.TestCase):
    def setUp(self):
        self.sent, self.lines, self.checked = [], [], []
        self.dead = set()
        self.state = channel.new_state()

    def link(self, url):
        self.checked.append(url)
        return "dead" if url in self.dead else "ok"

    def go(self, deals, now, tips=TIPS, live=True):
        return channel.run(deals, tips, self.state, post.parse_ist(now),
                           send=self.sent.append if live else None, check_link=self.link, out=self.lines.append)

    def day(self, deals, d=DAY, tips=TIPS):
        return channel.simulate_day(deals, tips, self.state, date.fromisoformat(d),
                                    check_link=self.link, out=self.lines.append)


class TestPlanning(Base):
    def test_full_day_posts_at_most_three_checked_deals(self):
        r = self.day([product(i) for i in range(1, 8)])
        self.assertEqual([p["slot"] for p in r["deals"]], [f"{DAY} {s}" for s in channel.SLOTS[:3]])
        self.assertEqual(len(r["deals"]), channel.MAX_PER_DAY)
        self.assertTrue(all(verdict.HEAD in p["message"] for p in r["deals"]))

    def test_three_deals_is_enough_and_fewer_warns(self):
        r = self.day([product(1), product(2)])
        self.assertEqual(len(r["deals"]), 2)
        self.assertTrue(any("only 2" in l for l in self.lines), self.lines)

    def test_at_most_one_credit_card_a_day(self):
        r = self.day([card(id="c1"), card(id="c2", link="https://earnkaro.com/card/Y"), product(1)])
        self.assertEqual(sorted(p["id"] for p in r["deals"]), ["c1", "p1"])

    def test_dated_deal_only_on_its_day_and_expired_deal_never(self):
        deals = [product(1, date=MONDAY), product(2, valid_until="2026-10-24"), product(3)]
        r = self.day(deals)
        self.assertEqual([p["id"] for p in r["deals"]], ["p3"])

    def test_higher_priority_first(self):
        r = self.day([product(1), product(2, priority=5)])
        self.assertEqual([p["id"] for p in r["deals"]], ["p2", "p1"])

    def test_stale_price_waits_for_no_slot(self):
        r = self.day([product(1, price_as_of="2026-10-24 08:00")])
        self.assertEqual(r["deals"], [])

    def test_weekly_tip_only_on_sunday(self):
        self.assertEqual(len(self.day([product(1)])["tips"]), 1)
        self.assertEqual(self.day([product(2, price_as_of=f"{MONDAY} 08:00")], d=MONDAY)["tips"], [])

    def test_tip_rotates_by_week_and_is_not_repeated(self):
        first = self.day([], d=DAY)["tips"][0]["id"]
        second = self.day([], d="2026-11-01")["tips"][0]["id"]
        self.assertNotEqual(first, second)


class TestMessages(Base):
    def test_product_post_has_ad_first_telugu_price_time_and_utm_link(self):
        self.go([product(1)], f"{DAY} 09:05")
        msg = self.sent[0]
        lines = msg.splitlines()
        self.assertEqual(lines[0], post.DISCLOSURE)
        self.assertIn("ఇయర్‌బడ్స్ మోడల్ 1", msg)
        self.assertIn("40% తగ్గింపు", msg)
        self.assertIn("₹1,299 as of 25 Oct, 8:30 am; may change", msg)
        self.assertEqual(lines[-1], "https://www.amazon.in/dp/X1?tag=kalpalabs21-21")  # Amazon: our tag, no UTM

    def test_card_post_carries_fees_eligibility_terms_and_rbi_disclaimer(self):
        self.go([card()], f"{DAY} 09:05")
        msg = self.sent[0]
        self.assertTrue(msg.startswith(post.DISCLOSURE))
        for part in ["Joining fee: ₹500", "Annual fee: ₹500", "Eligibility", "https://www.example.com/terms",
                     channel.CARD_DISCLAIMER]:
            self.assertIn(part, msg)

    def test_tip_is_labelled_and_not_advice(self):
        self.go([], f"{DAY} 10:35")
        self.assertIn(channel.TIP_HEAD, self.sent[0])
        self.assertIn(channel.TIP_FOOT, self.sent[0])
        self.assertNotIn("#ad", self.sent[0])


class TestUtm(unittest.TestCase):
    def test_keeps_existing_query_and_fragment(self):
        u = channel.add_utm("https://www.tatacliq.com/p-mp1?x=1#top", "d1", date(2026, 10, 25))
        self.assertTrue(u.startswith("https://www.tatacliq.com/p-mp1?x=1&utm_source=telegram"), u)
        self.assertTrue(u.endswith("#top"))

    def test_does_not_override_existing_utm(self):
        u = channel.add_utm("https://a.in/x?utm_source=mine", "d1", date(2026, 10, 25))
        self.assertEqual(u.count("utm_source"), 1)
        self.assertIn("utm_source=mine", u)

    def test_short_links_are_left_alone(self):
        self.assertEqual(channel.add_utm("https://ekaro.in/abc", "d1", date(2026, 10, 25)), "https://ekaro.in/abc")
        go = "https://kalpalabs.dpdns.org/go/E8gU"  # Kalpa's own short link (17 Dec 2026)
        self.assertEqual(channel.add_utm(go, "d1", date(2026, 10, 25)), go)

    def test_offer_post_with_a_kalpa_go_link_passes_the_gate(self):
        from datetime import datetime
        d = {"id": "cl1-20261218", "kind": "offer", "auto": True, "source": "cuelinks-offers", "store": "boAt",
             "title_te": "boAt ఇయర్‌బడ్స్‌పై 50% వరకు తగ్గింపు", "title_en": "Up to 50% Off on boAt Earbuds",
             "valid_until": "2026-12-25", "link": "https://kalpalabs.dpdns.org/go/E8gU", "date": "2026-12-18"}
        text = post.shape(channel.build(d, datetime(2026, 12, 18, 12, 30)))["text"]
        self.assertTrue(text.endswith("🔗 https://kalpalabs.dpdns.org/go/E8gU"))

    def test_normalise_strips_utm_and_case(self):
        self.assertEqual(channel.normalise("https://WWW.Amazon.in/dp/X/?utm_source=t&tag=a"),
                         "https://www.amazon.in/dp/X?tag=a")


class TestGuards(Base):
    def test_duplicate_id_or_url_from_another_day_is_skipped(self):
        self.go([product(1)], f"{DAY} 09:05")
        again = [product(1, price_as_of=f"{MONDAY} 08:30"),
                 product(9, link="https://www.amazon.in/dp/X1?utm_source=x", price_as_of=f"{MONDAY} 08:30")]
        self.go(again, f"{MONDAY} 09:05")
        self.assertEqual(len(self.sent), 1)

    def test_same_slot_is_not_posted_twice(self):
        self.go([product(1), product(2)], f"{DAY} 09:05")
        self.go([product(1), product(2)], f"{DAY} 09:40")
        self.assertEqual(len(self.sent), 1)

    def test_dead_link_is_skipped_and_next_deal_takes_the_slot(self):
        self.dead.add("https://www.amazon.in/dp/X1")
        self.go([product(1), product(2)], f"{DAY} 09:05")
        self.assertEqual(len(self.sent), 1)
        self.assertIn("X2", self.sent[0])
        self.assertIn("p1", [d["id"] for d in self.state["dead"]])

    def test_unknown_link_status_still_posts(self):
        self.go([product(1)], f"{DAY} 09:05")
        self.assertEqual(self.checked, ["https://www.amazon.in/dp/X1"])
        self.link = lambda url: "unknown"
        self.go([product(2)], f"{DAY} 12:35")
        self.assertEqual(len(self.sent), 2)

    def test_missed_slot_beyond_grace_is_not_posted_late(self):
        self.go([product(1)], f"{DAY} 11:30", tips=[])
        self.assertEqual(self.sent, [])

    def test_catches_up_two_due_slots_in_one_run(self):
        self.go([product(i) for i in range(1, 4)], f"{DAY} 12:40")
        self.assertEqual(len(self.sent), 1)  # 09:00 is more than 2 h old, only 12:30 goes
        self.go([product(i) for i in range(1, 4)], f"{DAY} 18:00")
        self.assertEqual(len(self.sent), 2)

    def test_sample_deals_never_post_live(self):
        self.go([product(1, sample=True)], f"{DAY} 09:05")
        self.assertEqual(self.sent, [])

    def test_dry_run_sends_nothing_and_checks_no_links(self):
        r = self.go([product(1)], f"{DAY} 09:05", live=False)
        self.assertEqual(self.sent, [])
        self.assertEqual(self.checked, [])
        self.assertEqual(r["dry_run"], ["p1"])


class TestCompliance(Base):
    def refused(self, deal):
        r = self.day([deal])
        self.assertEqual(r["deals"], [], self.lines)
        self.assertTrue(any("REFUSED" in l for l in self.lines), self.lines)

    def test_card_must_go_through_earnkaro_or_bankkaro(self):
        self.refused(card(link="https://www.hdfcbank.com/apply"))

    def test_card_needs_fees_eligibility_and_https_terms(self):
        for k in ["joining_fee", "annual_fee", "eligibility", "terms_url"]:
            with self.subTest(k=k):
                self.lines.clear()
                d = card()
                d.pop(k)
                self.refused(d)
        self.lines.clear()
        self.refused(card(terms_url="http://www.example.com/terms"))

    def test_free_only_if_lifetime_free(self):
        self.refused(card(title_te="ఫ్రీ కార్డ్"))
        self.lines.clear()
        self.refused(card(note_te="No annual fee, totally free"))
        self.lines.clear()
        self.refused(card(lifetime_free=True))  # fees are not 0
        self.lines.clear()
        r = self.day([card(lifetime_free=True, joining_fee=0, annual_fee=0, title_te="లైఫ్‌టైమ్ ఫ్రీ కార్డ్")])
        self.assertEqual(len(r["deals"]), 1, self.lines)

    def test_no_cost_emi_wording_refused(self):
        self.refused(product(1, note_te="No-cost EMI available"))
        self.lines.clear()
        self.refused(product(1, note_te="నో కాస్ట్ EMI"))

    def test_loan_and_broker_still_refused(self):
        self.refused(product(1, title_te="Personal loan offer"))
        self.lines.clear()
        self.refused(product(1, link="https://zerodha.com/x"))

    def test_rupee_in_copy_refused(self):
        self.refused(product(1, note_te="ఇప్పుడు ₹999 మాత్రమే"))

    def test_bad_deal_does_not_block_good_ones(self):
        r = self.day([product(1, title_te="loan"), product(2)])
        self.assertEqual([p["id"] for p in r["deals"]], ["p2"])

    def test_tip_with_banned_words_refused(self):
        r = self.day([], tips=[{"id": "x", "te": "guaranteed return!", "en": "x"}])
        self.assertEqual(r["tips"], [])


class TestFiles(unittest.TestCase):
    def test_duplicate_ids_and_unknown_kind_are_file_errors(self):
        for bad in [[product(1), product(1)], [product(1, kind="loan")], [{"id": "x"}]]:
            with self.subTest(bad=bad), self.assertRaises(post.GateError):
                channel.validate_deals(bad)

    def test_sample_files_load_and_fill_a_sunday(self):
        deals = channel.load_json(channel.HERE / "deals.json")["deals"]
        tips = channel.load_json(channel.HERE / "tips.json")["tips"]
        channel.validate_deals(deals)
        r = channel.simulate_day(deals, tips, channel.new_state(), date(2026, 10, 25),
                                 check_link=lambda u: "ok", out=lambda *_: None)
        self.assertGreaterEqual(len(r["deals"]), 3)
        self.assertEqual(len(r["tips"]), 1)
        self.assertTrue(any(p["kind"] == "credit_card" for p in r["deals"]))
        self.assertTrue(all(d.get("sample") for d in deals if d["id"].startswith("sample-")), "sample deals must be marked sample")

    def test_cli_day_dry_run_and_live_without_secrets(self):
        env = {k: os.environ.pop(k) for k in channel.SECRET_NAMES + ["DEALS_LIVE"] if k in os.environ}
        try:
            tmp = Path(tempfile.mkdtemp())
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = channel.main(["--day", DAY, "--state", str(tmp / "s.json")])
            self.assertEqual(code, 0, buf.getvalue())
            self.assertIn("#ad", buf.getvalue())
            self.assertIn(channel.TIP_HEAD, buf.getvalue())
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = channel.main(["--live", "--now", f"{DAY} 09:05", "--state", str(tmp / "s.json")])
            self.assertEqual(code, 0, buf.getvalue())
            self.assertIn("dry run", buf.getvalue().lower())
            self.assertFalse((tmp / "s.json").exists())
        finally:
            os.environ.update(env)

    def test_state_round_trip(self):
        tmp = Path(tempfile.mkdtemp()) / "s.json"
        s = channel.new_state()
        s["posted"].append({"id": "a", "url": "https://x.in/a", "slot": f"{DAY} 09:00", "at": "x"})
        channel.save_state(tmp, s)
        self.assertEqual(channel.load_state(tmp), s)
        self.assertEqual(channel.load_state(tmp.with_name("missing.json")), channel.new_state())
        self.assertEqual(json.loads(tmp.read_text())["posted"][0]["id"], "a")


class TestLinkCheck(unittest.TestCase):
    def test_statuses(self):
        import urllib.error

        def opener(code=None, exc=None):
            calls = []

            def f(req, timeout):
                calls.append(req.get_method())
                if exc:
                    raise exc
                if code >= 400:
                    raise urllib.error.HTTPError(req.full_url, code, "x", {}, None)
                return io.BytesIO(b"")
            f.calls = calls
            return f
        self.assertEqual(channel.link_status("https://a.in", opener=opener(200)), "ok")
        self.assertEqual(channel.link_status("https://a.in", opener=opener(404)), "dead")
        self.assertEqual(channel.link_status("https://a.in", opener=opener(410)), "dead")
        self.assertEqual(channel.link_status("https://a.in", opener=opener(503)), "unknown")
        o = opener(405)
        self.assertEqual(channel.link_status("https://a.in", opener=o), "unknown")
        self.assertEqual(o.calls, ["HEAD", "GET"])
        self.assertEqual(channel.link_status("https://a.in", opener=opener(exc=urllib.error.URLError("dns"))), "dead")
        self.assertEqual(channel.link_status("https://a.in", opener=opener(exc=TimeoutError())), "dead")



class TestAuditFixes(unittest.TestCase):
    """17 Dec 2026 independent audit of the deals bot."""

    def test_same_store_offer_not_reposted_under_a_new_short_link(self):
        from datetime import datetime
        now = datetime(2026, 12, 19, 12, 30, tzinfo=channel.IST)
        state = {"posted": [{"id": "cl9-20261218", "url": "https://kalpalabs.dpdns.org/go/AAAA", "kind": "offer",
                             "slot": "2026-12-18 12:30", "at": "2026-12-18T12:30:00+05:30", "offer_id": 9}],
                 "dead": [], "tips": []}
        d = {"id": "cl9-20261219", "kind": "offer", "offer_id": 9, "link": "https://kalpalabs.dpdns.org/go/BBBB",
             "date": "2026-12-19"}
        self.assertFalse(channel._eligible(d, state, now, True, set()))

    def test_retry_on_429_then_success(self):
        import urllib.error
        calls = []

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def opener(req, timeout=20):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError(req.full_url, 429, "Too Many", {},
                                             io.BytesIO(b'{"ok":false,"parameters":{"retry_after":1}}'))
            return Resp(b'{"ok":true,"result":{"message_id":7}}')
        waits = []
        r = post.telegram_send("t", "c", "hello", opener=opener, sleep=waits.append)
        self.assertTrue(r["ok"])
        self.assertEqual((len(calls), waits), (2, [1.0]))

    def test_bad_request_is_not_retried(self):
        import urllib.error

        def opener(req, timeout=20):
            raise urllib.error.HTTPError(req.full_url, 400, "Bad", {}, io.BytesIO(b'{"ok":false,"description":"chat not found"}'))
        with self.assertRaisesRegex(RuntimeError, "chat not found"):
            post.telegram_send("t", "c", "hello", opener=opener, sleep=lambda s: None)

class AmazonPosts(unittest.TestCase):
    NOW = datetime(2026, 12, 18, 9, 0, tzinfo=post.IST)

    def deal(self, link):
        return {"id": "az1", "kind": "product", "title_te": "బోట్ ఇయర్‌బడ్స్", "store": "Amazon", "link": link,
                "price": "999", "price_as_of": "2026-12-18 08:30", "history_source": "own-log",
                "history": [{"date": "2026-12-15", "price": 1199}, {"date": "2026-12-16", "price": 1099},
                            {"date": "2026-12-17", "price": 1099}]}

    def test_disclosure_and_untouched_link(self):
        msg = channel.build(self.deal("https://www.amazon.in/dp/B09N3ZNHTY/?tag=kalpalabs21-21"), self.NOW)
        self.assertIn("As an Amazon Associate I earn from qualifying purchases.", msg)
        self.assertTrue(msg.rstrip().endswith("https://www.amazon.in/dp/B09N3ZNHTY/?tag=kalpalabs21-21"))
        self.assertNotIn("utm_", msg)

    def test_untagged_or_other_tag_gets_ours(self):
        for link in ("https://www.amazon.in/dp/B09N3ZNHTY/", "https://www.amazon.in/dp/B09N3ZNHTY/?tag=someone-21&th=1"):
            last = channel.build(self.deal(link), self.NOW).rstrip().splitlines()[-1]
            self.assertIn("tag=kalpalabs21-21", last)
            self.assertNotIn("someone", last)


if __name__ == "__main__":
    unittest.main()


class TestAuditFixes2(Base):
    """17 Dec 2026 audit, second pass."""

    def test_wait_verdict_is_not_posted_as_todays_deal(self):
        r = self.go([product(1, price="1700"), product(2)], f"{DAY} 09:05")
        self.assertEqual(len(self.sent), 1)
        self.assertIn("X2", self.sent[0])
        self.assertEqual((r["waiting"], r["refused"]), (["p1"], []))  # skipped, not a gate failure
        self.assertTrue(any(line.startswith("SKIPPED p1") for line in self.lines))
        self.assertNotIn(verdict.WAIT, "\n".join(self.sent))

    def test_says_wait_only_for_the_wait_line(self):
        today = date.fromisoformat(DAY)
        self.assertTrue(verdict.says_wait(product(1, price="1700"), today))
        self.assertFalse(verdict.says_wait(product(1), today))
        self.assertFalse(verdict.says_wait(product(1, price="oops"), today))  # bad data: the gate refuses it instead
        self.assertFalse(verdict.says_wait(card(), today))

    def test_day_report_counts_posts_against_the_target(self):
        self.go([product(1)], f"{DAY} 09:05")
        early = channel.day_report(self.state, post.parse_ist(f"{DAY} 12:00"))
        self.assertIn(f"1 of {channel.MAX_PER_DAY}", early)
        self.assertNotIn("UNDER TARGET", early)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "summary.md"
            os.environ["GITHUB_STEP_SUMMARY"] = str(path)
            try:
                late = channel.day_report(self.state, post.parse_ist(f"{DAY} 23:59"))
            finally:
                del os.environ["GITHUB_STEP_SUMMARY"]
            self.assertIn("UNDER TARGET", late)
            self.assertIn("Telugu Deals", path.read_text(encoding="utf-8"))

    def test_config_has_no_dead_keys_and_short_link_list_matches_the_gate(self):
        code = (channel.HERE / "picker.py").read_text(encoding="utf-8") + (channel.HERE / "channel.py").read_text(encoding="utf-8")
        cfg = channel.load_json(channel.HERE / "picker.json")
        self.assertEqual([k for k in cfg if not k.startswith("_") and f'"{k}"' not in code], [])
        for host in channel.SHORTLINK_HOSTS:
            self.assertNotIn(host, ["bit.ly", "tinyurl.com"], "generic shorteners are refused by post.py")
