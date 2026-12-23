"""Tests for the daily deals picker (picker.py, offers.py) and offer posts in channel.py. Offline: no network."""
import unittest
from datetime import date, datetime

import channel
import offers
import picker
import post

DAY = date(2026, 12, 15)
CFG = {"stores": {"boAt": {"campaign_id": 4232, "domain": "boat-lifestyle.com", "store": "boAt", "name_te": "బోట్"},
                  "Amazon": {"campaign_id": 817, "domain": "amazon.in", "store": "Amazon", "name_te": "అమెజాన్"},
                  "Tata CLiQ": {"campaign_id": 2588, "domain": "tatacliq.com", "store": "Tata CLiQ", "name_te": "టాటా క్లిక్"}},
       "per_day": 3, "per_store_max": 2, "max_price": 15000}
RATES = {"stores": {"boat": {"other": 7.2}, "tata cliq": {"other": 3.6}}}


def offer(i, title, start="2026-12-10", end="2026-12-31", link=None, coupon=None, desc=""):
    return {"id": i, "title": title, "description": desc, "start_date": start, "end_date": end, "coupon_code": coupon,
            "tracking_url": link or f"https://linksredirect.com/?cid=342231&source=api&oid={i}", "campaign_id": 0}


FEED = {4232: {"deal": [offer(1, "Up to 60% Off on boAt Earbuds"), offer(2, "Harry Potter boAt Gear Is Here"),
                        offer(3, "Sailor Play Headphones at a Cool Price of Rs. 1599!")],
               "coupon": [offer(4, "Extra 10% Off on Smartwatches", coupon="BOAT10")]},
        2588: {"deal": [offer(5, "Up to 70% Off on Puma Apparel & Footwear"),
                        offer(6, "Tissot Watches Starting at Rs. 29,999"),
                        offer(7, "Hurry! Last chance: Up to 50% Off on Casio"),
                        offer(8, "Up to 40% Off on Bags", end="2026-12-15")], "coupon": []},
        817: {"deal": [offer(9, "Up to 80% Off on Amazon Fashion")], "coupon": []}}
ACCESS = {4232: "open", 2588: "approved", 817: "pending"}


def fake_get(path, key, params=None):
    if path.startswith("/campaigns/"):
        return 200, {"data": {"access_status": ACCESS[int(path.rsplit("/", 1)[1])]}}
    if path == "/offers":
        rows = FEED[params["campaign_id"]][params["offer_type"]]
        return 200, {"data": rows if params["page"] == 1 else [], "meta": {"next_page": None}}
    return 404, None


def hop_to(store_host):
    return lambda url: None if store_host in url else f"https://www.{store_host}/x"


def good_chat(url, key, model, text, env):
    en = text.rsplit("Title: ", 1)[1]
    m = picker.UPTO.search(en)
    return f"బోట్ ఇయర్‌బడ్స్‌పై {m.group(1)}% వరకు తగ్గింపు" if m else "బోట్ కొత్త కలెక్షన్ వచ్చేసింది"


def bad_chat(url, key, model, text, env):
    return "బోట్ ఇయర్‌బడ్స్ ₹999 కే, త్వరపడండి!"


ENV = {"CUELINKS_API_KEY": "k", "GROQ_API_KEY": "g"}


def hop_any(url):  # boAt and Tata CLiQ links both land on their store
    if "boat-lifestyle.com" in url or "tatacliq.com" in url:
        return None
    return "https://www.boat-lifestyle.com/p" if any(f"oid={n}" in url for n in (1, 2, 3, 4)) else "https://www.tatacliq.com/p"


def no_short(url, body, headers):  # Cuelinks convert unavailable: the long tracking link is kept
    raise picker.affiliate.LinkError("Cuelinks not reachable (URLError)")


def run(env=ENV, chat=good_chat, hop=hop_any, cfg=CFG, cache=None, post=no_short):
    log = []
    got = picker.auto_deals(DAY, env, out=log.append, get=fake_get, chat=chat, hop=hop, cfg=cfg,
                            cache={} if cache is None else cache, rates=RATES, save=False, post=post)
    return got, log


class ShortLinks(unittest.TestCase):
    """17 Dec 2026: Akhil found the long tracking links fishy; store-allowed offers get Cuelinks' own short link."""

    @staticmethod
    def short_ok(url, body, headers):
        slug = "boat" if "boat-lifestyle" in body["url"] else "tcq"
        return {"data": {"affiliated": True, "tracking_url": "https://linksredirect.com/?x=1",
                         "short_url": f"https://{slug}.clnk.in/Ab12"}}

    def test_short_link_used_when_it_reaches_the_store(self):
        hop = lambda u: "https://www.boat-lifestyle.com/p" if "boat.clnk.in" in u else ("https://www.tatacliq.com/p" if "tcq.clnk.in" in u else hop_any(u))
        got, log = run(post=self.short_ok, hop=hop)
        self.assertTrue(got)
        for d in got:
            self.assertRegex(d["link"], r"^https://[a-z]+\.clnk\.in/Ab12$")
            self.assertIn("linksredirect.com", d["tracking_url"], "long link kept on record")

    def test_kalpa_go_link_used_once_the_site_serves_it(self):
        def hop(u):
            if u.startswith("https://kalpalabs.dpdns.org/go/"):
                return "https://clnk.in/" + u.rsplit("/", 1)[1]
            if "clnk.in/" in u:
                return "https://www.boat-lifestyle.com/p" if "boat" in u or u.endswith("Ab12") else "https://www.tatacliq.com/p"
            return hop_any(u)
        short = lambda url, body, headers: {"data": {"affiliated": True, "short_url": "https://clnk.in/Ab12"}}
        got, log = run(post=short, hop=hop)
        self.assertTrue(got)
        self.assertTrue(any(d["link"] == "https://kalpalabs.dpdns.org/go/Ab12" for d in got), [d["link"] for d in got])

    def test_kalpa_go_link_not_used_before_the_site_serves_it(self):
        def hop(u):
            if u.startswith("https://kalpalabs.dpdns.org/"):
                return None  # 404 page: no redirect yet
            if "clnk.in/" in u:
                return "https://www.boat-lifestyle.com/p"
            return hop_any(u)
        short = lambda url, body, headers: {"data": {"affiliated": True, "short_url": "https://clnk.in/Ab12"}}
        got, log = run(post=short, hop=hop)
        self.assertTrue(all("kalpalabs" not in d["link"] for d in got))
        self.assertTrue(any("not live yet" in x for x in log))

    def test_kalpa_link_shape(self):
        k = picker.affiliate.kalpa_link
        self.assertEqual(k("https://clnk.in/E8g3"), "https://kalpalabs.dpdns.org/go/E8g3")
        for bad in ("https://evil.clnk.in/E8g3", "http://clnk.in/E8g3", "https://clnk.in/E8g3?x=1", "https://clnk.in/a/b",
                    "https://bit.ly/E8g3"):
            self.assertEqual(k(bad), "", bad)

    def test_short_link_that_lands_elsewhere_is_dropped(self):
        hop = lambda u: "https://evil.example.com/" if ".clnk.in" in u else (None if "evil." in u else hop_any(u))
        got, log = run(post=self.short_ok, hop=hop)
        self.assertTrue(got)
        self.assertTrue(all("linksredirect.com" in d["link"] for d in got))
        self.assertTrue(any("long link kept" in x for x in log))

    def test_no_short_link_for_amazon(self):
        with self.assertRaises(picker.affiliate.LinkError):
            picker.affiliate.short_link("https://linksredirect.com/?cid=1&url=https%3A%2F%2Fwww.amazon.in%2Fdp%2FB0X", ENV,
                                        post=self.short_ok)

    def test_public_shorteners_refused(self):
        bad = lambda url, body, headers: {"data": {"affiliated": True, "short_url": "https://bit.ly/x"}}
        with self.assertRaises(picker.affiliate.LinkError):
            picker.affiliate.short_link("https://linksredirect.com/?url=https%3A%2F%2Fwww.boat-lifestyle.com%2Fc", ENV, post=bad)


class TitleRules(unittest.TestCase):
    def test_good_telugu(self):
        self.assertEqual(picker.title_ok("Puma దుస్తులపై 70% వరకు తగ్గింపు", "Up to 70% Off on Puma"), "")

    def test_number_not_in_store_title(self):
        self.assertIn("not in the store", picker.title_ok("Puma దుస్తులపై 80% వరకు తగ్గింపు", "Up to 70% Off on Puma"))

    def test_price_and_urgency_refused(self):
        self.assertTrue(picker.title_ok("బోట్ ఇయర్‌బడ్స్ ₹999 కే", "boAt at Rs 999"))
        self.assertTrue(picker.title_ok("బోట్ ఆఫర్, త్వరపడండి", "boAt offer"))
        self.assertTrue(picker.title_ok("బోట్ ఉచిత డెలివరీ ఆఫర్", "boAt free delivery"))

    def test_number_must_be_percent(self):
        self.assertIn("percent", picker.title_ok("బోట్ 60 రోజుల ఆఫర్ ఇక్కడ", "boAt 60 day offer"))

    def test_english_only_refused(self):
        self.assertEqual(picker.title_ok("Up to 70% Off on Puma", "Up to 70% Off on Puma"), "not Telugu")

    def test_template_passes_rules(self):
        for en in ("Up to 70% Off on Puma", "Harry Potter boAt Gear"):
            self.assertEqual(picker.title_ok(picker.template_title(en, "బోట్"), en), "")


class Picking(unittest.TestCase):
    def test_picks_only_honest_offers_from_open_stores(self):
        got, log = run()
        ids = [d["offer_id"] for d in got]
        self.assertNotIn(3, [d["offer_id"] for d in got if "Rs" in d["title_en"]])  # price phrase cut from titles
        self.assertNotIn(6, ids)  # luxury, starts above max_price
        self.assertNotIn(7, ids)  # urgency words
        self.assertNotIn(8, ids)  # ends on the post day
        self.assertNotIn(9, ids)  # Amazon access pending
        self.assertTrue(any(x.startswith("PICKER Amazon: skipped") for x in log))
        self.assertEqual(sum(1 for d in got if d["store"] == "boAt"), 2)  # per_store_max
        self.assertIn(5, ids)

    def test_deal_shape(self):
        d = run()[0][0]
        self.assertEqual(d["kind"], "offer")
        self.assertEqual(d["source"], "cuelinks-offers")
        self.assertTrue(d["id"].endswith("-20261215"))
        self.assertTrue(d["link"].startswith("https://linksredirect.com/"))

    def test_bad_model_answer_falls_back_to_template(self):
        got, _ = run(chat=bad_chat)
        self.assertTrue(all(d["writer"] == "template" for d in got))
        self.assertTrue(all(picker.title_ok(d["title_te"], d["title_en"]) == "" for d in got))

    def test_no_model_keys_uses_template(self):
        got, _ = run(env={"CUELINKS_API_KEY": "k"})
        self.assertTrue(got and all(d["writer"] == "template" for d in got))

    def test_link_must_reach_the_store(self):
        got, log = run(hop=lambda url: "https://evil.example/x" if "evil" not in url else None)
        self.assertEqual(got, [])
        self.assertTrue(any("does not reach" in x for x in log))

    def test_off_switch_and_no_key(self):
        self.assertEqual(run(env={"CUELINKS_API_KEY": "k", "DEALS_AUTO": "off"})[0], [])
        self.assertEqual(run(env={})[0], [])

    def test_cache_reused_without_calling_model(self):
        cache = {}
        run(cache=cache)
        self.assertTrue(cache)
        calls = []
        run(chat=lambda *a: calls.append(1) or "x", cache=cache)
        self.assertEqual(calls, [])

    def test_feed_errors_never_raise(self):
        def broken(path, key, params=None):
            return (200, {"data": {"access_status": "open"}}) if path.startswith("/campaigns/") else (403, None)
        log = []
        got = picker.auto_deals(DAY, ENV, out=log.append, get=broken, chat=good_chat, hop=hop_any, cfg=CFG, cache={},
                                rates=RATES, save=False, post=no_short)
        self.assertEqual(got, [])
        self.assertTrue(any("read:offers" in x for x in log))


class LinksAndTitles(unittest.TestCase):
    def test_price_phrase_cut(self):
        self.assertEqual(picker.clean_title("Boat Sailor Play Headphones for Kids at a Cool Price of Rs. 1599!"),
                         "Boat Sailor Play Headphones for Kids!")
        self.assertEqual(picker.clean_title("Rs. 499 only"), "")
        self.assertEqual(picker.clean_title("Unlock Rs. 1000 Off on Premium Boat Audio Gear"),
                         "Unlock Rs. 1000 Off on Premium Boat Audio Gear")  # a discount amount stays

    def test_rupee_discount_in_telugu(self):
        en = "Unlock Rs. 1000 Off on Premium Boat Audio Gear"
        self.assertFalse(picker.has_price(en))
        self.assertEqual(picker.title_ok("ప్రీమియం Boat ఆడియో గేర్‌పై రూ.1000 తగ్గింపు", en), "")
        self.assertTrue(picker.title_ok("ప్రీమియం Boat ఆడియో గేర్‌పై 1000 తగ్గింపు", en))
        self.assertTrue(picker.title_ok("Boat గేర్‌పై రూ.2000 తగ్గింపు", en))
        self.assertEqual(picker.template_title(en, "బోట్"), "బోట్ ఆఫర్: రూ.1000 తగ్గింపు")
        self.assertTrue(picker.has_price("Earbuds at Rs. 999 with Rs. 100 off"))

    def test_our_channel_and_store_only(self):
        ok = "https://linksredirect.com/?cid=342231&source=api&url=https%3A%2F%2Fwww.tatacliq.com%2Fpuma"
        self.assertEqual(picker.our_link(ok, "tatacliq.com", "342231"), "")
        self.assertIn("not ours", picker.our_link(ok.replace("342231", "342227"), "tatacliq.com", "342231"))
        self.assertIn("not tatacliq.com", picker.our_link(ok.replace("tatacliq.com", "evil.example"), "tatacliq.com", "342231"))
        self.assertTrue(picker.lands_on_store(ok, "tatacliq.com", hop=lambda u: 1 / 0))  # url= part, no request

    def test_feed_asked_for_our_channel(self):
        seen = []
        offers.fetch(4232, "k", DAY, lambda p, k, q=None: seen.append(q) or (200, {"data": [], "meta": {}}), "deal", "342231")
        self.assertEqual(seen[0]["channel_id"], "342231")


class OfferPosts(unittest.TestCase):
    def deal(self, **kw):
        d = {"id": "cl5-20261215", "kind": "offer", "date": "2026-12-15", "store": "Tata CLiQ", "source": "cuelinks-offers",
             "title_te": "Puma దుస్తులపై 70% వరకు తగ్గింపు", "title_en": "Up to 70% Off on Puma Apparel & Footwear",
             "valid_until": "2026-12-31", "link": "https://linksredirect.com/?cid=5&source=api", "repost_after_days": 7}
        d.update(kw)
        return d

    NOW = datetime(2026, 12, 15, 9, 0, tzinfo=post.IST)

    def test_post_has_disclosure_end_date_and_note(self):
        msg = channel.build(self.deal(), self.NOW)
        self.assertIn("#ad", "\n".join(msg.splitlines()[:2]))
        self.assertIn("31 Dec 2026", msg)
        self.assertIn("Compare the price before you buy", msg)
        self.assertNotIn("₹", msg)
        self.assertIn("'Up to' is not on every item", msg)
        flat = channel.build(self.deal(title_en="Unlock Rs. 1000 Off on Premium Boat Audio Gear",
                                       title_te="ప్రీమియం Boat ఆడియో గేర్‌పై రూ.1000 తగ్గింపు"), self.NOW)
        self.assertNotIn("Up to", flat.split("Store's offer")[1].split("http")[0].replace("Unlock", ""))

    def test_refusals(self):
        for kw in ({"title_te": "Puma 90% తగ్గింపు ఇప్పుడే"}, {"source": "own-log"},
                   {"link": "https://www.tatacliq.com/x"}, {"valid_until": "2026-12-15"}, {"title_en": ""},
                   {"coupon": "<b>"}):
            with self.assertRaises(post.GateError, msg=kw):
                channel.build(self.deal(**kw), self.NOW)

    def test_offer_can_return_after_a_week_not_before(self):
        d = self.deal(id="cl5-20261222", date="2026-12-22")
        url = channel.normalise(d["link"])
        state = channel.new_state()
        state["posted"].append({"id": "cl5-20261215", "url": url, "kind": "offer", "slot": "2026-12-15 09:00",
                                "at": "2026-12-15T09:00:00+05:30"})
        later = datetime(2026, 12, 22, 9, 0, tzinfo=post.IST)
        self.assertTrue(channel._eligible(d, state, later, True, set()))
        d2 = self.deal(id="cl5-20261218", date="2026-12-18")
        self.assertFalse(channel._eligible(d2, state, datetime(2026, 12, 18, 9, 0, tzinfo=post.IST), True, set()))

    def test_coupon_line(self):
        self.assertIn("Coupon: BOAT10", channel.build(self.deal(coupon="BOAT10"), self.NOW))

    def test_feed_probe_counts(self):
        log = []
        offers.probe({"boAt": CFG["stores"]["boAt"]}, "k", DAY, out=log.append, get=fake_get)
        self.assertTrue(any("live deal offers today: 3" in x for x in log))


class VagueLanding(unittest.TestCase):
    def test_home_and_search_pages_rank_below_a_sale_page(self):
        base = "https://linksredirect.com/?cid=342231&source=api&url="
        home = {"tracking_url": base + "https%3A%2F%2Fwww.boat-lifestyle.com%2F"}
        search = {"tracking_url": base + "https%3A%2F%2Fwww.tatacliq.com%2Fsearch%2F%3Ftext%3Dadidas"}
        sale = {"tracking_url": base + "https%3A%2F%2Fwww.boat-lifestyle.com%2Fcollections%2Fget-extra-1000-off"}
        self.assertTrue(picker.vague_landing(home))
        self.assertTrue(picker.vague_landing(search))
        self.assertFalse(picker.vague_landing(sale))


if __name__ == "__main__":
    unittest.main()


class AmazonDirect(unittest.TestCase):
    """23 Dec 2026, Akhil: "Yes, use my tag". Amazon posts go through his own Associates account, not Cuelinks."""
    PAGE = {"id": "todays-deals", "url": "https://www.amazon.in/deals", "title_en": "Amazon Today's Deals",
            "title_te": "అమెజాన్ నేటి డీల్స్ పేజీ"}

    def cfg(self, pages=None):
        c = {**CFG, "stores": {**CFG["stores"], "Amazon": {"direct": "amazon-associates", "domain": "amazon.in",
                                                            "store": "Amazon", "name_te": "అమెజాన్"}}}
        c["amazon_pages"] = [self.PAGE] if pages is None else pages
        return c

    def test_amazon_page_posted_with_our_tag_even_without_cuelinks(self):
        for env in (ENV, {}):  # no Cuelinks key needed for Amazon
            got, log = run(env=env, cfg=self.cfg())
            amz = [d for d in got if d["store"] == "Amazon"]
            self.assertEqual(len(amz), 1)
            d = amz[0]
            self.assertEqual(d["link"], "https://www.amazon.in/deals?tag=kalpalabs21-21")
            self.assertEqual(d["source"], "amazon-direct")
            self.assertEqual(d["id"], "amz-todays-deals-20261215")
            self.assertEqual(d["priority"], 1)
            self.assertFalse(any("PICKER Amazon: skipped" in x for x in log))
        self.assertEqual([d["store"] for d in run(env={}, cfg=self.cfg())[0]], ["Amazon"])

    def test_bad_pages_refused(self):
        for bad in ({**self.PAGE, "url": "https://amzn.to/abc"}, {**self.PAGE, "url": "https://www.amazon.in/deals?tag=other-21"},
                    {**self.PAGE, "url": "http://www.amazon.in/deals"}, {**self.PAGE, "url": "https://www.amazon.in.evil.com/deals"},
                    {**self.PAGE, "title_en": "Up to 90% off today"}, {**self.PAGE, "title_te": "Amazon deals"}):
            got, log = run(env={}, cfg=self.cfg([bad]))
            self.assertEqual(got, [], bad)
            self.assertTrue(any("no usable amazon_pages" in x for x in log))

    def test_off_switch_stops_amazon_too(self):
        self.assertEqual(run(env={"DEALS_AUTO": "off"}, cfg=self.cfg())[0], [])

    def test_post_has_tag_disclosure_and_no_price_claims(self):
        d = run(env={}, cfg=self.cfg())[0][0]
        msg = channel.build(d, datetime(2026, 12, 15, 9, 0, tzinfo=post.IST))
        self.assertIn("https://www.amazon.in/deals?tag=kalpalabs21-21", msg)
        self.assertIn("As an Amazon Associate I earn from qualifying purchases.", msg)
        self.assertNotIn("utm_", msg)
        self.assertIn("we did not check item prices", msg)
        self.assertNotRegex(msg.split("#ad", 1)[-1], r"\d+\s*%")
        self.assertTrue(msg.lstrip().startswith(post.DISCLOSURE.split("\n")[0][:3]))

    def test_gate_refuses_untagged_or_other_host(self):
        d = run(env={}, cfg=self.cfg())[0][0]
        now = datetime(2026, 12, 15, 9, 0, tzinfo=post.IST)
        for link in ("https://www.amazon.in/deals?tag=a-21&tag=b-21", "https://linksredirect.com/?url=https%3A%2F%2Fwww.amazon.in%2Fdeals"):
            with self.assertRaises(post.GateError):
                channel._amazon_page_lines({**d, "link": link})

    def test_live_config_page_is_valid(self):
        cfg = picker.load_config()
        self.assertEqual(cfg["stores"]["Amazon"].get("direct"), "amazon-associates")
        self.assertTrue(cfg["amazon_pages"])
        for p in cfg["amazon_pages"]:
            self.assertEqual(picker.amazon_page_problem(p), "", p)

    def test_repeats_only_after_repost_window(self):
        cfg = self.cfg()
        d = run(env={}, cfg=cfg)[0][0]
        state = channel.new_state()
        state["posted"].append({"id": "amz-todays-deals-20261214", "url": channel.normalise(d["link"]), "kind": "offer",
                                "slot": "2026-12-14 09:00", "at": "2026-12-14T09:00:00+05:30"})
        now = datetime(2026, 12, 15, 9, 0, tzinfo=post.IST)
        self.assertFalse(channel._eligible(d, state, now, True, set()))
        later = {**d, "id": "amz-todays-deals-20261217", "date": "2026-12-17"}
        self.assertTrue(channel._eligible(later, state, datetime(2026, 12, 17, 9, 0, tzinfo=post.IST), True, set()))
