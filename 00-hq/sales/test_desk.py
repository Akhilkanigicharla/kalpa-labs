"""Offline tests for the sales desk: python3 00-hq/sales/test_desk.py (needs `cryptography`; no network)."""
import csv, json, os, shutil, sys, tempfile, unittest
from datetime import timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import desk as D  # noqa: E402

OFFERS = json.load(open(D.OFFERS, encoding="utf-8"))
ROWS = [
    {"world": "b3", "score": "72", "name": "Sri Vidya Coaching", "website": "https://www.srividya.example.in/", "email": "info@srividya.example.in",
     "why": "Exam & Money Kits fit; matched: coaching, test series", "status": "", "ai_summary": "GATE and TSPSC coaching"},
    {"world": "b3", "score": "65", "name": "Dup", "website": "http://srividya.example.in", "email": "x@srividya.example.in", "status": ""},
    {"world": "b3", "score": "20", "name": "Low", "website": "https://low.example.in", "email": "a@low.example.in", "status": ""},
    {"world": "b3", "score": "80", "name": "Skip me", "website": "https://skip.example.in", "email": "a@skip.example.in", "status": "skip"},
    {"world": "b3", "score": "55", "name": "No Mail College", "website": "https://nomail.example.in", "email": "", "status": ""},
]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.csv = os.path.join(self.tmp, "b3-leads.csv")
        with open(self.csv, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=D.__dict__.get("COLS", list(ROWS[0]) + ["phone", "address"]), extrasaction="ignore")
            w.writeheader(); w.writerows(ROWS)
        self.db = D.empty_db()
        self.products = os.path.join(self.tmp, "products.json")
        json.dump({"products": {"b3-tracker": {"grade": "pass"}, "b4-tab-lifeboat": {"grade": "fail"}}}, open(self.products, "w"))

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def lead(self):
        return self.db["leads"][D.lead_id("srividya.example.in")]


class Store(Base):
    def test_roundtrip_is_encrypted(self):
        key, path = D.new_key(), os.path.join(self.tmp, "crm.json.enc")
        D.import_csv(self.db, self.csv, "b3-tracker")
        D.save_db(self.db, path, key)
        raw = open(path, "rb").read()
        self.assertNotIn(b"srividya", raw)
        self.assertEqual(D.load_db(path, key)["leads"].keys(), self.db["leads"].keys())
        with self.assertRaises(Exception):
            D.load_db(path, D.new_key())


class Import(Base):
    def test_dedupe_score_skip_and_optout(self):
        self.db["optout"].append("nomail.example.in")
        added = D.import_csv(self.db, self.csv, "b3-tracker", min_score=40)
        self.assertEqual(len(added), 1)  # dup by host, low score, skip row, opted-out site all dropped
        self.assertEqual(self.lead()["stage"], "new")
        self.assertEqual(D.import_csv(self.db, self.csv, "b3-tracker"), [])  # second import adds nothing


class Drafts(Base):
    def test_template_draft_passes_its_own_checks(self):
        D.import_csv(self.db, self.csv, "b3-tracker")
        done = D.draft_all(self.db, OFFERS, key="", products_path=self.products)
        self.assertEqual(len(done), 1)  # no-mail college gets no draft
        d = self.lead()["draft"]
        self.assertEqual(d["checks"], [], d["body"])
        self.assertIn(OFFERS["b3-tracker"]["link"], d["body"])
        self.assertEqual(self.lead()["stage"], "draft_ready")

    def test_failed_product_is_not_offered_live_but_is_in_dry_run(self):
        D.import_csv(self.db, self.csv, "b4-tab-lifeboat")
        self.assertEqual(D.draft_all(self.db, OFFERS, products_path=self.products), [])
        self.assertEqual(len(D.draft_all(self.db, OFFERS, dry=True, products_path=self.products)), 1)

    def test_checks_catch_bad_copy(self):
        o = OFFERS["b3-tracker"]
        bad = "Guaranteed results! Only ₹99, hurry. " + "word " * 50 + "https://evil.example.com"
        found = " ".join(D.problems(bad, o))
        for want in ("banned", "price", "other than", "link missing"):
            self.assertIn(want, found)
        self.assertIn("placeholder", " ".join(D.problems("Hi [NAME] " + "w " * 50 + o["link"], o)))

    def test_footer_has_optout(self):
        self.assertIn("no thanks", D.footer("Akhil, Kalpa Labs"))


class Flow(Base):
    def setUp(self):
        super().setUp()
        D.import_csv(self.db, self.csv, "b3-tracker")
        D.draft_all(self.db, OFFERS, products_path=self.products)
        self.sent = []

    def fake_send(self, env, to, subject, body, irt=""):
        self.sent.append((to, subject, body))
        return f"<m{len(self.sent)}@example.in>"

    def tap(self, action, n):
        return {"tap": f"t{n}", "action": action, "lead": self.lead()["id"]}

    def test_nothing_sends_without_a_tap(self):
        self.assertEqual(D.send_approved(self.db, {}, self.fake_send), [])

    def test_send_followup_reply_optout(self):
        D.apply_taps(self.db, [self.tap("y", 1)], OFFERS)
        self.assertEqual(self.lead()["stage"], "approved")
        D.apply_taps(self.db, [self.tap("y", 1)], OFFERS)  # same tap again: ignored
        self.assertEqual(len(D.send_approved(self.db, {}, self.fake_send)), 1)
        self.assertIn("no thanks", self.sent[0][2])
        self.assertEqual(self.lead()["stage"], "contacted")
        # follow-up only once it is due
        self.assertEqual(D.draft_all(self.db, OFFERS, products_path=self.products), [])
        self.lead()["next_at"] = D.iso(D.now() - timedelta(minutes=1))
        D.draft_all(self.db, OFFERS, products_path=self.products)
        self.assertEqual(self.lead()["stage"], "followup_ready")
        D.apply_taps(self.db, [self.tap("y", 2)], OFFERS)
        self.assertEqual(D.send_approved(self.db, {}, self.fake_send), [])  # 4-day gap holds it
        self.db["sent"][-1]["at"] = D.iso(D.now() - timedelta(days=5))
        D.send_approved(self.db, {}, self.fake_send)
        self.assertEqual(self.lead()["followups"], 1)
        # a question stops follow-ups and gets an answer card
        self.assertEqual(D.handle_reply(self.db, self.lead(), "Is it free for our 200 students?", "<r1>", OFFERS), "reply")
        self.assertEqual(self.lead()["stage"], "reply_ready")
        self.assertEqual(self.lead()["next_at"], "")
        # then they say no thanks: opted out for good, never imported or written to again
        D.handle_reply(self.db, self.lead(), "No thanks, please remove me.", "<r2>", OFFERS)
        self.assertEqual(self.lead()["stage"], "lost")
        self.assertIn("srividya.example.in", self.db["optout"])
        self.lead()["stage"] = "approved"
        self.assertEqual(D.send_approved(self.db, {}, self.fake_send), [])

    def test_auto_reply_ignored_and_daily_cap(self):
        self.assertEqual(D.handle_reply(self.db, self.lead(), "Automatic reply: I am out of office", "", OFFERS), "auto")
        self.db["sent"] = [{"lead": "x", "at": D.iso(D.now()), "kind": "first"}] * D.DAILY_CAP
        D.apply_taps(self.db, [self.tap("y", 9)], OFFERS)
        self.assertEqual(D.send_approved(self.db, {}, self.fake_send), [])
        self.assertIn("daily cap", self.lead()["history"][-1]["what"])

    def test_skip_won_lost(self):
        D.apply_taps(self.db, [self.tap("n", 1)], OFFERS)
        self.assertEqual(self.lead()["stage"], "skipped")
        D.apply_taps(self.db, [self.tap("w", 2)], OFFERS)
        self.assertEqual(self.lead()["stage"], "won")

    def test_cards_text_dry_and_report_has_no_names(self):
        txt = D.card_text(self.lead(), dry=True)
        self.assertIn("DRY RUN", txt)
        self.assertIn("Nothing goes out unless you tap Send", txt)
        self.assertNotIn("Sri Vidya", D.report(self.db))
        self.assertEqual(D.card_buttons("abc")["inline_keyboard"][0][0]["callback_data"], "sd:y:abc")


if __name__ == "__main__":
    unittest.main(verbosity=1)
