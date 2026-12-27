"""The deal rule of 24 Dec 2026 (quality_gate.py), with the rule switched on. Run: python3 -m unittest -v test_quality_gate.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import channel
import post
import quality_gate as Q

NOW = "2026-12-26 09:05"  # a Saturday morning slot


def good(i=1, **kw):
    """A deal that passes: one product, its own page, price checked 20 minutes ago, below its usual price, end date."""
    d = {"id": f"g{i}", "kind": "product", "title_te": f"మి 20000 mAh పవర్ బ్యాంక్ {i}", "title_en": f"Mi 20000 mAh power bank {i}",
         "store": "Amazon", "link": f"https://www.amazon.in/dp/B0GOOD{i}", "price": "1499", "price_as_of": "2026-12-26 08:45",
         "valid_until": "2026-12-31", "history_source": "own-log",
         "history": [{"date": "2026-11-20", "price": 1799}, {"date": "2026-12-05", "price": 1699}, {"date": "2026-12-20", "price": 1899}]}
    d.update(kw)
    return d


class RuleOn(unittest.TestCase):
    def setUp(self):
        self.was, Q.ENFORCE = Q.ENFORCE, True
        self.now = post.parse_ist(NOW)
        self.sent, self.lines, self.state = [], [], channel.new_state()

    def tearDown(self):
        Q.ENFORCE = self.was

    def held(self, d):
        return Q.problems(d, self.now)

    def run_at(self, deals, now=NOW, link=lambda url: "ok"):
        return channel.run(deals, [], self.state, post.parse_ist(now), send=self.sent.append, check_link=link, out=self.lines.append)

    def test_a_checked_product_passes_and_posts_with_the_ad_label(self):
        self.assertEqual(self.held(good()), [])
        self.run_at([good()])
        self.assertEqual(len(self.sent), 1)
        self.assertTrue(self.sent[0].startswith(post.DISCLOSURE))
        self.assertIn("1,499", self.sent[0].replace("₹", ""))
        self.assertIn("Deal ends: 31 Dec 2026", self.sent[0])

    def test_the_second_store_price_is_shown_in_the_post(self):
        d = good(history=[], compare={"store": "Flipkart", "price": 1699, "as_of": "2026-12-26 08:50"})
        self.assertIn("Same item at Flipkart: ₹1,699", channel.build(d, self.now))

    def test_a_second_store_price_also_proves_it(self):
        d = good(history=[], compare={"store": "Flipkart", "price": 1699, "as_of": "2026-12-26 08:50"})
        self.assertEqual(self.held(d), [])

    def test_store_offers_deal_pages_and_cards_are_held(self):
        self.assertIn("not one product", " ".join(self.held({"id": "c", "kind": "credit_card", "title_te": "కార్డ్"})))
        self.assertIn("missing https link", " ".join(self.held({"id": "o", "kind": "offer", "store": "Tata CLiQ", "title_en": "Adidas sale"})))
        self.assertEqual(self.held({"id": "ok", "kind": "offer", "store": "boAt", "title_en": "boAt headphones", "link": "https://www.boat-lifestyle.com/collections/big100"}), [])

    def test_a_sale_title_or_a_list_page_is_held(self):
        self.assertIn("name one product", " ".join(self.held(good(title_en="Up to 75% off on shoes"))))
        for link in ("https://www.tatacliq.com/search/?searchCategory=all&text=adidas", "https://www.boat-lifestyle.com/collections/big100",
                     "https://www.amazon.in/deals", "https://www.amazon.in/s?k=power+bank"):
            self.assertIn("own page", " ".join(self.held(good(link=link))), link)

    def test_a_price_older_than_an_hour_or_missing_is_held(self):
        self.assertIn("within the last hour", " ".join(self.held(good(price_as_of="2026-12-26 07:59"))))
        self.assertIn("within the last hour", " ".join(self.held(good(price_as_of="2026-12-26 09:30"))))  # in the future
        self.assertIn("no price", " ".join(self.held(good(price=""))))

    def test_no_proof_or_a_price_not_below_usual_is_held(self):
        self.assertIn("no proof", " ".join(self.held(good(history=[{"date": "2026-12-20", "price": 1899}]))))
        self.assertIn("not below", " ".join(self.held(good(price="1899"))))
        old = [{"date": "2026-08-01", "price": 2999}] * 3  # older than 90 days does not count
        self.assertIn("no proof", " ".join(self.held(good(history=old))))

    def test_a_weak_second_store_price_is_held(self):
        base = {"history": []}
        self.assertIn("different store", " ".join(self.held(good(**base, compare={"store": "Amazon", "price": 1999, "as_of": "2026-12-26 08:50"}))))
        self.assertIn("not dearer", " ".join(self.held(good(**base, compare={"store": "Flipkart", "price": 1499, "as_of": "2026-12-26 08:50"}))))
        self.assertIn("within the hour", " ".join(self.held(good(**base, compare={"store": "Flipkart", "price": 1999, "as_of": "2026-12-25 20:00"}))))

    def test_no_end_date_or_ended_is_held(self):
        self.assertIn("no end date", " ".join(self.held(good(valid_until=""))))
        self.assertIn("ended", " ".join(self.held(good(valid_until="2026-12-25"))))

    def test_a_link_not_seen_working_is_held(self):
        r = self.run_at([good()], link=lambda url: "unknown")
        self.assertEqual(self.sent, [])
        self.assertEqual(r["refused"], ["g1"])

    def test_nothing_passes_means_nothing_posts(self):
        self.run_at([good(1, price_as_of="2026-12-25 09:00"), {"id": "o", "kind": "offer", "store": "boAt"}])
        self.assertEqual(self.sent, [])

    def test_same_product_or_store_offer_within_7_days_is_held_even_with_another_link(self):
        self.run_at([good(1)])
        again = good(2, title_te=good(1)["title_te"], link="https://www.amazon.in/dp/B0OTHER?ref=new-code")
        self.assertTrue(Q.repeat(again, self.state, post.parse_ist("2026-12-30 09:05")))
        same_page = good(3, title_te="మరో పేరు", link="https://www.amazon.in/dp/B0GOOD1/?tag=x&code=NEW")
        self.assertTrue(Q.repeat(same_page, self.state, post.parse_ist("2026-12-30 09:05")))
        self.assertFalse(Q.repeat(again, self.state, post.parse_ist("2027-01-03 09:05")))  # 8 days later

    def test_rule_off_only_for_the_older_tests(self):
        Q.ENFORCE = False
        self.assertEqual(Q.require({"id": "x", "kind": "offer"}, self.now), ("x", "offer"))
        self.assertFalse(Q.repeat(good(), {"posted": []}, self.now))


if __name__ == "__main__":
    unittest.main()
