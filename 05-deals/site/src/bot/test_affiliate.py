"""affiliate.py: product page -> affiliate link by code (Cuelinks API v3), checked to land on the same product.
All offline: the HTTP calls are fakes. The dummy key must never appear in any output."""
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import affiliate as af  # noqa: E402

KEY = "dummy-key-0000-do-not-print"
ENV = {"CUELINKS_API_KEY": KEY, "CUELINKS_CHANNEL_ID": "123"}
PAGE = "https://www.flipkart.com/prestige-judge-classic-ace-3-l-pressure-cooker/p/itm171b57ec256ae?pid=PRCH7NYSVZMHKZGG"
SHORT = "https://fkrt.clnk.in/xY7z"
TRACK = "https://linksredirect.com/?cid=456&source=api&url=https%3A%2F%2Fwww.flipkart.com%2Fx%2Fp%2Fitm171b57ec256ae"


def fake_post(affiliated=True, short=True, calls=None):
    def post(url, body, headers):
        if calls is not None:
            calls.append((url, body, headers))
        data = {"tracking_url": TRACK, "affiliated": affiliated, "original_url": body["url"]}
        if short:
            data["short_url"] = SHORT
        return {"data": data}
    return post


def hops(chain):
    """chain: url -> next url (None = arrived)."""
    return lambda url: chain.get(url)


GOOD = hops({SHORT: TRACK, TRACK: "https://www.flipkart.com/prestige-judge/p/itm171b57ec256ae?pid=PRCH7NYSVZMHKZGG&affid=kalpa"})
WRONG = hops({SHORT: TRACK, TRACK: "https://www.flipkart.com/some-other-thing/p/itm000000000000?pid=OTHERPID00000000"})


class Convert(unittest.TestCase):
    def test_request_shape_and_secret_only_in_header(self):
        calls = []
        self.assertEqual(af.convert(PAGE, ENV, fake_post(calls=calls)), SHORT)
        url, body, headers = calls[0]
        self.assertEqual(url, "https://developers.cuelinks.com/pub_api/v3/links/convert")
        self.assertEqual(headers["Authorization"], f"Token {KEY}")
        self.assertEqual(body["url"], PAGE)
        self.assertEqual(body["channel_id"], 123)
        self.assertTrue(body["shorten"])
        self.assertNotIn(KEY, repr(body))

    def test_falls_back_to_tracking_url_without_short_link(self):
        self.assertEqual(af.convert(PAGE, ENV, fake_post(short=False)), TRACK)

    def test_refuses_non_earning_link_missing_key_and_bad_input(self):
        for bad in [lambda: af.convert(PAGE, ENV, fake_post(affiliated=False)),
                    lambda: af.convert(PAGE, {}, fake_post()),
                    lambda: af.convert("http://www.flipkart.com/x", ENV, fake_post()),
                    lambda: af.convert(PAGE, dict(ENV, CUELINKS_CHANNEL_ID="12;drop"), fake_post())]:
            with self.assertRaises(af.LinkError) as c:
                bad()
            self.assertNotIn(KEY, str(c.exception))


class LandsOn(unittest.TestCase):
    def test_same_product_via_redirects(self):
        self.assertTrue(af.lands_on(SHORT, PAGE, GOOD))

    def test_other_product_or_dead_end(self):
        self.assertFalse(af.lands_on(SHORT, PAGE, WRONG))
        self.assertFalse(af.lands_on(SHORT, PAGE, hops({})))

    def test_amazon_asin_match(self):
        page = "https://www.amazon.in/Some-Thing/dp/B0ABCDEF12"
        self.assertTrue(af.lands_on("https://amzn.to/x", page, hops({"https://amzn.to/x": "https://www.amazon.in/dp/B0ABCDEF12?tag=k-21"})))

    def test_next_hop_blocks_non_https_and_private_ips(self):
        for bad in ("http://www.flipkart.com/x", "https://127.0.0.1/admin", "https://169.254.169.254/latest/meta-data/"):
            with self.assertRaises(af.LinkError):
                af._next_hop(bad)


class FillLinks(unittest.TestCase):
    def deals(self):
        return [{"id": "cooker", "kind": "product", "product_page": PAGE, "link": "[EarnKaro profit link]"},
                {"id": "typed", "kind": "product", "link": "https://ekaro.in/enkr2026abc"}]

    def run_fill(self, env, post=None, hop=GOOD):
        buf = io.StringIO()
        with redirect_stdout(buf):
            out = af.fill_links(self.deals(), env, post=post or fake_post(), hop=hop)
        return out, buf.getvalue()

    def test_makes_and_checks_link_keeps_typed_ones(self):
        out, log = self.run_fill(ENV)
        self.assertEqual([d["link"] for d in out], [SHORT, "https://ekaro.in/enkr2026abc"])
        self.assertEqual(out[0]["link_made_by"], "cuelinks-api")
        self.assertNotIn(KEY, log)

    def test_no_key_skips_only_deals_that_need_a_link(self):
        out, log = self.run_fill({})
        self.assertEqual([d["id"] for d in out], ["typed"])
        self.assertIn("no CUELINKS_API_KEY", log)

    def test_wrong_product_or_refusal_skips_that_deal_without_leaking_key(self):
        for post, hop in [(fake_post(), WRONG), (fake_post(affiliated=False), GOOD)]:
            out, log = self.run_fill(ENV, post, hop)
            self.assertEqual([d["id"] for d in out], ["typed"])
            self.assertIn("WARNING cooker", log)
            self.assertNotIn(KEY, log)



class OneTimeCheck(unittest.TestCase):
    def test_check_reports_without_the_key(self):
        lines = []
        self.assertEqual(af.check(PAGE, ENV, lines.append, fake_post(), GOOD), 0)
        self.assertEqual(af.check(PAGE, ENV, lines.append, fake_post(), WRONG), 1)
        self.assertEqual(af.check(PAGE, ENV, lines.append, fake_post(affiliated=False), GOOD), 1)
        self.assertEqual(af.check(PAGE, {}, lines.append, fake_post(), GOOD), 1)
        self.assertNotIn(KEY, "\n".join(lines))


class ChannelDefault(unittest.TestCase):
    def test_links_are_made_for_the_telegram_channel_by_default(self):
        calls = []
        af.convert(PAGE, {"CUELINKS_API_KEY": KEY}, fake_post(calls=calls))
        self.assertEqual(calls[0][1]["channel_id"], 342231)


class Stores(unittest.TestCase):
    """13 Dec 2026: only stores whose Cuelinks page allows Telegram get links; Amazon links are never shortened."""

    def test_stores_that_forbid_telegram_or_are_unchecked_get_no_link(self):
        for page in ["https://www.myntra.com/tshirts/roadster/roadster-men-tshirt/12345678/buy",
                     "https://www.ajio.com/x/p/469581234_blue", "https://www.nykaa.com/lakme-kajal/p/123456",
                     "https://www.meesho.com/saree/p/2abcd", "https://evil.example/www.flipkart.com/p/itm1"]:
            with self.subTest(page=page), self.assertRaises(af.LinkError) as c:
                af.convert(page, ENV, fake_post())
            self.assertNotIn(KEY, str(c.exception))

    def test_amazon_link_is_never_shortened(self):
        calls = []
        link = af.convert("https://www.amazon.in/dp/B0CHX1W1XY", ENV, fake_post(calls=calls))
        self.assertFalse(calls[0][1]["shorten"])
        self.assertEqual(link, TRACK)

    def test_new_stores_get_links_and_match_their_product(self):
        cases = {
            "https://www.tatacliq.com/apple-airpods/p-mp000000017623722": "https://www.tatacliq.com/x/p-mp000000017623722?cid=k",
            "https://www.boat-lifestyle.com/products/airdopes-141": "https://www.boat-lifestyle.com/products/airdopes-141?utm_source=cue",
        }
        for page, landing in cases.items():
            with self.subTest(page=page):
                self.assertEqual(af.convert(page, ENV, fake_post()), SHORT)
                self.assertTrue(af.lands_on(SHORT, page, hops({SHORT: TRACK, TRACK: landing})))
                self.assertFalse(af.lands_on(SHORT, page, hops({SHORT: TRACK, TRACK: landing.replace("17623722", "1").replace("141", "131")})))

    def test_every_listed_store_host_is_allowed_by_the_post_gate(self):
        import post
        for store, rule in af.STORES.items():
            if rule["telegram"]:
                self.assertEqual(post.link_problem(f"https://www.{store}/p/x"), "", store)

class AmazonAssociates(unittest.TestCase):
    PAGE = "https://www.amazon.in/boAt-Airdopes-141/dp/B09N3ZNHTY/ref=sr_1_3?keywords=boat&th=1"

    def test_tagged_dp_link(self):
        self.assertEqual(af.amazon_link(self.PAGE, {}), "https://www.amazon.in/dp/B09N3ZNHTY/?tag=kalpalabs21-21")
        self.assertEqual(af.amazon_link("https://amazon.in/gp/product/B0ABCDEFGH", {}),
                         "https://www.amazon.in/dp/B0ABCDEFGH/?tag=kalpalabs21-21")

    def test_bad_pages_and_tags(self):
        for page in ("http://www.amazon.in/dp/B09N3ZNHTY", "https://www.amazon.com/dp/B09N3ZNHTY",
                     "https://www.amazon.in/s?k=boat", "https://evil.example/amazon.in/dp/B09N3ZNHTY"):
            with self.assertRaises(af.LinkError, msg=page):
                af.amazon_link(page, {})
        with self.assertRaises(af.LinkError):
            af.amazon_link(self.PAGE, {"AMAZON_ASSOCIATE_TAG": "kalpa&x=1"})

    def test_fill_links_without_cuelinks_or_network(self):
        out = []
        got = af.fill_links([{"id": "a1", "product_page": self.PAGE}, {"id": "f1", "product_page": "https://www.flipkart.com/x/p/itm1"}],
                            {}, out=out.append, post=lambda *a: 1 / 0, hop=lambda u: 1 / 0)
        self.assertEqual([d["id"] for d in got], ["a1"])
        self.assertEqual(got[0]["link"], "https://www.amazon.in/dp/B09N3ZNHTY/?tag=kalpalabs21-21")
        self.assertEqual(got[0]["link_made_by"], "amazon-associates")


    def test_store_id_is_akhils_real_one_everywhere(self):
        # Akhil, 22 Dec 2026: the store ID is kalpalabs21-21; the old form earned nothing, so it must not come back anywhere
        self.assertEqual(af.AMAZON_TAG, "kalpalabs21-21")
        import pathlib, subprocess
        root = pathlib.Path(__file__).resolve().parents[4]
        old = "kalpalabs" + "-21"
        hits = subprocess.run(["git", "grep", "-l", "-w", old], cwd=root, capture_output=True, text=True).stdout.split()
        self.assertEqual(hits, [], f"old Amazon store ID still in: {hits}")


if __name__ == "__main__":
    unittest.main()
