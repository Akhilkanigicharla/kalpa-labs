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
Close the book and write three things you remember. Then check what you missed. https://t.me/kalpalabs
POST 2 | channels: threads
Study in short blocks with one small break. https://t.me/kalpalabs
"""
TE = """POST 1 TE | channels: telegram
పుస్తకం మూసి మీకు గుర్తున్న మూడు విషయాలు రాయండి. https://t.me/kalpalabs
"""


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

    def run_tips_to_pack(self):
        swarm.advance(self.day)
        self.finish("brief")
        swarm.advance(self.day)
        self.finish("proof")
        swarm.advance(self.day)
        self.finish("copy", EN)
        swarm.advance(self.day)
        self.finish("telugu", TE)
        swarm.advance(self.day)
        return next(t for t in self.q() if t.get("stage") == "pack")


class Starts(Base):
    def test_only_tips_campaign_while_no_product_passes(self):
        swarm.advance(self.day)
        briefs = [t for t in self.q() if t["stage"] == "brief"]
        self.assertEqual(len(briefs), 1)
        self.assertTrue(briefs[0]["campaign"].startswith("M-tips-"))
        self.assertIsNone(briefs[0]["product"])
        self.assertIn("NO PRODUCT", briefs[0]["details"])

    def test_passed_product_gets_its_own_campaign_first(self):
        self.pass_product("b3-tracker")
        swarm.advance(self.day)
        brief = [t for t in self.q() if t["stage"] == "brief"][0]
        self.assertEqual(brief["campaign"], "M-b3-tracker-2026w51")
        self.assertIn("passed Kalpa's production-grade check", brief["details"])

    def test_one_new_campaign_a_day_and_idempotent(self):
        swarm.advance(self.day)
        swarm.advance(self.day)
        self.assertEqual(len([t for t in self.q() if t["stage"] == "brief"]), 1)


class Pipeline(Base):
    def test_stages_hand_off_in_order_and_reach_legal(self):
        pack = self.run_tips_to_pack()
        stages = [t["stage"] for t in self.q()]
        self.assertEqual(stages[:4], ["brief", "proof", "copy", "telugu"])
        q = {t["stage"]: t for t in self.q()}
        self.assertIn(q["brief"]["output"], q["proof"]["read"], "each stage reads the one before it")
        self.assertEqual(q["telugu"]["read"][0], q["copy"]["output"])
        self.assertNotIn("seo", stages, "tips campaigns have no SEO or outreach stage")
        self.assertTrue(pack["legal_gate"] and pack["status"] == "review")
        body = (self.tmp / pack["output"]).read_text()
        self.assertIn("POST 1 TE", body)
        board = swarm.board_read()
        self.assertIn(("request", pack["id"], "legal"), [(e["kind"], e["ref"], e["to"]) for e in board])

    def test_product_campaign_adds_seo_and_outreach(self):
        self.pass_product("b3-tracker")
        swarm.advance(self.day)
        for st in ("brief", "proof"):
            self.finish(st, cid="M-b3-tracker-2026w51")
            swarm.advance(self.day)
        self.finish("copy", EN, cid="M-b3-tracker-2026w51")
        swarm.advance(self.day)
        got = {t["stage"] for t in self.q() if t["campaign"] == "M-b3-tracker-2026w51"}
        self.assertTrue({"telugu", "seo", "outreach"} <= got)

    def test_legal_clear_sends_posts_to_outbox_once(self):
        pack = self.run_tips_to_pack()
        swarm.advance(self.day)
        self.assertEqual(swarm.load(swarm.OUTBOX, {"posts": []})["posts"], [], "nothing before legal answers")
        self.legal(pack["id"], "Scope: pack\nFindings (max 10, P0 first):\n1. P2 · L3 · \"x\" · Fix: y\nLawyer read: none needed for these findings")
        swarm.advance(self.day)
        swarm.advance(self.day)
        posts = swarm.load(swarm.OUTBOX, {"posts": []})["posts"]
        self.assertEqual([p["id"].rsplit("-", 1)[1] for p in posts], ["en1", "en2", "te1"])
        self.assertTrue(all(p["kind"] == "audience" and p["legal"] == f"L-{pack['id']}" for p in posts))
        self.assertEqual(posts[0]["channels"], ["telegram", "instagram"])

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
        self.finish("telugu", TE)
        swarm.advance(self.day)
        pack2 = [t for t in self.q() if t.get("stage") == "pack"][0]
        self.assertTrue(pack2["id"].endswith("-pack-r2"))
        self.assertEqual(pack2.get("priority"), "P1")  # queue rows need a priority (test_real_queues_are_valid)
        self.legal(pack2["id"], bad)
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "stopped" for t in self.q()))
        self.assertEqual(swarm.load(swarm.OUTBOX, {"posts": []})["posts"], [])

    def test_needs_lawyer_blocks(self):
        pack = self.run_tips_to_pack()
        self.legal(pack["id"], "Findings: none\nLawyer read: NEEDS LAWYER - mentions a real person")
        swarm.advance(self.day)
        self.assertTrue(any(t["id"].endswith("-copy-r2") for t in self.q()))

    def test_rejected_stage_stops_campaign(self):
        swarm.advance(self.day)
        self.finish("brief", status="rejected")
        swarm.advance(self.day)
        self.assertTrue(any(t.get("stage") == "stopped" for t in self.q()))


class Fixes(Base):
    def test_brief_names_only_live_channels(self):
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
            self.assertEqual([(t["stage"], t["status"]) for t in fresh], [("brief", "todo")])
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
            if s["after"]:
                after_owner = next(x["owner"] for x in crew["stages"] if x["stage"] == s["after"])
                self.assertIn(s["owner"], crew["agents"][after_owner]["hands_to"])
            sop = crew["agents"][s["owner"]]["sop"]
            self.assertTrue((HERE.parents[1] / "agents/sops" / f"{sop}.md").is_file(), sop)


if __name__ == "__main__":
    unittest.main(verbosity=1)
