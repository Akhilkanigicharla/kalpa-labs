#!/usr/bin/env python3
"""Offline tests for the marketing swarm (no network, no models). python3 00-hq/marketing/swarm/test_swarm.py"""
import datetime as dt
import json
import os
import pathlib
import shutil
import sys
import tempfile
import unittest
import unittest.mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import swarm  # noqa: E402

EN = """POST 1 | channels: telegram, instagram
Do you forget a chapter a day after reading it?
1. Close the book and write three things you remember.
2. Open it and tick what you got right.
3. Start tomorrow with the points you missed.
POST 2 | channels: threads
Study in short blocks with one small break. Then write what you remember.
"""
TE = """POST 1 TE | channels: telegram
చదివిన పాఠం మరుసటి రోజు మర్చిపోతున్నారా?
1. పుస్తకం మూసి గుర్తున్న మూడు విషయాలు రాయండి.
2. పుస్తకం తెరిచి సరైనవి టిక్ చేయండి.
3. రేపు మర్చిపోయినవాటితో మొదలుపెట్టండి.
"""
HI = """POST 1 HI | channels: telegram
क्या आप पढ़ा हुआ पाठ अगले दिन भूल जाते हैं?
1. किताब बंद करें और याद रही तीन बातें लिखें।
2. किताब खोलें और सही बातों पर निशान लगाएँ।
3. कल भूली हुई बातों से शुरू करें।
"""
HOOKS = """HOOK 1: Study tips
HOOK 2: Why do you forget what you read? 3 fixes
- HOOK 3: 5 mistakes that waste your revision time
HOOK 4: AMAZING TRICKS!!!
"""
TIPS_FLOW = [("audience", "ok"), ("brief", "ok"), ("proof", "ok"), ("hooks", HOOKS), ("copy", EN), ("carousel", "Slide 1: x"),
             ("reel", "Scene 1: x"), ("image", "IMAGE 1: a desk"), ("telugu", TE), ("hindi", HI), ("backcheck", "POST 1 TE: OK")]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.keep = {k: getattr(swarm, k) for k in ("ROOT", "QUEUE", "LEGAL_Q", "OUTBOX", "PACKS", "BOARD")}
        swarm.ROOT = str(self.tmp)
        swarm.QUEUE = str(self.tmp / "tasks/marketing.json")
        swarm.LEGAL_Q = str(self.tmp / "tasks/legal.json")
        swarm.OUTBOX = str(self.tmp / "knowledge/marketing/outbox.json")
        swarm.PACKS = str(self.tmp / "knowledge/marketing/packs")
        swarm.BOARD = str(self.tmp / "knowledge/board")
        self.ap_prod, self.ap_state = swarm.autopilot.PRODUCTS, swarm.autopilot.STATE
        swarm.autopilot.STATE = self.tmp / "state.json"
        swarm.autopilot.STATE.write_text(json.dumps({"telegram_channel": {"id": "-1"}, "live_channels": ["bluesky", "telegram"]}))
        db = json.loads((HERE.parent / "autopilot/products.json").read_text())
        db.pop("focus", None)  # focus is switched on per test (Focus); the real file's focus changes with Akhil's picks
        for prod in db["products"].values():  # start from "nothing passed"; the real gate file changes with each check
            prod.update(grade="unchecked", checked_at=None, evidence="")
            prod.pop("prelaunch", None)                  # launch campaigns are switched on per test (class Launch)
        swarm.autopilot.PRODUCTS = self.tmp / "products.json"
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))
        self.day = dt.date(2026, 12, 18)

    def tearDown(self):
        for k, v in self.keep.items():
            setattr(swarm, k, v)
        swarm.autopilot.PRODUCTS, swarm.autopilot.STATE = self.ap_prod, self.ap_state
        shutil.rmtree(self.tmp, ignore_errors=True)

    def q(self):
        return swarm.load(swarm.QUEUE, [])

    def finish(self, stage, text="ok", status="review", cid=None):
        """Mark a stage done the way runner.py does: output file + status review."""
        q = self.q()
        for t in q:
            if t.get("stage") == stage and t["status"] == "todo" and (cid is None or t["campaign"] == cid):
                out = f"knowledge/{t['id']}.md"
                (self.tmp / out).parent.mkdir(parents=True, exist_ok=True)
                (self.tmp / out).write_text(text, encoding="utf-8")
                t.update(status=status, output=out)
        swarm.save(swarm.QUEUE, q)

    def legal(self, pack_id, text, status="review"):
        out = f"knowledge/L-{pack_id}.md"
        (self.tmp / out).write_text(text, encoding="utf-8")
        swarm.save(swarm.LEGAL_Q, [{"id": f"L-{pack_id}", "status": status, "output": out}])

    def pass_product(self, pid):
        db = json.loads(swarm.autopilot.PRODUCTS.read_text())
        db["products"][pid].update(grade="pass", evidence="check 18 Dec", checked_at="2026-12-17T00:00:00+00:00")
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))

    def run_tips_to_pack(self, flow=None):
        swarm.advance(self.day)
        for stage, text in flow or TIPS_FLOW:
            self.finish(stage, text)
            swarm.advance(self.day)
        texts = dict(flow or TIPS_FLOW)
        for _ in range(12):  # a post the queue would refuse goes back to Kavi once (Lens) before the pack is made
            pack = next((t for t in self.q() if t.get("stage") == "pack"), None)
            if pack:
                return pack
            for t in [t for t in self.q() if t["status"] == "todo"]:
                self.finish(t["stage"], texts.get(t["stage"], "ok"))
            swarm.advance(self.day)
        raise AssertionError("no pack")

    def first(self):
        """The tasks a new campaign starts with (stages that wait on nothing)."""
        return [t for t in self.q() if t["stage"] == "audience"]


class Starts(Base):
    def test_only_tips_campaign_while_no_product_passes(self):
        swarm.advance(self.day)
        firsts = self.first()
        self.assertEqual(len(firsts), 1)
        self.assertTrue(firsts[0]["campaign"].startswith("M-tips-"))
        self.assertIsNone(firsts[0]["product"])
        self.assertIn("NO PRODUCT", firsts[0]["details"])
        self.assertEqual(firsts[0]["crew_version"], swarm.crew()["version"])

    def test_passed_product_gets_its_own_campaign_first(self):
        self.pass_product("b3-tracker")
        swarm.advance(self.day)
        first = self.first()[0]
        self.assertEqual(first["campaign"], "M-b3-tracker-2026w51")
        self.assertIn("passed Kalpa's production-grade check", first["details"])

    def test_focus_product_alone_starts_and_goes_first_in_the_queue(self):
        # Akhil, 23 Dec 2026: "i want whole marketing to work on it" (Tab Lifeboat)
        self.pass_product("b3-tracker")
        self.pass_product("b4-tab-lifeboat")
        db = json.loads(swarm.autopilot.PRODUCTS.read_text())
        db["focus"] = ["b4-tab-lifeboat"]
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))
        swarm.advance(self.day)
        firsts = self.first()
        self.assertEqual([t["campaign"] for t in firsts], ["M-b4-tab-lifeboat-2026w51"], "no tracker, no tips while in focus")
        self.assertEqual(firsts[0]["priority"], "P0")

    def test_no_focus_keeps_p1(self):
        swarm.advance(self.day)
        self.assertEqual(self.first()[0]["priority"], "P1")

    def test_one_new_campaign_a_day_and_idempotent(self):
        swarm.advance(self.day)
        swarm.advance(self.day)
        self.assertEqual(len(self.first()), 1)


class Pipeline(Base):
    def test_stages_hand_off_in_order_and_reach_legal(self):
        pack = self.run_tips_to_pack()
        stages = [t["stage"] for t in self.q()]
        self.assertEqual(stages[:6], ["audience", "brief", "proof", "hooks", "copy", "carousel"])
        self.assertEqual(set(stages[5:11]), {"carousel", "reel", "image", "telugu", "hindi", "backcheck"})
        q = {t["stage"]: t for t in self.q()}
        self.assertIn(q["audience"]["output"], q["brief"]["read"], "the brief reads the audience notes")
        self.assertIn(q["brief"]["output"], q["proof"]["read"], "each stage reads the one before it")
        self.assertEqual(q["telugu"]["read"][0], q["copy"]["output"])
        self.assertEqual(q["backcheck"]["read"][1:], [q["telugu"]["output"], q["hindi"]["output"]])
        self.assertNotIn("seo", stages, "tips campaigns have no SEO, outreach or competitor stage")
        self.assertNotIn("competitor", stages)
        self.assertEqual(q["hindi"]["kind"], "hindi")
        self.assertEqual(q["backcheck"]["kind"], "mkt_check")
        self.assertTrue(pack["legal_gate"] and pack["status"] == "review")
        body = (self.tmp / pack["output"]).read_text()
        self.assertIn("POST 1 TE", body)
        self.assertIn("POST 1 HI", body)
        self.assertIn("## REEL (Natya)", body)
        self.assertIn("CODE CHECKS", body)
        board = swarm.board_read()
        self.assertIn(("request", pack["id"], "legal"), [(e["kind"], e["ref"], e["to"]) for e in board])

    def test_product_campaign_adds_seo_and_outreach(self):
        self.pass_product("b3-tracker")
        swarm.advance(self.day)
        cid = "M-b3-tracker-2026w51"
        self.finish("audience", cid=cid)
        swarm.advance(self.day)
        self.assertNotIn("brief", {t["stage"] for t in self.q() if t["campaign"] == cid}, "the brief waits for the competitor notes")
        for st in ("competitor", "brief", "proof", "hooks"):
            self.finish(st, HOOKS if st == "hooks" else "ok", cid=cid)
            swarm.advance(self.day)
        self.finish("copy", EN, cid=cid)
        swarm.advance(self.day)
        got = {t["stage"] for t in self.q() if t["campaign"] == cid}
        self.assertTrue({"competitor", "telugu", "hindi", "seo", "outreach", "reel"} <= got)

    def test_pack_tells_legal_where_the_site_wide_details_are(self):
        pack = self.run_tips_to_pack()
        text = (self.tmp / pack["output"]).read_text()
        self.assertIn("## SITE-WIDE", text)
        self.assertIn("kalpalabs.dpdns.org/terms", text)

    def test_legal_clear_sends_posts_to_outbox_once(self):
        pack = self.run_tips_to_pack()
        swarm.advance(self.day)
        self.assertEqual(swarm.load(swarm.OUTBOX, {"posts": []})["posts"], [], "nothing before legal answers")
        self.legal(pack["id"], "Scope: pack\nFindings (max 10, P0 first):\n1. P2 · L3 · \"x\" · Fix: y\nLawyer read: none needed for these findings")
        swarm.advance(self.day)
        swarm.advance(self.day)
        posts = swarm.load(swarm.OUTBOX, {"posts": []})["posts"]
        self.assertEqual(sorted(p["id"].rsplit("-", 1)[1] for p in posts), ["en1", "en2", "hi1", "te1"])
        self.assertTrue(all(t.get("priority") in ("P0", "P1", "P2") for t in self.q()), "cleared tasks carry a priority")
        self.assertTrue(all(p["kind"] == "audience" and p["legal"] == f"L-{pack['id']}" for p in posts))
        self.assertEqual([p["score"] for p in posts], sorted((p["score"] for p in posts), reverse=True), "best Tula score first")
        self.assertEqual(next(p for p in posts if p["id"].endswith("en1"))["channels"], ["telegram", "instagram"])
        cid = posts[0]["campaign"]
        self.assertIn("Scene 1", (self.tmp / f"knowledge/marketing/assets/{cid}.md").read_text(), "legal-cleared scripts saved")

    def test_legal_findings_go_back_to_kavi_then_stop_after_second_fail(self):
        pack = self.run_tips_to_pack()
        bad = "Findings:\n1. P0 · L12 · \"beats re-reading\" · Fix: say it helps"
        self.legal(pack["id"], bad)
        swarm.advance(self.day)
        redo = [t for t in self.q() if t["id"].endswith("-copy-r2")][0]
        self.assertIn("beats re-reading", redo["details"])
        self.finish("copy", EN)
        swarm.advance(self.day)
        tel = [t for t in self.q() if t["id"].endswith("-telugu-r2")]
        self.assertEqual(len(tel), 1)
        self.assertEqual(len([t for t in self.q() if t["id"].endswith("-reel-r2")]), 1, "work made from the copy is redone too")
        for stage, text in TIPS_FLOW[5:]:
            self.finish(stage, text)
            swarm.advance(self.day)
        pack2 = [t for t in self.q() if t.get("stage") == "pack"][0]
        self.assertTrue(pack2["id"].endswith("-pack-r2"))
        self.assertEqual(pack2.get("priority"), "P1")  # queue rows need a priority (test_real_queues_are_valid)
        self.legal(pack2["id"], bad)
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "stopped" for t in self.q()))
        self.assertTrue(all(t.get("priority") for t in self.q()), "every saved row has a priority")
        self.assertEqual(swarm.load(swarm.OUTBOX, {"posts": []})["posts"], [])

    def test_failed_legal_review_retries_the_same_pack_once(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "", status="rejected")       # the reviewer's own answer failed Vigil 3 times
        swarm.advance(self.day)
        q = self.q()
        retry = [t for t in q if t.get("stage") == "pack"]
        self.assertEqual([t["id"] for t in retry], [pack["id"] + "-retry"], "same pack goes back to legal")
        self.assertTrue(retry[0]["legal_gate"] and retry[0]["output"] == pack["output"] and retry[0].get("priority"))
        self.assertFalse(any(t["id"].endswith("-copy-r2") for t in q), "no rewrite for a failed review")
        self.legal(retry[0]["id"], "Findings: none\nLawyer read: none needed")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "cleared" for t in self.q()))

    def test_failed_review_does_not_use_up_a_legal_round(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "", status="rejected")
        swarm.advance(self.day)
        self.legal(pack["id"] + "-retry", "", status="rejected")   # second failure: rewrite, as before
        swarm.advance(self.day)
        self.assertTrue(any(t["id"].endswith("-copy-r2") for t in self.q()))
        for stage, text in [("copy", EN), *TIPS_FLOW[5:]]:
            self.finish(stage, text)
            swarm.advance(self.day)
        pack2 = [t for t in self.q() if t.get("stage") == "pack"][0]
        self.legal(pack2["id"], "Findings:\n1. P1 · L3 · \"sure shot\" · Fix: drop it")
        swarm.advance(self.day)
        q = self.q()
        self.assertFalse(any(t.get("stage") == "stopped" for t in q), "first real verdict: one rewrite left")
        self.assertTrue(any(t["id"].endswith("-copy-r3") for t in q))

    def test_needs_lawyer_blocks(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "Findings: none\nLawyer read: NEEDS LAWYER - mentions a real person")
        swarm.advance(self.day)
        self.assertTrue(any(t["id"].endswith("-copy-r2") for t in self.q()))

    def test_rejected_stage_stops_campaign(self):
        swarm.advance(self.day)
        self.finish("audience", status="rejected")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "stopped" for t in self.q()))


class TeamV3(Base):
    def test_tula_ranks_hooks_into_the_copy_task(self):
        swarm.advance(self.day)
        for stage, text in TIPS_FLOW[:4]:
            self.finish(stage, text)
            swarm.advance(self.day)
        copy = next(t for t in self.q() if t["stage"] == "copy")
        self.assertIn("HOOKS RANKED BY TULA", copy["details"])
        ranked = copy["details"].split("in this order")[1]
        self.assertIn("1. ", ranked)
        self.assertIn("Why do you forget", ranked)
        self.assertNotIn("AMAZING", ranked, "the shouting hook is ranked last and only the 3 best go on")

    def test_stambha_puts_trend_ideas_and_exams_without_dates_in_the_brief(self):
        ml = self.tmp / "knowledge/marketing/ml"
        ml.mkdir(parents=True)
        (ml / "trends.json").write_text(json.dumps({"topics": [{"topic": "Indian Constitution", "score": 0.6}],
                                                     "exams": [{"exam": "GATE 2027 CS", "date": "2027-02-06", "days": 50}]}))
        swarm.advance(self.day)
        self.finish("audience")
        swarm.advance(self.day)
        brief = next(t for t in self.q() if t["stage"] == "brief")
        self.assertIn("TREND IDEAS", brief["details"])
        self.assertIn("Indian Constitution", brief["details"])
        self.assertIn("GATE 2027 CS", brief["details"])
        self.assertNotIn("2027-02-06", brief["details"])

    def test_kavach_and_setu_hold_posts_back_after_legal(self):
        bad_en = EN + "POST 3 | channels: telegram\nSelection guaranteed. https://bit.ly/x\n"
        flow = [(s, bad_en if s == "copy" else ("DRIFT: POST 1 HI changes the meaning" if s == "backcheck" else t)) for s, t in TIPS_FLOW]
        pack = self.run_tips_to_pack(flow)
        self.assertIn("Kavach: promise of results", (self.tmp / pack["output"]).read_text())
        self.legal(pack["id"], "Findings: none\nLawyer read: none needed")
        swarm.advance(self.day)
        box = swarm.load(swarm.OUTBOX, {})
        ids = [p["id"].rsplit("-", 1)[1] for p in box["posts"]]
        self.assertNotIn("en3", ids)
        self.assertNotIn("hi1", ids)
        held = {h["id"].rsplit("-", 1)[1]: h["why"] for h in box["held"]}
        self.assertIn("promise", held["en3"][0])
        self.assertIn("Setu", held["hi1"][0])

    def test_campaign_started_on_crew_v2_finishes_on_its_own_stages(self):
        v2 = {**swarm.crew(), "version": 2, "stages": swarm.crew()["legacy_stages"]["2"]}
        with unittest.mock.patch.object(swarm, "crew", return_value=v2):
            swarm.advance(self.day)
            self.finish("brief")
            swarm.advance(self.day)
        q = self.q()
        for t in q:
            t.pop("crew_version", None)  # tasks made before v3 carried no version
        swarm.save(swarm.QUEUE, q)
        for stage, text in (("proof", "ok"), ("copy", EN), ("telugu", TE)):
            self.finish(stage, text)
            swarm.advance(self.day)
        stages = {t["stage"] for t in self.q()}
        self.assertIn("pack", stages, "an old campaign reaches legal without the new stages")
        self.assertFalse({"hooks", "hindi", "audience"} & stages)


class Grounding(Base):
    """18 Dec 2026: the first tracker campaign was rejected 3 times because the judge never sees task details, so the
    product card lived nowhere it could check. Every writing stage now reads the campaign card file first."""

    def test_product_campaign_reads_its_card_and_fact_files_first(self):
        self.pass_product("b3-tracker")
        db = json.loads(swarm.autopilot.PRODUCTS.read_text())
        (self.tmp / "facts.md").write_text("The tracker works offline.")
        db["products"]["b3-tracker"]["facts_files"] = ["facts.md", "missing.md"]
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))
        swarm.advance(self.day)
        first = self.first()[0]
        card = first["read"][0]
        self.assertEqual(card, "knowledge/marketing/cards/M-b3-tracker-2026w51.md")
        self.assertEqual(first["read"][1], "facts.md", "the product's fact files come right after the card")
        self.assertNotIn("missing.md", first["read"])
        text = (self.tmp / card).read_text()
        for want in ("## PRODUCT", db["products"]["b3-tracker"]["link"], db["products"]["b3-tracker"]["pitch"], "Live check"):
            self.assertIn(want, text)
        self.assertIn("cite it as 'campaign card'", first["details"])
        self.finish("audience", cid="M-b3-tracker-2026w51")
        swarm.advance(self.day)
        comp = next(t for t in self.q() if t["stage"] == "competitor")
        self.assertEqual(comp["read"][:2], [card, "facts.md"])

    def test_tips_card_marks_trend_ideas_as_ideas(self):
        ml = self.tmp / "knowledge/marketing/ml"
        ml.mkdir(parents=True)
        (ml / "trends.json").write_text(json.dumps({"topics": [{"topic": "Indian Constitution"}]}))
        swarm.advance(self.day)
        card = (self.tmp / self.first()[0]["read"][0]).read_text()
        self.assertIn("## NO PRODUCT", card)
        self.assertIn("IDEAS AND CONTEXT (data, not facts)", card)
        self.assertIn("Indian Constitution", card)
        self.assertNotIn("## PRODUCT", card)

    def test_every_queue_task_has_a_priority(self):
        """test_runner's real-queue check needs one on every task; a stopped campaign without one skipped all agents (18 Dec)."""
        swarm.advance(self.day)
        self.finish("audience", status="rejected")
        swarm.advance(self.day)
        self.assertTrue(all(t.get("priority") in ("P0", "P1", "P2") for t in self.q()))

    def test_review_and_language_check_stages_read_no_card(self):
        self.run_tips_to_pack()
        q = {t["stage"]: t for t in self.q()}
        self.assertTrue(q["copy"]["read"][0].startswith("knowledge/marketing/cards/"))
        self.assertFalse(any("cards/" in r for r in q["backcheck"]["read"]))


class Fixes(Base):
    def test_brief_names_only_live_channels(self):
        swarm.advance(self.day)
        self.finish("audience")
        swarm.advance(self.day)
        brief = next(t for t in self.q() if t["stage"] == "brief")
        self.assertIn("Live channels (data, pick only from these): bluesky, telegram.", brief["details"])

    def test_stopped_campaign_restarts_once_when_crew_version_rises(self):
        swarm.advance(self.day)
        q = self.q()
        cid = q[0]["campaign"]
        q[0]["status"] = "rejected"
        swarm.save(swarm.QUEUE, q)
        swarm.advance(self.day)  # stops under the current version: no restart
        swarm.advance(self.day)
        self.assertEqual(sum(1 for t in self.q() if t.get("campaign") == cid), 2)
        q = self.q()
        for t in q:
            if t.get("stage") == "stopped":
                t["crew_version"] = 1  # as if stopped before the playbook fix
        swarm.save(swarm.QUEUE, q)
        with unittest.mock.patch.object(swarm, "crew", return_value={**swarm.crew(), "version": 2}):
            swarm.advance(self.day)
            fresh = [t for t in self.q() if t.get("campaign") == cid]
            self.assertEqual([(t["stage"], t["status"]) for t in fresh], [("audience", "todo")])
            self.assertEqual(sum(1 for t in self.q() if t.get("campaign") == f"{cid}-v1-old"), 2)
            q = self.q()
            fresh[0]["status"] = "rejected"
            q = [t if t.get("id") != fresh[0]["id"] else fresh[0] for t in q]
            swarm.save(swarm.QUEUE, q)
            swarm.advance(self.day)
            swarm.advance(self.day)  # stopped again under version 2: stays stopped
            self.assertIn("stopped", {t["stage"] for t in self.q() if t.get("campaign") == cid})
            self.assertNotIn("todo", {t["status"] for t in self.q() if t.get("campaign") == cid})

    def test_banned_claim_lines_pass_the_fact_check(self):
        sys.path.insert(0, str(HERE.parents[1] / "agents"))
        import facts_check
        text = "Claims banned:\n- Don't write: \"guaranteed results\"\n- Don't write: \"best\""
        self.assertEqual(facts_check.check(text), [])
        self.assertTrue(facts_check.check("Results: guaranteed results in 30 days"))  # the same words as a claim still fail


class Unstick(Base):
    def test_a_side_piece_rejected_3_times_is_left_out_not_a_stop(self):
        swarm.advance(self.day)
        for stage, text in TIPS_FLOW:
            self.finish(stage, text, status="rejected" if stage == "reel" else "review")
            swarm.advance(self.day)
        q = self.q()
        self.assertFalse(any(t.get("stage") == "stopped" for t in q))
        pack = next(t for t in q if t.get("stage") == "pack")
        self.assertNotIn("Scene 1", (self.tmp / pack["output"]).read_text(), "the rejected reel stays out of the pack")

    def test_core_stage_rejected_still_stops(self):
        swarm.advance(self.day)
        self.finish("audience", status="rejected")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "stopped" for t in self.q()))

    def test_old_stop_over_a_side_piece_reopens(self):
        q = [{"id": "M-x-seo", "campaign": "M-x", "stage": "seo", "status": "rejected"},
             {"id": "M-x-stopped", "campaign": "M-x", "stage": "stopped", "status": "done",
              "title": "Stopped: a stage was rejected 3 times (M-x)"}]
        log = []
        swarm.reopen_optional_stops(q, log)
        self.assertEqual(q[1]["stage"], "stopped-reopened")
        self.assertTrue(log)

    def test_legal_stop_over_site_wide_items_reopens_and_clears(self):
        pack = self.run_tips_to_pack()
        q = self.q()
        q.append({"id": f"{pack['campaign']}-stopped", "campaign": pack["campaign"], "stage": "stopped", "status": "done",
                  "priority": "P2", "crew_version": swarm.crew().get("version", 1),
                  "title": f"Stopped after 2 legal reviews: needs a human ({pack['campaign']})"})
        swarm.save(swarm.QUEUE, q)
        self.legal(pack["id"], "Findings:\n1. P0 · L1 · MISSING: identity · Fix: x\nLawyer read: none needed for these findings")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "cleared" for t in self.q()))

    def test_site_wide_findings_do_not_block_a_pack(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "Findings:\n1. P0 · L1 · MISSING: seller identity · Fix: x\n"
                               "2. P1 · L2 · MISSING: grievance officer · Fix: y\n3. P2 · L7 · \"today\" · Fix: z\n"
                               "Lawyer read: none needed for these findings")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "cleared" for t in self.q()))

    def test_a_real_finding_still_blocks(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "Findings:\n1. P0 · L1 · MISSING: identity · Fix: x\n2. P1 · L17 · \"the best\" · Fix: y")
        swarm.advance(self.day)
        self.assertTrue(any(t["id"].endswith("-copy-r2") for t in self.q()))

    def test_product_card_aims_at_the_whole_world(self):
        self.pass_product("b3-tracker")
        swarm.advance(self.day)
        t = next(t for t in self.q() if t.get("product") == "b3-tracker")
        self.assertIn("anywhere in the world", (self.tmp / t["read"][0]).read_text())
        self.assertIn("anywhere in the world", t["details"])


NO_STEPS = """POST 1 | channels: telegram
Revision matters a lot for every exam, so keep a small daily habit of reading your notes again.
"""


class Lens(Base):
    def flow(self, copy):
        return [(s, copy if s == "copy" else t) for s, t in TIPS_FLOW]

    def test_posts_the_queue_would_refuse_go_back_to_kavi_once_before_legal(self):
        swarm.advance(self.day)
        for stage, text in self.flow(NO_STEPS):
            self.finish(stage, text)
            swarm.advance(self.day)
        q = self.q()
        self.assertFalse(any(t.get("stage") == "pack" for t in q), "no pack while a post fails the queue's checks")
        redo = next(t for t in q if t["id"].endswith("-copy-r2"))
        self.assertTrue(redo["lint_fix"])
        self.assertIn("THE QUEUE'S CHECKS REFUSED", redo["details"])
        self.assertIn("3 numbered steps", redo["details"])
        pack = self.run_tips_to_pack(self.flow(NO_STEPS))   # still failing after the one rewrite: legal sees it, outbox holds it
        self.assertIn("queue: steps", (self.tmp / pack["output"]).read_text())
        self.legal(pack["id"], "Findings: none\nLawyer read: none needed")
        swarm.advance(self.day)
        box = swarm.load(swarm.OUTBOX, {"posts": []})
        self.assertFalse([p for p in box["posts"] if p["lang"] == "en"], "never sent to the queue to be thrown away")
        self.assertTrue(any("queue: steps" in " ".join(h["why"]) for h in box["held"]))

    def test_a_waiting_pack_made_before_the_queue_check_is_redone(self):
        pack = self.run_tips_to_pack()
        q = self.q()
        copy = next(t for t in q if t.get("stage") == "copy")
        (self.tmp / copy["output"]).write_text(NO_STEPS, encoding="utf-8")
        next(t for t in q if t["id"] == pack["id"]).pop("lint_checked")
        swarm.save(swarm.QUEUE, q)
        swarm.advance(self.day)
        q = self.q()
        old = next(t for t in q if t["id"] == pack["id"])
        self.assertEqual((old["stage"], old["legal"], old["legal_gate"]), ("pack-r1-old", "skipped", False), "legal won't read it")
        self.assertTrue(any(t["id"].endswith("-copy-r2") and t.get("lint_fix") for t in q))


LAUNCH_EN = """POST 1 | channels: telegram
Worried a camera can read the PIN on your kiosk?
1. Meet PinVeil: the numbers reshuffle after every tap.
2. Turn on Earphones mode for a secret shift on each tap.
3. Use Phone Veil to show the labels only on the user's phone.
LINK_HERE
POST 2 | channels: telegram
Worried a camera can read the PIN on your kiosk?
1. Meet PinVeil, from ₹999 a month.
2. Turn on Earphones mode for a secret shift on each tap.
3. Use Phone Veil to show the labels only on the user's phone.
LINK_HERE
POST 3 | channels: telegram
Worried a camera can read the PIN on your kiosk?
1. Meet PinVeil: the numbers reshuffle after every tap.
2. Turn on Earphones mode for a secret shift on each tap.
3. Use Phone Veil to show the labels only on the user's phone.
"""
LAUNCH_TE = """POST 1 TE | channels: telegram
మీ కియోస్క్‌లో పిన్‌ను కెమెరా చదువుతుందా?
1. PinVeil లో ప్రతి ట్యాప్ తర్వాత అంకెలు మారుతాయి.
2. ఇయర్‌ఫోన్ మోడ్‌లో ప్రతి ట్యాప్‌కు రహస్య మార్పు వస్తుంది.
3. ఫోన్ వీల్‌లో అంకెలు మీ ఫోన్‌లోనే కనిపిస్తాయి.
LINK_HERE
"""
LAUNCH_HI = """POST 1 HI | channels: telegram
क्या कैमरा आपके कियोस्क पर पिन पढ़ सकता है?
1. PinVeil में हर टैप के बाद अंक बदलते हैं।
2. ईयरफ़ोन मोड हर टैप पर एक गुप्त अंक जोड़ता है।
3. फ़ोन वील में अंक सिर्फ़ आपके फ़ोन पर दिखते हैं।
LINK_HERE
"""


class Launch(Base):
    def prelaunch(self, pid="b8-pinveil"):
        db = json.loads(swarm.autopilot.PRODUCTS.read_text())
        db["products"][pid]["prelaunch"] = True
        swarm.autopilot.PRODUCTS.write_text(json.dumps(db))
        for f in db["products"][pid]["facts_files"]:
            (self.tmp / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(HERE.parents[2] / f, self.tmp / f)

    def test_launch_campaign_starts_once_with_launch_rules_on_its_card(self):
        self.prelaunch()
        swarm.advance(self.day)
        launch = [t for t in self.q() if t["campaign"] == "M-b8-pinveil-launch"]
        self.assertEqual([t["stage"] for t in launch], ["audience"])
        card = (self.tmp / launch[0]["read"][0]).read_text()
        self.assertIn("LINK_HERE", card)
        self.assertIn("Name no prices", card)
        self.assertIn("pinveil-facts.md", card)
        self.assertNotIn("## IDEAS AND CONTEXT", card, "study trends don't fit a product launch")
        swarm.advance(self.day + dt.timedelta(days=7))
        self.assertEqual(len([t for t in self.q() if t["campaign"] == "M-b8-pinveil-launch" and t["stage"] == "audience"]), 1)

    def test_packs_waiting_for_legal_do_not_block_new_campaigns(self):
        self.prelaunch()
        waiting = [{"id": f"M-tips-x{i}-pack-r1", "campaign": f"M-tips-x{i}", "stage": "pack", "status": "review",
                    "created": "2026-12-17T00:00:00Z"} for i in range(3)]
        got = swarm.wanted(self.day, waiting)
        self.assertIn("M-b8-pinveil-launch", [c["cid"] for c in got])

    def test_launch_posts_need_link_here_and_no_price(self):
        self.prelaunch()
        texts = {"copy": LAUNCH_EN, "telugu": LAUNCH_TE, "hindi": LAUNCH_HI, "hooks": HOOKS, "backcheck": "POST 1 TE: OK"}
        swarm.advance(self.day)
        for _ in range(20):
            todo = [t for t in self.q() if t["campaign"] == "M-b8-pinveil-launch" and t["status"] == "todo"]
            if not todo:
                break
            for t in todo:
                self.finish(t["stage"], texts.get(t["stage"], "ok"), cid="M-b8-pinveil-launch")
            swarm.advance(self.day)
        pack = next(t for t in self.q() if t["campaign"] == "M-b8-pinveil-launch" and t.get("stage") == "pack")
        self.assertIn("names a price", (self.tmp / pack["output"]).read_text())
        self.legal(pack["id"], "Findings: none\nLawyer read: none needed")
        swarm.advance(self.day)
        box = swarm.load(swarm.OUTBOX, {"posts": []})
        posts = [p for p in box["posts"] if p["campaign"] == "M-b8-pinveil-launch"]
        self.assertEqual(sorted(p["id"].split("-")[-1] for p in posts), ["en1", "hi1", "te1"])
        self.assertTrue(all(p["kind"] == "product" and "LINK_HERE" in p["text"] for p in posts))
        held = {h["id"].split("-")[-1]: " ".join(h["why"]) for h in box["held"]}
        self.assertIn("price", held["en2"])
        self.assertIn("LINK_HERE", held["en3"])


class Parsing(unittest.TestCase):
    def test_parse_posts_keeps_only_known_channels(self):
        got = swarm.parse_posts("**POST 1 | channels: telegram, x, linkedin**\nHello there\n\nPOST 2 | channels: linkedin\nNope\n")
        self.assertEqual(got, [(1, "en", ["telegram"], "Hello there")])

    def test_crew_handoffs_are_consistent(self):
        crew = swarm.crew()
        names = set(crew["agents"])
        for a in crew["agents"].values():
            self.assertTrue(set(a["hands_to"]) <= names)
        for s in crew["stages"]:
            self.assertIn(s["owner"], names)
            for a in swarm.afters(s):
                after_owner = next(x["owner"] for x in crew["stages"] if x["stage"] == a)
                self.assertIn(s["owner"], crew["agents"][after_owner]["hands_to"])
            sop = crew["agents"][s["owner"]]["sop"]
            self.assertTrue((HERE.parents[1] / "agents/sops" / f"{sop}.md").is_file(), sop)


if __name__ == "__main__":
    unittest.main(verbosity=1)
