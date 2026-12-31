"""Clocks in the company brain (25 Dec 2026, Akhil: "Fix the time in all the brains"; the gold brain read a clock 2-3 hours
off). Everything shown to Akhil is IST, his daily limits reset at midnight IST, and each free model's daily count resets on
its provider's own clock (Gemini: midnight Pacific; Cloudflare, OpenRouter and the rest: 00:00 UTC)."""
import unittest
from contextlib import contextmanager
from datetime import datetime, timezone
from unittest import mock

import answers, brain, company, models
from testkit import make



@contextmanager
def at(y, mo, d, h, mi):
    t = datetime(y, mo, d, h, mi, tzinfo=timezone.utc)
    with mock.patch.multiple(brain, now_utc=lambda: t), mock.patch.multiple(models, now_utc=lambda: t), \
         mock.patch.multiple(company, now_utc=lambda: t), mock.patch.multiple(answers, now_utc=lambda: t):
        yield t


class Clocks(unittest.TestCase):
    def test_provider_days(self):
        gem, cf = {"resets": "pacific"}, {}
        t = datetime(2026, 12, 25, 7, 30, tzinfo=timezone.utc)  # 13:00 IST, 23:30 on 24 Dec in California
        self.assertEqual(models.provider_day(gem, t), "2026-12-24")
        self.assertEqual(models.provider_day(cf, t), "2026-12-25")
        t = datetime(2026, 12, 25, 8, 30, tzinfo=timezone.utc)  # 14:00 IST: Gemini's new day has begun
        self.assertEqual(models.provider_day(gem, t), "2026-12-25")

    def test_each_model_resets_on_its_providers_day(self):
        b, _, _ = make()
        with at(2026, 12, 25, 7, 30):
            day = b.models._day()
            day["calls"]["gemini-3.8-flash"], day["calls"]["@cf/zai-org/glm-4.7-flash"] = 30, 40
        with at(2026, 12, 25, 8, 30):  # past midnight Pacific, before midnight UTC
            day = b.models._day()
            self.assertEqual(day["calls"]["gemini-3.8-flash"], 0)          # Gemini's free day started again
            self.assertEqual(day["calls"]["@cf/zai-org/glm-4.7-flash"], 40)  # Cloudflare's has not
        with at(2026, 12, 26, 0, 5):  # 00:05 UTC
            self.assertEqual(b.models._day()["calls"]["@cf/zai-org/glm-4.7-flash"], 0)

    def test_akhils_limits_reset_at_midnight_ist(self):
        b, _, _ = make()
        with at(2026, 12, 25, 18, 20):  # 23:50 IST on the 25th
            b.st.bump("asks")
            self.assertEqual(b.st.today("asks"), 1)
        with at(2026, 12, 25, 18, 40):  # 00:10 IST on the 26th, still the 25th in UTC
            self.assertEqual(b.st.today("asks"), 0)

    def test_the_morning_message_is_due_at_8_15_ist(self):
        b, _, _ = make()
        self.assertEqual(b.cfg["schedule_ist"]["company"], "08:15")
        self.assertFalse(b.due("company", datetime(2026, 12, 26, 2, 44, tzinfo=timezone.utc)))  # 08:14 IST
        self.assertTrue(b.due("company", datetime(2026, 12, 26, 2, 45, tzinfo=timezone.utc)))   # 08:15 IST
        b.st.d["last"]["company"] = "2026-12-26T02:45:30Z"
        self.assertFalse(b.due("company", datetime(2026, 12, 26, 14, 0, tzinfo=timezone.utc)))  # once a day
        self.assertTrue(b.due("company", datetime(2026, 12, 27, 2, 46, tzinfo=timezone.utc)))

    def test_what_he_reads_is_ist(self):
        b, _, _ = make()
        with at(2026, 12, 25, 3, 40):  # 09:10 IST
            b.log_line("test")
            self.assertEqual(b.st.d["activity"][-1]["at"], "2026-12-25 09:10 IST")
            b.st.d["asks_log"] = [{"at": "2026-12-25T03:30:00", "key": "what is pending", "a": "Two things.", "model": "m"}]
            self.assertIn("same question at 09:00 IST", b.cached("What is pending?"))


if __name__ == "__main__":
    unittest.main()
