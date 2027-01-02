#!/usr/bin/env python3
"""Offline tests for the marketing autopilot: no network, no secrets. python3 00-hq/marketing/autopilot/test_autopilot.py"""
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import autopilot as ap  # noqa: E402

TIP = ("Re-reading feels like work but fades fast.\n"
       "1. Close the book and write three things you remember from today's topic.\n"
       "2. Open the book and tick what you got right; circle what you missed.\n"
       "3. Tomorrow, start with the circled points before anything new.\n"
       "This recall habit beats re-reading.")
BOSS = "1905524851"


class Fake:
    """Records every HTTP call and answers like the real APIs do."""

    def __init__(self, updates=None, fail=()):
        self.calls, self.updates, self.fail, self.mid = [], list(updates or []), set(fail), 100
        self.webhook, self.member = "", {"status": "member"}
        self.tgcloud, self.taps = [], []

    def __call__(self, method, url, **kw):
        self.calls.append((method, url, kw))
        host = url.split("/")[2]
        if any(f in url for f in self.fail):
            raise RuntimeError(f"HTTP 400 from {host}: boom")
        if "api.telegram.org" in url:
            m = url.rsplit("/", 1)[-1]
            if m == "getUpdates":
                ups, self.updates = self.updates, []
                return {"ok": True, "result": ups}
            if m == "getWebhookInfo":
                return {"ok": True, "result": {"url": self.webhook}}
            if m == "getMe":
                return {"ok": True, "result": {"id": 77, "username": "Kalplabsbot"}}
            if m == "getChat":
                return {"ok": True, "result": {"id": -100321, "type": "channel", "title": "Kalpa Labs", "username": "Kalplabs"}}
            if m == "getChatMember":
                return {"ok": True, "result": self.member}
            if m == "sendMessage":
                self.mid += 1
                return {"ok": True, "result": {"message_id": self.mid}}
            return {"ok": True, "result": True}
        if "cloud.telegram.org" in url:  # Telegram Serverless CLI run API (serverless/tgcloud)
            self.tgcloud.append(kw["body"])
            if kw["body"]["module"] == "endpoints/pullTaps":
                if kw["body"]["args"].get("ack"):
                    return {"ok": True, "result": {"result": {"taps": [], "cleared": len(kw["body"]["args"]["ack"])}}}
                taps, self.taps = self.taps, []
                return {"ok": True, "result": {"result": {"taps": taps}, "log": [], "time": 0.01}}
            return {"ok": True, "result": {"result": {"sent": 2}}}
        if url.endswith("/media") or url.endswith("/threads"):
            return {"id": "container1"}
        if url.endswith("/media_publish") or url.endswith("/threads_publish"):
            return {"id": "post1"}
        if "content_publishing_limit" in url:
            return {"data": [{"quota_usage": 1}]}
        if "/feed" in url or "/photos" in url:
            return {"id": "123_456"}
        if "createSession" in url:
            return {"accessJwt": "jwt", "did": "did:plc:x"}
        if "createRecord" in url:
            return {"uri": "at://did:plc:x/app.bsky.feed.post/abc"}
        if url.endswith("/api/v1/statuses"):
            return {"id": "m1", "url": "https://mastodon.social/@kalpalabs/m1"}
        if "/api/webhooks/" in url:
            return {"id": "d1"}
        if "api.netlify.com" in url and url.endswith("/submissions"):
            return self.subs
        if "api.netlify.com/api/v1/submissions/" in url:
            return {"data": self.subs[0]["data"]}
        if "/messages" in url:
            return {"messages": [{"id": "wamid"}]}
        if "refresh_access_token" in url:
            return {"access_token": "new-token", "expires_in": 5184000}
        return {}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.saved = {k: getattr(ap, k) for k in ("QUEUE", "MEDIA", "STATE", "SHIP_CONTROL", "PRODUCTS", "FACTS", "HTTP", "CALENDAR", "LEGAL",
                                                  "OUTBOX", "BOARD")}
        ap.LEGAL = lambda text, cfg: ("clear", "", "test-model")  # the real legal review needs a model; tests stub it
        # These tests cover the model-written path; the kit-notes slots have their own test (KitNotesSlot).
        cal = json.loads((HERE / "calendar.json").read_text())
        cal["slots"] = [{k: v for k, v in s.items() if k not in ("source", "exams")} for s in cal["slots"]
                        if s["id"] != "tg-evening" and s.get("source") != "outbox"]  # the outbox slot has its own test
        ap.CALENDAR = self.tmp / "calendar.json"
        ap.CALENDAR.write_text(json.dumps(cal))
        ap.QUEUE, ap.MEDIA, ap.STATE = self.tmp / "queue", self.tmp / "media", self.tmp / "state.json"
        ap.FACTS = self.tmp / "facts.json"
        db = json.loads((HERE / "products.json").read_text())
        for prod in db["products"].values():  # tests start from "nothing passed"; the real gate file changes with each check
            prod.update(grade="unchecked", checked_at=None, evidence="")
        ap.PRODUCTS = self.tmp / "products.json"
        ap.PRODUCTS.write_text(json.dumps(db))
        self.env_keep = dict(os.environ)
        for k in list(os.environ):
            if k.startswith(("IG_", "FB_", "THREADS_", "BSKY_", "YT_", "TELEGRAM_", "MARKETING_", "NETLIFY_", "WA_", "GH_SECRETS", "MASTODON_", "DISCORD_")):
                del os.environ[k]
        os.environ.update(CEO_CHAT_ID=BOSS, TELEGRAM_BOT_TOKEN="123:abc", KL_NOW="2026-12-13T01:00:00+00:00")
        self.fake = Fake()
        ap.HTTP = self.fake
        ap.OUTBOX, ap.BOARD = self.tmp / "outbox.json", self.tmp / "board" / "autopilot.jsonl"
        ap._TAPS.clear()

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(ap, k, v)
        os.environ.clear()
        os.environ.update(self.env_keep)
        shutil.rmtree(self.tmp, ignore_errors=True)

    def pass_product(self, pid, days_ago=1, link=True):
        db = json.loads(ap.PRODUCTS.read_text())
        p = db["products"][pid]
        p.update(grade="pass", evidence="production-grade check 13 Dec",
                 checked_at=(datetime(2026, 12, 13, tzinfo=timezone.utc) - timedelta(days=days_ago)).isoformat())
        if link and not p.get("link"):
            p["link"] = "https://kalpalabs.dpdns.org/x/"
        ap.PRODUCTS.write_text(json.dumps(db))

    def pick_channel(self):
        st = ap.state()
        st["telegram_channel"] = {"id": "-100777", "title": "Kalpa Labs", "link": "https://t.me/kalpalabs"}
        ap.save(ap.STATE, st)


class Bio(Base):
    def run_bio(self, desc):
        self.pick_channel()
        calls = []
        def fake(method, tok, **kw):
            calls.append((method, kw))
            if method == "getChat":
                return {"description": calls[-2][1]["description"] if len(calls) > 1 and calls[-2][0] == "setChatDescription" else desc}
            return True
        keep = ap.tg
        ap.tg = fake
        try:
            return ap.bio({"TELEGRAM_BOT_TOKEN": "t"}), calls
        finally:
            ap.tg = keep

    def test_adds_only_the_terms_link_and_keeps_the_rest(self):
        out, calls = self.run_bio("Study tips in Telugu and English.")
        sets = [kw for m, kw in calls if m == "setChatDescription"]
        self.assertEqual(sets[0]["description"], "Study tips in Telugu and English.\n" + ap.BIO_LINE)
        self.assertEqual(out, "added the terms page link")

    def test_no_change_when_already_linked_or_too_long(self):
        self.assertEqual(self.run_bio("x " + ap.TERMS_URL)[0], "already links to the terms page")
        out, calls = self.run_bio("y" * 240)
        self.assertIn("255", out)
        self.assertFalse([m for m, _ in calls if m == "setChatDescription"])


class Gate(Base):
    def test_unchecked_products_are_never_promoted(self):
        for pid in json.loads(ap.PRODUCTS.read_text())["products"]:
            self.assertFalse(ap.promotable(pid)[0], pid)

    def test_pass_needs_evidence_link_and_fresh_date(self):
        self.pass_product("b3-tracker")
        self.assertEqual(ap.promotable("b3-tracker"), (True, "passed"))
        self.pass_product("b3-tracker", days_ago=40)
        self.assertIn("older than", ap.promotable("b3-tracker")[1])
        db = json.loads(ap.PRODUCTS.read_text())
        db["products"]["b4-tab-lifeboat"].update(grade="pass", evidence="x", checked_at="2026-12-12T00:00:00+00:00", link=None)
        ap.PRODUCTS.write_text(json.dumps(db))
        self.assertIn("no link", ap.promotable("b4-tab-lifeboat")[1])

    def test_trading_world_never(self):
        db = json.loads(ap.PRODUCTS.read_text())
        db["products"]["b7-bot"] = {"world": "b7", "name": "bot", "link": "https://x", "grade": "pass", "evidence": "x",
                                    "checked_at": "2026-12-12T00:00:00+00:00"}
        ap.PRODUCTS.write_text(json.dumps(db))
        self.assertFalse(ap.promotable("b7-bot")[0])


class Lint(Base):
    def test_audience_tip_passes(self):
        self.assertEqual(ap.lint(TIP, "audience", 500, None, ap.brand_cfg("b3")), [])

    def test_model_refusals_and_notes_never_reach_akhil(self):
        for bad in ("The brand profile’s CTA URL is missing. Please provide a real link so I can complete the post.",
                    "Cannot generate the post because the required CTA link is missing.",
                    "Here is your post: " + TIP, TIP + " [add link]"):
            probs = ap.lint(bad, "audience", 4000, None, ap.brand_cfg("b3"))
            self.assertTrue(probs and probs[0].startswith("not a post"), bad)

    def test_long_form_needs_a_hook_and_three_steps(self):
        flat = "Writing a summary helps you remember. Keep it short and clear. It guides your revision later."
        probs = ap.lint(flat, "audience", 4000, None, ap.brand_cfg("b3"))
        self.assertTrue(any(p.startswith("steps") for p in probs))
        self.assertEqual(ap.lint(flat, "audience", 300, None, ap.brand_cfg("b4")), [], "short channels need no steps")
        long_hook = "When you finish studying a long chapter late in the evening it is very hard to remember what the main points were. " + TIP
        self.assertTrue(any(p.startswith("hook") for p in ap.lint(long_hook, "audience", 4000, None, ap.brand_cfg("b3"))))

    def test_filler_lines_are_cut(self):
        probs = ap.lint(TIP + "\nKalpa Labs shares this tip.", "audience", 4000, None, ap.brand_cfg("b3"))
        self.assertTrue(any("filler" in p for p in probs))

    def test_placeholder_cta_is_never_shown_to_the_writer(self):
        self.assertNotIn("cta", ap.brand_cfg("b3"))
        brief = ap.brief_for({"lang": "Telugu first, then the same in English"}, "b3", "audience", "x", None, 4000, None)
        self.assertIn("Write ONLY the post", brief)
        self.assertIn("spoken Telugu", brief)

    def test_study_posts_come_from_checked_kit_notes(self):
        for exam in ap.EXAM_NAMES:
            for n in range(5):
                text, about = ap.kit_post(exam, n, 4000)
                self.assertTrue(text, exam)
                self.assertEqual(ap.lint(text, "verified", 4000, None, ap.brand_cfg("b3")), [], (exam, n))
                self.assertLessEqual(len(about), 45)
        self.assertNotEqual(ap.kit_post("ssc-cgl", 0, 4000)[0], ap.kit_post("ssc-cgl", 1, 4000)[0], "a new day gives new notes")
        self.assertEqual(ap.kit_post("ssc-cgl", 0, 200)[0], "", "too long for the channel gives no post")
        self.assertTrue(all(len(ap.kit_post(e, n, 4000)[0]) <= 2100 for e in ap.EXAM_NAMES for n in range(30)))

    def test_invented_facts_and_prices_are_stopped(self):
        for bad in ["TG TET is on 3 Jan 2027, revise now.", "Kits from ₹199 for everyone today.", "Used by 5000 students."]:
            probs = ap.lint(TIP + " " + bad, "audience", 500, None, ap.brand_cfg("b3"))
            self.assertTrue(any("unchecked fact" in p for p in probs), (bad, probs))

    def test_fact_on_allowlist_is_ok(self):
        ap.FACTS.write_text(json.dumps({"facts": [{"text": "3 jan", "source": "official"}]}))
        probs = ap.lint(TIP + " TG TET starts 3 Jan.", "audience", 500, None, ap.brand_cfg("b3"))
        self.assertFalse(any("'3 jan'" in p for p in probs), probs)

    def test_audience_cannot_link_to_a_product(self):
        probs = ap.lint(TIP + " https://kalpalabs.dpdns.org/kits/", "audience", 500, "https://t.me/kalpalabs", ap.brand_cfg("b3"))
        self.assertTrue(any("links somewhere else" in p for p in probs))

    def test_too_long_for_bluesky(self):
        self.assertTrue(any("too long" in p for p in ap.lint(TIP * 3, "audience", 300, None, ap.brand_cfg("b4"))))

    def test_product_post_needs_its_link(self):
        probs = ap.lint(TIP, "product", 500, "https://kalpalabs.dpdns.org/kits/", ap.brand_cfg("b3"))
        self.assertIn("product post must carry the product link", probs)


class Plan(Base):
    def test_no_ready_channel_means_no_drafts(self):
        self.assertEqual(ap.plan(2, ask=lambda m: TIP), [])

    def test_telegram_slot_drafts_audience_posts_until_products_pass(self):
        self.pick_channel()
        made = ap.plan(2, ask=lambda m: TIP)
        self.assertEqual({m["slot"] for m in made}, {"tg-study"})
        self.assertTrue(all(m["kind"] == "audience" and m["status"] == "draft" for m in made))
        self.assertTrue(all(m["due"].endswith("+00:00") for m in made))
        self.assertEqual(datetime.fromisoformat(made[0]["due"]).astimezone(ap.IST).strftime("%H:%M"), "08:30")
        self.assertEqual(ap.plan(2, ask=lambda m: TIP), [], "planning twice adds nothing")

    def test_bad_drafts_are_held_not_shown(self):
        self.pick_channel()
        made = ap.plan(1, ask=lambda m: "Exam on 3 Jan 2027! Hurry, last chance, 100% guaranteed rank!!")
        self.assertEqual(made[0]["status"], "rejected_by_lint")
        self.assertEqual(ap.ask_cards(), 0)

    def test_product_day_when_product_passes(self):
        self.pick_channel()
        self.pass_product("b3-tracker")
        link = "https://kalpalabs.dpdns.org/kits/"
        prod = ("Kalpa Kits has a free study tracker for Telugu state exams in Telugu, English and Hindi. "
                f"Plan each day and see what is left in Hyderabad or anywhere. {link}")
        kinds = set()
        for d in range(6):
            ap.QUEUE.mkdir(exist_ok=True)
            for f in ap.QUEUE.glob("*.json"):
                f.unlink()
            start = datetime(2026, 12, 13, 1, tzinfo=timezone.utc) + timedelta(days=d)
            made = ap.plan(1, ask=lambda m: prod if "Product (data)" in m[-1]["content"] else TIP, start=start)
            kinds |= {m["kind"] for m in made}
        self.assertEqual(kinds, {"audience", "product"})


class Approvals(Base):
    def setUp(self):
        super().setUp()
        self.pick_channel()
        ap.plan(2, ask=lambda m: TIP)

    def items(self):
        return [it for _, _, it in ap.waiting_items()]

    def tap(self, data, who=BOSS):
        self.fake.updates.append({"update_id": len(self.fake.calls) + 1, "callback_query": {
            "id": "cq", "from": {"id": int(who)}, "data": data, "message": {"message_id": next((i.get("card") for i in self.items() if i.get("card") and i["id"].startswith(data.split(":", 2)[-1])), 5), "chat": {"id": int(BOSS)}}}})
        return ap.poll()

    def test_cards_go_only_to_the_private_chat(self):
        sent = ap.ask_cards()
        self.assertEqual(sent, 1)  # one card holds both posts (digest.py)
        chats = {kw["body"]["chat_id"] for m, u, kw in self.fake.calls if u.endswith("sendMessage")}
        self.assertEqual(chats, {BOSS})
        self.assertTrue(all(i["status"] == "waiting" for i in self.items()))
        self.assertEqual(ap.ask_cards(), 0)

    def test_only_akhil_can_approve(self):
        ap.ask_cards()
        iid = self.items()[0]["id"]
        out = self.tap(f"ap:y:{iid}", who="999")
        self.assertEqual(out["ignored"], 1)
        self.assertEqual(self.items()[0]["status"], "waiting")
        self.tap(f"ap:y:{iid}")
        self.assertEqual(self.items()[0]["status"], "approved")

    def test_approve_all_and_skip_all_per_day(self):
        ap.ask_cards()
        day = self.items()[0]["id"][:8]
        self.tap(f"ap:Y:{day}")
        st = {i["id"]: i["status"] for i in self.items()}
        self.assertEqual([v for k, v in st.items() if k.startswith(day)], ["approved"])
        self.assertEqual([v for k, v in st.items() if not k.startswith(day)], ["waiting"])

    def test_brain_cards_on_the_same_bot_are_left_alone(self):
        rep = self.tap("bk:y:m184-1")  # the company brain (00-hq/brain) reads the same bot and answers its own cards
        self.assertEqual(rep["ignored"], 1)
        self.assertFalse([u for m, u, kw in self.fake.calls if u.endswith(("answerCallbackQuery", "editMessageReplyMarkup"))])

    def test_nothing_posts_without_a_tap(self):
        ap.ask_cards()
        os.environ["KL_NOW"] = "2026-12-14T03:05:00+00:00"
        self.assertEqual(ap.publish()["posted"], [])

    def test_approved_post_goes_to_the_brand_channel_at_its_time(self):
        ap.ask_cards()
        iid = self.items()[0]["id"]
        self.tap(f"ap:y:{iid}")
        self.assertEqual(ap.publish()["posted"], [], "not before its time")
        os.environ["KL_NOW"] = "2026-12-14T03:05:00+00:00"
        rep = ap.publish()
        self.assertEqual(rep["posted"], [f"{iid} -> telegram"])
        posted = [kw["body"] for m, u, kw in self.fake.calls if u.endswith("sendMessage") and kw["body"]["chat_id"] == "-100777"]
        self.assertEqual(posted[0]["text"], TIP)
        self.assertEqual(self.items()[0]["status"], "posted")
        self.assertEqual(ap.publish()["posted"], [], "never posted twice")

    def test_pause_stops_everything(self):
        ap.ask_cards()
        self.tap(f"ap:y:{self.items()[0]['id']}")
        self.fake.updates.append({"update_id": 999, "message": {"from": {"id": int(BOSS)}, "chat": {"type": "private"}, "text": "/pause"}})
        ap.poll()
        os.environ["KL_NOW"] = "2026-12-14T03:05:00+00:00"
        self.assertTrue(ap.publish()["paused"])

    def test_ship_commands_flip_autoship_switch(self):
        ap.SHIP_CONTROL = self.tmp / "ship-control.json"
        for i, text in enumerate(("/shipoff", "/ship_on", "/shipgo")):
            self.fake.updates.append({"update_id": 1000 + i, "message": {"from": {"id": int(BOSS)}, "chat": {"type": "private"}, "text": text}})
            ap.poll()
            c = json.loads(ap.SHIP_CONTROL.read_text())
            if text == "/shipoff":
                self.assertTrue(c["paused"])
        self.assertFalse(c["paused"])
        self.assertIn("go_at", c)
        self.fake.updates.append({"update_id": 1010, "message": {"from": {"id": 42}, "chat": {"type": "private"}, "text": "/shipoff"}})
        ap.poll()
        self.assertFalse(json.loads(ap.SHIP_CONTROL.read_text())["paused"], "only Akhil's own id counts")
        replies = [kw["body"]["text"] for m, u, kw in self.fake.calls if u.endswith("sendMessage") and kw.get("body")]
        self.assertTrue(any("Autoship paused" in r for r in replies))

    def test_late_approval_expires_instead_of_posting_stale(self):
        ap.ask_cards()
        self.tap(f"ap:y:{self.items()[0]['id']}")
        os.environ["KL_NOW"] = "2026-12-14T18:00:00+00:00"
        self.assertEqual(len(ap.publish()["expired"]), 1)

    def test_untapped_card_expires_after_its_time(self):
        ap.ask_cards()
        os.environ["KL_NOW"] = "2026-12-15T18:00:00+00:00"
        self.assertEqual(len(ap.publish()["expired"]), 2)
        self.assertTrue(all(i["status"] == "expired" for i in self.items()))

    def test_redo_makes_a_new_draft(self):
        ap.ask_cards()
        iid = self.items()[0]["id"]
        self.tap(f"ap:r:{iid}")
        made = ap.plan(2, ask=lambda m: TIP + " Try it tonight.")
        self.assertEqual([m["id"] for m in made], [iid])
        self.assertEqual(made[0]["status"], "draft")


class Channels(Base):
    def item(self, **kw):
        return {"id": "20261214-x", "text": TIP + " https://t.me/kalpalabs", "image": "00-hq/m/x.jpg", **kw}

    def test_instagram_container_then_publish_with_public_picture(self):
        env = {"IG_ACCESS_TOKEN": "t" * 20, "IG_USER_ID": "17"}
        self.assertEqual(ap.post_instagram(self.item(), {}, env)["id"], "post1")
        create = [kw for m, u, kw in self.fake.calls if u.endswith("/17/media")][0]["form"]
        self.assertTrue(create["image_url"].startswith(ap.RAW))

    def test_instagram_refuses_without_picture(self):
        with self.assertRaises(RuntimeError):
            ap.post_instagram(self.item(image=None), {}, {"IG_ACCESS_TOKEN": "t", "IG_USER_ID": "1"})

    def test_bluesky_link_facets_use_byte_offsets(self):
        text = "తెలుగు tip https://t.me/kalpalabs"
        f = ap.bsky_facets(text)[0]
        b = text.encode()
        self.assertEqual(b[f["index"]["byteStart"]:f["index"]["byteEnd"]].decode(), "https://t.me/kalpalabs")

    def test_one_channel_failing_does_not_block_the_others(self):
        self.fake.fail = {"graph.threads.net"}
        os.environ.update(FB_PAGE_TOKEN="f" * 20, FB_PAGE_ID="9", THREADS_ACCESS_TOKEN="t" * 20, THREADS_USER_ID="8")
        ap.QUEUE.mkdir(parents=True, exist_ok=True)
        it = {"id": "20261214-social-main", "kind": "audience", "product": None, "channels": ["facebook", "threads"],
              "due": "2026-12-13T00:00:00+00:00", "text": TIP, "image": None, "status": "approved", "results": {}}
        ap.save(ap.QUEUE / "2026-12-14.json", {"items": [it]})
        rep = ap.publish()
        self.assertEqual(rep["posted"], ["20261214-social-main -> facebook"])
        self.assertEqual(ap.load(ap.QUEUE / "2026-12-14.json")["items"][0]["status"], "partly_posted")
        self.fake.fail = set()
        ap.publish()
        self.assertEqual(ap.load(ap.QUEUE / "2026-12-14.json")["items"][0]["status"], "posted")

    def test_product_that_loses_its_pass_is_not_posted(self):
        ap.QUEUE.mkdir(parents=True, exist_ok=True)
        it = {"id": "20261214-p", "kind": "product", "product": "b3-tracker", "channels": ["telegram"],
              "due": "2026-12-13T00:00:00+00:00", "text": TIP, "status": "approved", "results": {}}
        ap.save(ap.QUEUE / "2026-12-14.json", {"items": [it]})
        ap.publish()
        self.assertEqual(ap.load(ap.QUEUE / "2026-12-14.json")["items"][0]["status"], "blocked")

    def test_secrets_never_appear_in_errors(self):
        os.environ["IG_ACCESS_TOKEN"] = "SUPERSECRETTOKEN123456"
        self.assertNotIn("SUPERSECRET", ap.redact("bad token SUPERSECRETTOKEN123456"))


class Leads(Base):
    def setUp(self):
        super().setUp()
        os.environ["NETLIFY_AUTH_TOKEN"] = "n" * 20
        self.fake.subs = [{"id": "abc123", "form_name": "contact", "created_at": "2026-12-12T10:00:00Z",
                           "data": {"name": "Ravi Kumar", "phone": "98480 12345", "interest": "salon", "consent": "on", "notes": "Salon in Kukatpally"}}]

    def test_lead_without_whatsapp_setup_is_shown_but_not_sendable(self):
        out = ap.leads()
        self.assertEqual(out["new"], 1)
        card = [kw["body"] for m, u, kw in self.fake.calls if u.endswith("sendMessage")][0]
        self.assertNotIn("reply_markup", card)
        self.assertIn("WhatsApp Business number not set up", card["text"])

    def test_reply_goes_out_only_after_the_tap_and_lead_data_stays_out_of_git(self):
        os.environ.update(WA_ACCESS_TOKEN="w" * 20, WA_PHONE_ID="555")
        ap.leads()
        self.assertFalse([u for m, u, kw in self.fake.calls if u.endswith("/555/messages")])
        k = ap.lead_key("abc123")
        self.fake.updates.append({"update_id": 1, "callback_query": {"id": "c", "from": {"id": int(BOSS)}, "data": f"ld:y:{k}",
                                                                     "message": {"message_id": 3, "chat": {"id": int(BOSS)}}}})
        ap.poll()
        out = ap.leads()
        self.assertEqual(out["sent"], [k])
        send = [kw["body"] for m, u, kw in self.fake.calls if u.endswith("/555/messages")][0]
        self.assertEqual(send["to"], "919848012345")
        saved = ap.STATE.read_text()
        for pii in ("Ravi", "98480", "Kukatpally"):
            self.assertNotIn(pii, saved)

    def test_sales_desk_taps_are_saved_for_the_desk_and_strangers_ignored(self):
        for i, who in enumerate((int(BOSS), 42)):
            self.fake.updates.append({"update_id": 10 + i, "callback_query": {"id": f"s{i}", "from": {"id": who},
                                      "data": "sd:y:0123456789", "message": {"message_id": 5, "chat": {"id": who}}}})
        ap.poll()
        taps = json.loads(ap.STATE.read_text()).get("sales_taps", [])
        self.assertEqual([(t["tap"], t["action"], t["lead"]) for t in taps], [("s0", "y", "0123456789")])

    def test_phone_rules(self):
        self.assertEqual(ap.phone_e164("+91 98480-12345"), "919848012345")
        self.assertIsNone(ap.phone_e164("12345"))
        self.assertIsNone(ap.phone_e164("0401234567"))


class Refresh(Base):
    def test_refresh_without_secret_writer_says_so(self):
        os.environ["IG_ACCESS_TOKEN"] = "i" * 20
        self.assertIn("NOT saved", ap.refresh()["IG_ACCESS_TOKEN"])


class TelegramChannelPick(Base):
    def test_bot_added_to_channel_by_akhil_asks_then_saves(self):
        self.fake.updates.append({"update_id": 1, "my_chat_member": {
            "chat": {"id": -100555, "type": "channel", "title": "Kalpa Labs", "username": "kalpalabs"},
            "from": {"id": int(BOSS)}, "new_chat_member": {"status": "administrator"}}})
        ap.poll()
        self.assertIsNone(ap.state()["telegram_channel"])
        self.fake.updates.append({"update_id": 2, "callback_query": {"id": "c", "from": {"id": int(BOSS)}, "data": "ch:y:-100555",
                                                                     "message": {"message_id": 3, "chat": {"id": int(BOSS)}}}})
        ap.poll()
        self.assertEqual(ap.state()["telegram_channel"]["link"], "https://t.me/kalpalabs")

    def test_someone_else_adding_the_bot_is_ignored(self):
        self.fake.updates.append({"update_id": 1, "my_chat_member": {
            "chat": {"id": -100555, "type": "channel", "title": "Spam"}, "from": {"id": 42},
            "new_chat_member": {"status": "administrator"}}})
        ap.poll()
        self.assertNotIn("channel_candidates", ap.state())


class TelegramByName(Base):
    def test_named_channel_is_used_once_the_bot_is_admin(self):
        self.assertFalse(ap.verify_channel(ap.state())[0])
        self.fake.member = {"status": "administrator", "can_post_messages": True}
        ok, why = ap.verify_channel(ap.state())
        self.assertTrue(ok, why)
        self.assertEqual(ap.state()["telegram_channel"], {"id": "-100321", "title": "Kalpa Labs", "link": "https://t.me/Kalplabs"})

    def test_admin_without_post_right_is_not_enough(self):
        self.fake.member = {"status": "administrator", "can_post_messages": False}
        self.assertIn("needs admin with Post messages", ap.verify_channel(ap.state())[1])

    def test_webhook_on_the_cards_bot_means_no_cards(self):
        self.pick_channel()
        ap.plan(1, ask=lambda m: TIP)
        self.fake.webhook = "https://example.org/hook"
        self.assertEqual(ap.ask_cards(), 0)
        self.assertIn("MARKETING_BOT_TOKEN", ap.poll()["skipped"])

    def test_separate_cards_bot_is_used_for_cards_and_main_bot_for_the_channel(self):
        os.environ["MARKETING_BOT_TOKEN"] = "999:cards"
        self.pick_channel()
        ap.plan(1, ask=lambda m: TIP)
        ap.ask_cards()
        cards = [u for m, u, kw in self.fake.calls if u.endswith("sendMessage")]
        self.assertTrue(cards and all("bot999:cards/" in u for u in cards))
        iid = [it for _, _, it in ap.waiting_items()][0]["id"]
        ap.set_status(iid, "y")
        os.environ["KL_NOW"] = "2026-12-14T03:05:00+00:00"
        ap.publish()
        posts = [u for m, u, kw in self.fake.calls if u.endswith("sendMessage") and kw["body"]["chat_id"] == "-100777"]
        self.assertTrue(posts and all("bot123:abc/" in u for u in posts))


class Unhook(Base):
    def test_only_the_dead_n8n_cloud_hook_is_removed(self):
        self.fake.webhook = "https://example.org/hook"
        self.assertIn("left as it is", ap.unhook())
        self.assertFalse([u for m, u, kw in self.fake.calls if u.endswith("deleteWebhook")])
        self.fake.webhook = "https://kalpalabs.app.n8n.cloud/webhook/abc/webhook"
        orig = self.fake.__call__

        def fake(method, url, **kw):
            if url.endswith("deleteWebhook"):
                self.fake.webhook = ""
            return orig(method, url, **kw)
        ap.HTTP = fake
        self.assertEqual(ap.unhook(), "removed the old n8n Cloud webhook")


class KitNotesSlot(Base):
    def test_real_calendar_makes_two_checked_study_posts_a_day_without_a_model(self):
        self.pick_channel()
        ap.CALENDAR = HERE / "calendar.json"
        made = ap.plan(1, ask=lambda m: self.fail("kit-note slots never call a model"))
        self.assertEqual(sorted(m["slot"] for m in made), ["tg-evening", "tg-study"])
        self.assertTrue(all(m["status"] == "draft" and m["text"] for m in made), [m["problems"] for m in made])
        self.assertNotEqual(made[0]["text"], made[1]["text"])


class LegalGate(Base):
    def setUp(self):
        super().setUp()
        self.pick_channel()

    def test_blocked_post_never_reaches_akhil(self):
        ap.LEGAL = lambda text, cfg: ("blocked", '1. P0 · L12 · "beats re-reading" · Fix: say it helps', "m")
        made = ap.plan(1, ask=lambda m: TIP)
        self.assertTrue(made and all(m["status"] == "legal_hold" for m in made))
        self.assertEqual(ap.ask_cards(), 0)
        self.assertIn("legal review blocked", ap.BOARD.read_text())

    def test_no_legal_model_means_wait_and_retry(self):
        ap.LEGAL = lambda text, cfg: ("unavailable", "no free model answered", "")
        self.assertTrue(all(m["status"] == "legal_wait" for m in ap.plan(1, ask=lambda m: TIP)))
        ap.LEGAL = lambda text, cfg: ("clear", "", "m2")
        self.assertTrue(all(m["status"] == "draft" for m in ap.plan(1, ask=lambda m: TIP)))

    def test_card_says_legal_cleared(self):
        ap.plan(1, ask=lambda m: TIP)
        ap.ask_cards()
        card = [kw["body"]["text"] for m, u, kw in self.fake.calls if u.endswith("sendMessage")][0]
        self.assertIn("Legal check: clear (Vidhi, test-model)", card)


class Outbox(Base):
    def setUp(self):
        super().setUp()
        self.pick_channel()
        ap.CALENDAR = self.tmp / "calendar.json"
        ap.CALENDAR.write_text(json.dumps({"slots": [
            {"id": "campaign", "days": "daily", "time": "19:30", "channels": ["telegram"], "source": "outbox"}]}))
        ap.OUTBOX.write_text(json.dumps({"posts": [
            {"id": "M-tips-b3-2026w51-en1", "campaign": "M-tips-b3-2026w51", "product": None, "world": "b3", "kind": "audience",
             "lang": "en", "channels": ["telegram", "instagram"], "text": TIP, "legal": "L-M-tips-b3-2026w51-pack-r1"},
            {"id": "M-b4-tab-lifeboat-2026w51-en1", "campaign": "x", "product": "b4-tab-lifeboat", "world": "b4", "kind": "product",
             "lang": "en", "channels": ["telegram"], "text": TIP, "legal": "L-x"}]}))

    def test_cleared_swarm_post_is_used_once_without_a_second_review(self):
        ap.LEGAL = lambda text, cfg: self.fail("swarm posts were already reviewed by the legal team")
        made = ap.plan(2, ask=lambda m: TIP)
        self.assertEqual(len(made), 1, "the product post is skipped: the product has not passed the check")
        self.assertEqual(made[0]["source"], "M-tips-b3-2026w51-en1")
        self.assertEqual(made[0]["channels"], ["telegram"])
        self.assertEqual(made[0]["status"], "draft")
        self.assertEqual(ap.plan(3, ask=lambda m: TIP), [], "never imported twice")

    def test_launch_post_waits_for_the_check_then_gets_the_live_link(self):
        launch = ("Lost your tabs after a browser crash?\n1. Add Tab Lifeboat to Chrome.\n2. It saves your tabs and groups.\n"
                  "3. Restore them in one tap after a crash.\nLINK_HERE")
        ap.OUTBOX.write_text(json.dumps({"posts": [
            {"id": "M-b4-tab-lifeboat-launch-en1", "campaign": "M-b4-tab-lifeboat-launch", "product": "b4-tab-lifeboat",
             "world": "b4", "kind": "product", "lang": "en", "channels": ["telegram"], "text": launch, "legal": "L-x"}]}))
        self.assertEqual(ap.plan(2, ask=lambda m: TIP), [], "not live yet: the launch post waits")
        self.pass_product("b4-tab-lifeboat")
        made = ap.plan(2, ask=lambda m: TIP)
        self.assertEqual(len(made), 1)
        self.assertIn(json.loads(ap.PRODUCTS.read_text())["products"]["b4-tab-lifeboat"]["link"], made[0]["text"])
        self.assertNotIn("LINK_HERE", made[0]["text"])
        self.assertEqual(made[0]["problems"], [], "the filled-in link passes the product-link lint")


class Serverless(Base):
    """The cards bot on Telegram Serverless: taps are answered there at once and pulled here instead of getUpdates."""

    def setUp(self):
        super().setUp()
        os.environ["TGCLOUD_TOKEN"] = "app123456:s3cr3t-value-for-tests"
        os.environ["MARKETING_BOT_TOKEN"] = "999:cards"
        self.fake.webhook = "https://cloud.telegram.org/hook/app123456"  # the platform's own webhook
        ap.QUEUE.mkdir(parents=True, exist_ok=True)
        items = [{"id": f"20261214-tg-{i}", "status": "waiting", "due": "2026-12-14T03:30:00+00:00", "channels": ["telegram"]}
                 for i in range(3)]
        (ap.QUEUE / "20261214.json").write_text(json.dumps({"items": items}))

    def test_ready_although_the_platform_holds_the_webhook(self):
        self.assertEqual(ap.taps_ready(), (True, "ready (Telegram Serverless)"))

    def test_poll_applies_pulled_taps_without_answering_again_then_clears_them(self):
        self.fake.taps = [
            {"key": "tap:00000000001001", "type": "tap", "data": "ap:y:20261214-tg-0", "chat_id": int(BOSS), "message_id": 5},
            {"key": "tap:00000000001002", "type": "tap", "data": "ap:n:20261214-tg-1", "chat_id": int(BOSS), "message_id": 6},
            {"key": "tap:00000000001003", "type": "cmd", "text": "/pause"},
            {"key": "bogus", "type": "tap", "data": "ap:y:20261214-tg-2"},
        ]
        out = ap.poll()
        self.assertEqual(out["approved"], ["20261214-tg-0"])
        self.assertEqual(out["skipped"], ["20261214-tg-1"])
        self.assertEqual(out["commands"], ["/pause"])
        self.assertEqual(out["serverless"], 3)
        self.assertTrue(ap.state()["paused"])
        items = {i["id"]: i["status"] for i in json.loads((ap.QUEUE / "20261214.json").read_text())["items"]}
        self.assertEqual(items, {"20261214-tg-0": "approved", "20261214-tg-1": "skipped", "20261214-tg-2": "waiting"})
        tg = [u.rsplit("/", 1)[-1] for _, u, _ in self.fake.calls if "api.telegram.org" in u]
        self.assertNotIn("getUpdates", tg)
        self.assertNotIn("answerCallbackQuery", tg)       # Serverless answered at tap time
        self.assertNotIn("editMessageReplyMarkup", tg)
        self.assertIn("sendMessage", tg)                   # the /pause confirmation with the full status
        ack = self.fake.tgcloud[-1]["args"]
        self.assertEqual(ack["ack"], ["tap:00000000001001", "tap:00000000001002", "tap:00000000001003"])
        self.assertIn("PAUSED", ack["status_text"])
        sent = self.fake.calls[[i for i, c in enumerate(self.fake.calls) if "cloud.telegram.org" in c[1]][0]]
        self.assertEqual(sent[2]["headers"]["Authorization"], "Bearer app123456:s3cr3t-value-for-tests")
        self.assertEqual(sent[1], "https://cloud.telegram.org/app123456/manage/run")
        body = sent[2]["body"]
        self.assertEqual(body["ctx"], {"initData": {"user": {"id": int(BOSS)}}})
        self.assertIn("handlers/callback_query", body["sources"])
        self.assertIn("lib/queue", body["sources"])

    def test_approve_all_and_channel_admin_from_serverless(self):
        self.fake.taps = [
            {"key": "tap:00000000002001", "type": "tap", "data": "ap:Y:20261214", "chat_id": int(BOSS), "message_id": 9},
            {"key": "tap:00000000002002", "type": "member", "status": "administrator",
             "chat": {"id": -100555, "type": "channel", "title": "Kalpa Labs", "username": "kalpalabs"}},
        ]
        out = ap.poll()
        self.assertEqual(sorted(out["approved"]), ["20261214-tg-0", "20261214-tg-1", "20261214-tg-2"])
        self.assertIn("-100555", ap.state()["channel_candidates"])

    def test_bad_token_is_refused_before_any_call(self):
        os.environ["TGCLOUD_TOKEN"] = "not-a-token"
        with self.assertRaises(RuntimeError):
            ap.poll()
        self.assertFalse(any("cloud.telegram.org" in u for _, u, _ in self.fake.calls))

    def test_without_tgcloud_token_nothing_changes(self):
        del os.environ["TGCLOUD_TOKEN"]
        self.fake.webhook = ""
        ap._TAPS.clear()
        ap.poll()
        tg = [u.rsplit("/", 1)[-1] for _, u, _ in self.fake.calls if "api.telegram.org" in u]
        self.assertIn("getUpdates", tg)
        self.assertFalse(self.fake.tgcloud)



LONG_TIP = ("Re-reading feels like work but fades fast.\n"
            "1. Close the book and write three things you remember from today's topic.\n"
            "2. Open the book and tick what you got right. Circle what you missed.\n"
            "3. Tomorrow, start with the circled points before anything new.\n"
            "This recall habit beats re-reading. Your brain has to work to bring the idea back.\n"
            "That small effort is what makes it stay. Do it for one week and see how much you keep.\n"
            "Keep the notebook next to your bed so the habit is easy to start.\n"
            "If you miss a night, do not restart from zero. Pick up the circled points the next morning.")


class OneTapEverywhere(Base):
    """A544: one approved post, each channel gets the text its limits allow, new free channels Mastodon and Discord."""

    def slot(self, chans):
        ap.save(ap.CALENDAR, {"slots": [{"id": "social-main", "days": "daily", "time": "12:30", "channels": chans,
                                          "rotate": ["b3"], "product_every": 3, "products": {"b3": "b3-tracker"},
                                          "topics": {"b3": ["Recall practice"]}}]})

    def test_new_channels_wait_for_their_own_secrets(self):
        self.assertEqual(ap.ready("mastodon")[1], "waiting for setup: MASTODON_BASE_URL, MASTODON_TOKEN")
        self.assertEqual(ap.ready("discord")[1], "waiting for setup: DISCORD_WEBHOOK_URL")

    def test_long_post_goes_whole_to_long_channels_and_cut_to_short_ones(self):
        os.environ.update(FB_PAGE_TOKEN="f" * 20, FB_PAGE_ID="9", MASTODON_BASE_URL="https://mastodon.social",
                          MASTODON_TOKEN="m" * 20, DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/1/abc")
        self.slot(["facebook", "mastodon", "discord"])
        made = ap.plan(1, ask=lambda m: LONG_TIP)
        self.assertEqual(len(made), 1, made)
        it = made[0]
        self.assertEqual(it["status"], "draft", it.get("problems"))
        self.assertEqual(it["channels"], ["facebook", "mastodon", "discord"])
        self.assertEqual(set(it["variants"]), {"mastodon"}, "only Mastodon (500) needs a cut")
        self.assertLessEqual(len(it["variants"]["mastodon"]), 500)
        self.assertTrue(it["variants"]["mastodon"].startswith("Re-reading feels like work"))
        self.assertIn("shorter cut", ap.card_text(it), "Akhil sees the short version before he taps")

    def test_publish_sends_each_channel_its_own_text(self):
        os.environ.update(FB_PAGE_TOKEN="f" * 20, FB_PAGE_ID="9", MASTODON_BASE_URL="https://mastodon.social",
                          MASTODON_TOKEN="m" * 20, DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/1/abc")
        ap.QUEUE.mkdir(parents=True, exist_ok=True)
        it = {"id": "20261214-social-main", "kind": "audience", "product": None, "channels": ["facebook", "mastodon", "discord"],
              "due": "2026-12-13T00:00:00+00:00", "text": LONG_TIP, "variants": {"mastodon": "Short cut."}, "image": None,
              "status": "approved", "results": {}}
        ap.save(ap.QUEUE / "2026-12-14.json", {"items": [it]})
        rep = ap.publish()
        self.assertEqual(len(rep["posted"]), 3, rep)
        sent = {u: kw for m, u, kw in self.fake.calls if m == "POST"}
        self.assertEqual(sent["https://mastodon.social/api/v1/statuses"]["form"]["status"], "Short cut.")
        self.assertEqual(sent["https://graph.facebook.com/v23.0/9/feed"]["form"]["message"], LONG_TIP)
        disc = [kw for u, kw in sent.items() if "/api/webhooks/" in u][0]["body"]
        self.assertEqual(disc["content"], LONG_TIP)
        self.assertEqual(disc["allowed_mentions"], {"parse": []}, "a post can never ping @everyone")
        self.assertEqual(ap.load(ap.QUEUE / "2026-12-14.json")["items"][0]["status"], "posted")

    def test_mastodon_sends_an_idempotency_key_so_a_retry_never_doubles(self):
        env = {"MASTODON_BASE_URL": "https://mastodon.social/", "MASTODON_TOKEN": "m" * 20}
        r = ap.post_mastodon({"id": "x1", "text": "Hi."}, {}, env)
        self.assertEqual(r["url"], "https://mastodon.social/@kalpalabs/m1")
        kw = self.fake.calls[-1][2]
        self.assertEqual(kw["headers"]["Idempotency-Key"], "kalpa-x1")
        self.assertEqual(kw["form"]["visibility"], "public")

    def test_bad_addresses_are_refused_before_any_call(self):
        with self.assertRaises(RuntimeError):
            ap.post_mastodon({"id": "x", "text": "Hi."}, {}, {"MASTODON_BASE_URL": "http://169.254.169.254", "MASTODON_TOKEN": "t"})
        with self.assertRaises(RuntimeError):
            ap.post_discord({"id": "x", "text": "Hi."}, {}, {"DISCORD_WEBHOOK_URL": "https://evil.example/api/webhooks/1/a"})
        self.assertEqual(self.fake.calls, [])

    def test_webhook_address_is_redacted_from_errors(self):
        os.environ["DISCORD_WEBHOOK_URL"] = "https://discord.com/api/webhooks/123/secretpart"
        self.assertNotIn("secretpart", ap.redact("failed at https://discord.com/api/webhooks/123/secretpart"))

    def test_channel_with_no_clean_cut_is_left_out_not_broken(self):
        one_long_sentence = "Re-reading " + "feels like work and " * 20 + "fades fast."
        item = {"id": "x", "kind": "audience", "channels": ["facebook", "bluesky"], "text": one_long_sentence, "status": "draft"}
        ap.shape(item, ap.brand_cfg("b3"), None)
        self.assertEqual(item["channels"], ["facebook"])
        self.assertIn("bluesky", item["left_out"])
        item = {"id": "y", "kind": "audience", "channels": ["bluesky"], "text": one_long_sentence, "status": "draft"}
        ap.shape(item, ap.brand_cfg("b3"), None)
        self.assertEqual(item["status"], "rejected_by_lint", "no channel left means the post is held, never sent broken")

class Files(unittest.TestCase):
    def test_config_files_are_consistent(self):
        cal = json.loads((HERE / "calendar.json").read_text())
        chans = json.loads((HERE / "channels.json").read_text())["auto"]
        prods = json.loads((HERE / "products.json").read_text())["products"]
        for s in cal["slots"]:
            self.assertTrue(set(s["channels"]) <= set(chans), s["id"])
            for w, pid in (s.get("products") or {}).items():
                self.assertIn(pid, prods)
                self.assertEqual(prods[pid]["world"], w)
            for w in s.get("rotate", []):
                self.assertNotIn(w, ap.NEVER_WORLDS)
                self.assertTrue(s["topics"][w])
        for pid, p in prods.items():
            if p["grade"] == "pass":
                self.assertTrue(p.get("evidence") and p.get("checked_at") and p.get("link"), pid)


if __name__ == "__main__":
    unittest.main(verbosity=1)
