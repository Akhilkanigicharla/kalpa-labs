"""Tests for amazon_direct.py (Amazon straight through Akhil's Associates tag, 23 Dec 2026). Offline: no network."""
import unittest
from datetime import date, datetime

import amazon_direct
import channel
import picker
import post

DAY = date(2026, 12, 15)
PAGE = {"id": "todays-deals", "url": "https://www.amazon.in/deals", "title_en": "Amazon Today's Deals",
        "title_te": "అమెజాన్ నేటి డీల్స్ పేజీ"}


def cfg(pages=None, direct=True):
    amazon = {"domain": "amazon.in", "store": "Amazon", "name_te": "అమెజాన్"}
    if direct:
        amazon["direct"] = "amazon-associates"
    return {"stores": {"Amazon": amazon}, "amazon_pages": [PAGE] if pages is None else pages}


def pick(env=None, c=None):
    log = []
    return amazon_direct.pick(DAY, {} if env is None else env, out=log.append, cfg=cfg() if c is None else c), log


class Picking(unittest.TestCase):
    def test_page_with_our_tag_and_no_cuelinks_key(self):
        got, log = pick()
        self.assertEqual(len(got), 1)
        d = got[0]
        self.assertEqual(d["link"], "https://www.amazon.in/deals?tag=kalpalabs21-21")
        self.assertEqual((d["id"], d["kind"], d["source"], d["priority"], d["repost_after_days"]),
                         ("amz-todays-deals-20261215", "offer", "amazon-direct", 1, 3))
        self.assertEqual(log, [])

    def test_off_switch_and_not_direct(self):
        self.assertEqual(pick(env={"DEALS_AUTO": "off"})[0], [])
        self.assertEqual(pick(c=cfg(direct=False))[0], [])

    def test_bad_pages_refused(self):
        for bad in ({**PAGE, "url": "https://amzn.to/abc"}, {**PAGE, "url": "https://www.amazon.in/deals?tag=other-21"},
                    {**PAGE, "url": "http://www.amazon.in/deals"}, {**PAGE, "url": "https://www.amazon.in.evil.com/deals"},
                    {**PAGE, "title_en": "Up to 90% off today"}, {**PAGE, "title_te": "Amazon deals"},
                    {**PAGE, "id": "Bad Id"}):
            got, log = pick(c=cfg([bad]))
            self.assertEqual(got, [], bad)
            self.assertTrue(any("no usable amazon_pages" in x for x in log))

    def test_rotates_by_day(self):
        two = [PAGE, {**PAGE, "id": "other", "url": "https://www.amazon.in/gp/goldbox"}]
        ids = {amazon_direct.pick(date(2026, 12, n), {}, out=lambda _: None, cfg=cfg(two))[0]["id"][:9] for n in (15, 16)}
        self.assertEqual(len(ids), 2)

    def test_live_config_is_valid_and_cuelinks_picker_skips_amazon(self):
        c = picker.load_config()
        self.assertEqual(c["stores"]["Amazon"].get("direct"), "amazon-associates")
        self.assertTrue(c["amazon_pages"])
        for p in c["amazon_pages"]:
            self.assertEqual(amazon_direct.page_problem(p), "", p)
        self.assertEqual(len(amazon_direct.pick(DAY, {}, out=lambda _: None)), 1)
        log = []
        picker.auto_deals(DAY, {"CUELINKS_API_KEY": "k"}, out=log.append, get=lambda *a, **k: (404, None),
                          cfg={"stores": {"Amazon": c["stores"]["Amazon"]}}, cache={}, rates={}, save=False)
        self.assertTrue(any(x.startswith("PICKER Amazon: skipped (not through Cuelinks") for x in log))


class Posting(unittest.TestCase):
    NOW = datetime(2026, 12, 15, 9, 0, tzinfo=post.IST)

    def test_post_has_tag_statement_and_no_claims(self):
        msg = channel.build(pick()[0][0], self.NOW)
        self.assertIn("https://www.amazon.in/deals?tag=kalpalabs21-21", msg)
        self.assertIn("As an Amazon Associate I earn from qualifying purchases.", msg)
        self.assertIn("#ad", msg.splitlines()[0])
        self.assertNotIn("utm_", msg)
        self.assertIn("we did not check item prices", msg)
        self.assertNotRegex(msg, r"\d+\s*%|₹")

    def test_gate_refuses_two_tags_or_other_host(self):
        d = pick()[0][0]
        for link in ("https://www.amazon.in/deals?tag=a-21&tag=b-21",
                     "https://linksredirect.com/?url=https%3A%2F%2Fwww.amazon.in%2Fdeals"):
            with self.assertRaises(post.GateError):
                channel.build({**d, "link": link}, self.NOW)

    def test_repeats_only_after_repost_window(self):
        d = pick()[0][0]
        state = channel.new_state()
        state["posted"].append({"id": "amz-todays-deals-20261214", "url": channel.normalise(d["link"]), "kind": "offer",
                                "slot": "2026-12-14 09:00", "at": "2026-12-14T09:00:00+05:30"})
        self.assertFalse(channel._eligible(d, state, self.NOW, True, set()))
        later = {**d, "id": "amz-todays-deals-20261217", "date": "2026-12-17"}
        self.assertTrue(channel._eligible(later, state, datetime(2026, 12, 17, 9, 0, tzinfo=post.IST), True, set()))

    def test_ranked_first_in_its_day(self):
        d = pick()[0][0]
        other = {"id": "x", "kind": "offer", "store": "boAt", "date": DAY.isoformat(), "priority": 0}
        self.assertEqual(channel._ranked([other, d], DAY)[0]["id"], d["id"])


if __name__ == "__main__":
    unittest.main()
