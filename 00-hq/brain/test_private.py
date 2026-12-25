"""Nothing private reaches the public open-work list or the company record's text (25 Dec 2026). Run: python3 test_private.py
The private samples are built from pieces so no scanner reads them as real ones."""
import json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "crew"))
import private as P  # noqa: E402
import record  # noqa: E402
import open_work as W  # noqa: E402
import task_intake as T  # noqa: E402
from test_record import NOW, brain  # noqa: E402

A = "a"*40; D = "1"*40
PRIVATE = [
 "key gsk_"+A, "hf_"+"Ab1"*12, "AKIA"+"ABCDEFGH12345678", "nfp_"+A, "nvapi-"+A, "ntn_"+A, "secret_"+"x"*44,
 "ya29."+"a1"*15, "GOCSPX-"+A, "sk_"+"live_"+A, "sbp_"+"ab12"*10, "glpat-"+A, "xapp-"+A, "xoxb-"+A, "line\ngsk_"+A,
 "sk-"+"or-v1-"+A, "github_pat_"+A, "ghp_"+A, "AIza"+A, "rzp_"+"live_"+"abc123def45",
 "pass"+"word is hunter22", "OTP is 482913", "my pin: 4321", "cvv 123x", "api "+"key = "+"abcdefgh"+"12345", "tok"+"en: abc"+"123def",
 "పాస్వర్డ్ hunter22", "पासवर्ड है abc12345", "ओटीपी 482913",
 "call 98765"+"43210", "call 0"+"9876543210", "call 0091 98765 43210", "call 9876 543 210", "call 987.654.3210",
 "call 987-654-3210", "office 040-"+"23456789", "office 040 2345 6789", "US (212) 555-0100", "US 212-555-0100",
 "UK 07911 123456", "+1.212.555.0100", "+44 20 7946 0958", "+91 98765 43210", "phone ౯౮౭౬౫౪౩౨౧౦", "फोन ९८७६५४३२१०",
 "pay to akhil@okaxis", "upi rahul.k@ybl", "send to shop@paytm",
 "PAN ABCDE1234F", "ABCDE1234F", "aadhaar 2345 6789 0124", "2345 6789 0124", "Aadhaar card number 2345 6789 0124", "password is sunshine", "csk-"+"ab1"*14, "my_sk-"+"Ab1"*12,
 "key "+"q7Zp2LmX9vKd"+"4RtY8wNb3HsJ"+"6fGc1AeU", "98765\u200b01234", "4111.1111.1111.1111",
 "IFSC hdfc0001234", "HDFC0001234", "GSTIN 36ABCDE1234F1Z5", "passport no K1234567", "a/c no 123456789012",
 "account number: 0123 4567 8901", "bank acct 987654321",
 "lives at 12 MG Road", "Plot No 45, Jubilee Hills", "Flat 3B, Sri Sai Apartments", "H.No 1-2-34, Ameerpet",
 "Ameerpet, Hyderabad 500016", "Hyderabad - 500 016", "pincode 500016", "12 Baker Street", "London SW1A 1AA",
 "card 4111 "+"1111 1111 1111", "card 5500-0000-0000-0004", "Door No 7, Main Cross",
 "గాంధీ వీధి 12", "गली नंबर 5, नेहरू नगर",
]
PUBLIC = [  # the second read's ordinary sentences (25 Dec): the zeros and counts the brain must report
 "Tab Lifeboat with 0 errors today", "sales desk: only 0 orders", "tests ran with 0 failed", "from 0 visits to 12",
 "reached 100000 visitors", "limit 128000 tokens", "M15 5th candle", "H1 2nd half", "B4 1st draft", "plot 3 charts",
 "house 2 of the game", "survey 5 people", "password is required", "the token was refreshed", "API key is configured",
 "bank holiday 2026-12-25", "backtest 2018 2026 0101", "secret is not a secret (#281)", "one-line passphrase fields",
 "run 51748632132 failed on 2026-12-25", "PR 349 merged as 4e70bb6", "43 jobs, 18 late, 952 MB free",
 "llama.cpp v1.2.0 build", "Akhil said Yes to merge PR 349", "the account page shows 3 open items",
 "passport photo sizes for 40 countries", "pan card photo tool", "token: none needed", "PS-316-NEXT: add 12 sizes",
 "price 499 for 30 days", "build 20261214.36", "10,000 neurons a day", "commit e67d6206fd6cb7e838cf23c891ac280538468301",
 "5:35 AM IST on 26 Dec", "2 tries and 2 skill versions", "tests 12 of 12 pass", "ram 952 MB, swap 2047 MB",
 "₹199 kit, $4.99 abroad", "port 5678 on the server", "v2.6 on the demo", "TGPSC Group 2 syllabus 2026",
 "cron 47 4,7 * * 1-5", "PR 330 and PR 332", "the main street of the app", "1,234 users", "upi payments page copy",
 "secret santa campaign", "OTP login screen", "pin the tab", "map story order 15 minutes", "run id 160091362982",
 "session cse_01CYFoi2iku6dDSu9hXFCAnG", "model gemma-4-26b-a4b-it", "SC2015 lint", "gold 2018-2026 backtest",
 "17:50 IST", "Rs 4,999", "UDYAM-TS-02-0382711", "kalpalabs21-21 store id"]


class Private(unittest.TestCase):
    def test_each_kind_is_found_and_masked(self):
        for text in PRIVATE:
            self.assertTrue(P.found(text), text)
            self.assertEqual(P.found(P.mask(text)), [], text)
            self.assertLess(sum(ch.isdigit() for ch in P.mask(text)), 6, text)  # no number half left behind

    def test_run_ids_dates_and_counts_pass(self):
        for text in PUBLIC:
            self.assertEqual(P.found(text), [], text)
            self.assertEqual(P.mask(text), text)

    def test_the_open_work_list_refuses_every_kind(self):
        ok = {"id": "j1", "title": "a job", "next": ["one step"], "waits": "claude", "status": "open"}
        self.assertEqual(W.problems(ok, W.HERE), [])
        for text in PRIVATE:
            self.assertTrue([p for p in W.problems({**ok, "next": [text]}, W.HERE) if "public" in p], text)
            self.assertTrue([p for p in W.problems({**ok, "title": text}, W.HERE) if "public" in p], text)
            self.assertTrue(T.problems({"id": "j1", "title": "a job", "next": [text], "waits": "claude"}), text)  # the brain's own door

    def test_the_record_writes_none_of_them(self):
        b, gh = brain()
        b.st.dir = tempfile.mkdtemp()
        files = {f"p{i}.json": {"title": f"job {i}: {t}", "waits": "akhil", "status": "open", "next": [t], "touched": "2026-12-25T07:00:00Z"}
                 for i, t in enumerate(PRIVATE)}
        gh.table[2] = ("GET", r"/contents\?ref=open-work", (200, [{"name": n, "sha": n} for n in files]))
        gh.table[3] = ("GET", r"/contents/[\w.-]+\?ref=open-work",
                       lambda _: (200, json.dumps(files[gh.calls[-1][1].rsplit("/", 1)[1].split("?")[0]])))
        with mock.patch.object(record, "now_utc", lambda: NOW):
            got = record.collect(b, NOW)
            shown = "\n".join(record.recent(b, 48, now=NOW))
        self.assertEqual(got["waiting on Akhil"], len(PRIVATE))  # every job that waits for him is recorded
        with open(record.path(b, "2026-12-25"), encoding="utf-8") as fh:
            written = fh.read()
        for row in written.splitlines():
            r = json.loads(row)
            self.assertEqual(P.found(" ".join(str(r.get(k, "")) for k in ("what", "who", "next"))), [], row)
        self.assertEqual(P.found(shown), [], shown)
        self.assertIn("waits for Akhil: job 0", written)
        self.assertIn("step on job 0", written)  # each save is a step

    def test_waiting_is_not_read_when_the_list_is_not_and_a_tapped_card_drops_out(self):
        b, gh = brain()
        gh.table[2] = ("GET", r"/contents\?ref=open-work", (502, {}))
        b.st.d["approvals"]["m400-1"] = {"kind": "merge", "target": 400, "status": "waiting", "created": "2026-12-25T07:00:00Z",
                                         "expires": "2026-12-26T07:00:00Z"}
        with mock.patch.object(record, "now_utc", lambda: NOW):
            got = record.collect(b, NOW)
            self.assertTrue(str(got["waiting on Akhil"]).startswith("not read"))
            self.assertIn("waits for Akhil's tap: merge 400", "\n".join(record.recent(b, 48, now=NOW)))
            b.st.d["approvals"]["m400-1"].update(status="done", by="1", at="2026-12-25T07:30:00Z")
            self.assertNotIn("waits for Akhil's tap: merge 400", "\n".join(record.recent(b, 48, now=NOW)))


class Speed(unittest.TestCase):
    def test_long_text_is_checked_quickly(self):
        import time
        for x in ("a." * 20000, "a" * 40000, "1 " * 20000, "a at " * 8000, "Ab1-" * 10000):
            t = time.time()
            P.mask(x), P.found(x)
            self.assertLess(time.time() - t, 2, x[:8])


class FixedFields(unittest.TestCase):
    def test_a_brain_job_has_only_fields_our_code_writes(self):
        import types
        saved, keep = [], T.change
        self.addCleanup(setattr, T, "change", keep)
        T.change = lambda path, branch, fn, msg: saved.append(fn(None)) or saved[-1]
        with self.assertRaises(SystemExit):  # an id made of his words is refused
            T.add(types.SimpleNamespace(id="call-ravi-about-rent", waits="claude", world=""))
        T.add(types.SimpleNamespace(id="akhil-1225-184500", waits="claude", world=""))
        self.assertEqual(saved[-1]["title"], "Job from Akhil (akhil-1225-184500); his words stay on the brain's server")


if __name__ == "__main__":
    unittest.main()
