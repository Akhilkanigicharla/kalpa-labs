#!/usr/bin/env python3
"""Akhil's yes without Claude (merge_card.py, 25 Dec 2026). First lock: only a change on the read-and-ready list (server
only) at that exact commit gets a card. Second locks: our own repository and accounts into main; every named check
passed; never payments, databases, prices, keys, accounts, trading, workflows, the brain, timers, checks, rules, legal,
posts or messages, renames or deletions, money or keys in the changed lines; the card's stamp is checked at the tap. When
main is red after such a merge he gets an Undo card; nothing is reverted without his tap. The second reader's cases from
two rounds (pr349_failing_cases.py 13:00 IST, pr349_failing_cases_2.py 13:30 IST) are here as tests."""
import json, os, unittest

import merge_card as M
from testkit import OWNER, R, make

HEAD, MERGE = "a" * 40, "b" * 40
WORDS = "The Oracle timer starts paid Map Story orders every 15 minutes."
READY = {"346": {"sha": HEAD, "words": WORDS, "by": "claude", "at": "2026-12-25T07:00:00Z"}}
GOOD = ["gate", "hygiene", "engineering", "kits", "local-arm"]


def full(title="Map Story orders on time", login="Akhilkanigicharla", fork=False, draft=False, base="main", head=HEAD):
    repo = {"full_name": "someone/kalpa-labs" if fork else "Akhilkanigicharla/kalpa-labs"}
    return {"number": 346, "title": title, "body": "After: anything the author likes.", "draft": draft, "state": "open",
            "user": {"login": login}, "head": {"sha": head, "repo": repo},
            "base": {"ref": base, "repo": {"full_name": "Akhilkanigicharla/kalpa-labs"}}}


def checks(conclusions=None, names=GOOD):
    conclusions = conclusions or {}
    return [{"name": n, "status": "completed", "conclusion": conclusions.get(n, "skipped" if n == "local-arm" else "success")}
            for n in names]


def mod(path, patch="+a clearer sentence", **kw):
    return [{"filename": path, "status": "modified", "sha": "f1", "additions": 1, "deletions": 1, "patch": patch, **kw}]


FILES = mod("08-microapps/map-story/README.md")


def pr():
    return {"number": 346, "title": "Map Story orders on time", "draft": False, "_merge": {"ok": True, "sha": HEAD, "checks": 5}}


def why(rows=FILES, pull=None, runs=None, ready=READY):
    return M.why_not(pull or full(), rows, checks() if runs is None else runs, ready)


class FirstLock(unittest.TestCase):
    def test_only_a_listed_exact_commit_may_have_a_card(self):
        self.assertEqual(why(), "")
        self.assertIn("read-and-ready", why(ready={}))
        self.assertIn("read-and-ready", why(pull=full(head="c" * 40)))  # a new commit drops it off the list


class SecondLocks(unittest.TestCase):
    def test_own_repository_accounts_and_main(self):
        self.assertIn("our own", why(pull=full(fork=True)))
        self.assertIn("our own", why(pull=full(login="stranger")))
        self.assertIn("into main", why(pull=full(base="rebuild/chart-story-2026-12-23")))

    def test_named_checks_must_exist_and_pass(self):
        self.assertIn("did not run", why(runs=[]))
        self.assertIn("engineering missing", why(runs=checks(names=["gate", "hygiene"])))
        for bad in ("cancelled", "stale", "neutral", "skipped", "action_required"):
            self.assertIn(f"is {bad}", why(runs=checks({"hygiene": bad})), bad)
        self.assertIn("is cancelled", why(runs=checks({"kits": "cancelled"})))
        self.assertIn("is running", why(runs=[dict(c, status="in_progress") if c["name"] == "kits" else c for c in checks()]))

    def test_the_second_readers_paths(self):
        for p in ("00-hq/site/netlify/functions/app-pay.mjs", "00-hq/site/netlify/functions/app-order.mjs",
                  "00-hq/site/netlify/functions/app-paypal-capture.mjs", "00-hq/site/netlify/functions/app-dodo-webhook.mjs",
                  "00-hq/site/netlify/functions/kit-pay.mjs", "00-hq/site/netlify/functions/_kits/webhook.mjs",
                  "00-hq/site/netlify/functions/_pinveil/passkeys.mjs", "00-hq/site/netlify/functions/tlb-key.mjs",
                  "00-hq/design/render_pay_pages.mjs", "01-botbhai/botbhai/core/billing.js", "01-botbhai/botbhai/core/functions/paid.js",
                  "01-botbhai/botbhai/supabase/schema.sql", "02-jobcard/supabase/migrations/0001_security.sql",
                  "04-extensions/src/lib/apppay.ts", "04-extensions/src/lib/licence.ts", "04-extensions/src/lib/oauth.ts",
                  "03-kits/delivery/kit-mailer.gs", "00-hq/oracle-coder/kalpa-coder.service",
                  "00-hq/n8n-selfhost/workflows/ceo-daily-update.json", "00-hq/autoship/policy.json", "00-hq/site/netlify.toml",
                  "00-hq/site/terms.html", "00-hq/site/package.json", "00-hq/quality/standard/standard_gate.py",
                  "00-hq/quality/standard/master.json", ".gitleaksignore", "01-botbhai/botbhai/core/functions/telegram.js",
                  "01-botbhai/botbhai/social/poster.py",
                  # and the first review's
                  ".github/workflows/brain.yml", "00-hq/brain/merge_card.py", "00-hq/n8n-oracle/kalpa_timer.py",
                  "00-hq/n8n-oracle/bootstrap.sh", "CLAUDE.md", ".claude/settings.json", "00-hq/brain-watch/worker.js",
                  "00-hq/status/money-loop.json", "04-extensions/prices.json", "07-trading/ea/phase5/EA.mq5",
                  "00-hq/marketing/autopilot/queue.json", "05-deals/site/src/bot/channel.py", "00-hq/tools/file_size_check.py"):
            with self.subTest(p):
                self.assertTrue(why(mod(p)))

    def test_the_second_readers_titles(self):
        for t in ("Cheaper Tab Lifeboat plan: ₹299 to ₹99", "Rotate the bot tokens", "Clean up API keys", "Refunds page wording",
                  "Billing fixes", "Removes the old gallery", "Deleted sections tidy", "New discount for kits",
                  "Checkout button colour", "Password reset", "Publishes the launch note", "Payouts file", "New Tab Lifeboat prices"):
            with self.subTest(t):
                self.assertTrue(why(pull=full(title=t)))

    def test_renames_deletions_and_mostly_deleting(self):
        self.assertIn("renames", why([{"filename": "docs/old.html", "previous_filename": "00-hq/site/index.html",
                                       "status": "renamed", "patch": ""}]))
        self.assertIn("deletes", why([{"filename": "08-microapps/qr/index.html", "status": "removed"}]))
        self.assertIn("takes something out", why(mod("08-microapps/qr/index.html", additions=2, deletions=80)))

    def test_taking_something_out_of_a_page(self):
        self.assertTrue(why(mod("00-hq/site/index.html", additions=2, deletions=300) + mod("docs/notes.md", additions=400, deletions=0)))
        self.assertTrue(why(mod("00-hq/site/index.html", patch="-<section>trees</section>", additions=0, deletions=20)))
        self.assertTrue(why(mod("00-hq/site/index.html", patch="-<p>Old words</p>\n+<p>New words</p>")))  # page text he saw
        self.assertEqual(why(mod("00-hq/site/index.html", patch="+<p>One more line</p>", additions=1, deletions=0)), "")

    def test_a_section_swapped_out_or_hidden(self):
        for name, patch in (("05-deals/site/src/pages/index.astro", "-<Trees/>\n+<br/>"),
                            ("08-microapps/x/index.html", "+<!--\n <section>trees</section>\n+-->"),
                            ("08-microapps/x/app.css", "+.trees{display:none}"), ("08-microapps/x/index.html", "+<div hidden>")):
            with self.subTest(name):
                self.assertTrue(why(mod(name, patch=patch)))

    def test_prices_written_other_ways(self):
        for line in ("-<b>&#8377;299</b>\n+<b>&#8377;99</b>", "+const label = '\\u20b9' + 99", "+  amount: 9900,", "+<b>€5</b>",
                     "+<b>£5</b>", "+<a href=\"https://kalpa.gumroad.com/l/x\">Get it</a>", "+<a href=\"upi://x?am=99\">Get it</a>",
                     " <span>₹</span>\n-<b>299</b>\n+<b>99</b>", "---cost: ₹299;"):
            with self.subTest(line):
                self.assertTrue(why(mod("08-microapps/x/index.html", patch=line)))

    def test_scripts_that_run_holding_secrets(self):
        for p in ("00-hq/agents/runner.py", "00-hq/launch/stage_site.sh", "00-hq/backups/backup.sh", "03-kits/job-alerts/alerts.py",
                  "08-microapps/map-story/service/worker.py"):
            with self.subTest(p):
                self.assertTrue(why(mod(p)))

    def test_money_and_keys_inside_the_changed_lines(self):
        self.assertIn("touch", why(mod("00-hq/site/botbhai/index.html", patch="-<b>₹4,999</b>\n+<b>₹49</b>")))
        self.assertIn("touch", why(mod("08-microapps/x/app.js", patch="+const k = 'rzp_live_x'")))
        self.assertIn("changed lines", why([{"filename": "08-microapps/x/big.bin", "status": "modified", "sha": "f"}]))


class Cards(unittest.TestCase):
    def setup(self, pull=None, files=FILES, runs=None, ready=READY):
        st = {"pull": pull or full(), "files": files, "runs": checks() if runs is None else runs, "fail": False}
        b, gh, tg = make([("GET", rf"/repos/{R}/pulls/346/files", lambda _: (502, {}) if st["fail"] else (200, st["files"])),
                          ("GET", rf"/repos/{R}/pulls/346$", lambda _: (200, st["pull"])),
                          ("GET", rf"/repos/{R}/commits/{HEAD}/check-runs", lambda _: (200, {"check_runs": st["runs"]})),
                          ("PUT", rf"/repos/{R}/pulls/346/merge", (200, {"sha": MERGE, "merged": True}))])
        st["ready"] = os.path.join(b.st.dir, "ready.json")
        with open(st["ready"], "w", encoding="utf-8") as fh:
            json.dump(ready, fh)
        return b, gh, tg, st

    def sent(self, tg):
        return [c for c in tg.calls if c[1].endswith("/sendMessage")][-1][2]["text"]

    def test_a_listed_green_change_gets_the_readers_words_and_merges_on_yes(self):
        b, gh, tg, _ = self.setup()
        self.assertEqual(M.offer(b, [pr()]), {})
        self.assertIn("What it does: " + WORDS, self.sent(tg))
        self.assertNotIn("anything the author likes", self.sent(tg))  # the description is not what he reads
        (aid, a), = b.st.d["approvals"].items()
        M.offer(b, [pr()])
        self.assertEqual(len(b.st.d["approvals"]), 1)
        a.update(status="approved", by=OWNER)
        self.assertEqual(b.execute(a), "Merged PR 346.")
        self.assertEqual(b.st.d["merged"]["346"]["sha"], MERGE)

    def test_not_on_the_list_no_card_and_nothing_said(self):
        b, _, tg, _ = self.setup(ready={})
        self.assertEqual(M.offer(b, [pr()]), {})
        self.assertEqual(b.st.d["approvals"], {})

    def test_a_network_blip_does_not_lose_the_card(self):
        b, _, _, st = self.setup()
        st["fail"] = True
        M.offer(b, [pr()])
        st["fail"] = False
        M.offer(b, [pr()])
        self.assertEqual(len(b.st.d["approvals"]), 1)

    def test_words_changed_after_the_card_merge_nothing_and_a_new_card_comes(self):
        b, gh, _, st = self.setup()
        M.offer(b, [pr()])
        (aid, a), = b.st.d["approvals"].items()
        a.update(status="approved", by=OWNER)
        with open(st["ready"], "w", encoding="utf-8") as fh:
            json.dump({"346": dict(READY["346"], words="It also switches on payments for everyone today.")}, fh)
        self.assertIn("changed since this card", b.execute(a))
        self.assertFalse([c for c in gh.calls if c[0] == "PUT"])
        M.offer(b, [pr()])  # the promised new card, with the new words
        self.assertTrue(any(x["card"]["words"].startswith("It also") for x in b.st.d["approvals"].values()))

    def test_a_check_cancelled_after_the_card_merges_nothing(self):
        b, gh, _, st = self.setup()
        M.offer(b, [pr()])
        (aid, a), = b.st.d["approvals"].items()
        a.update(status="approved", by=OWNER)
        st["runs"] = checks({"kits": "cancelled"})
        self.assertIn("is cancelled", b.execute(a))
        self.assertFalse([c for c in gh.calls if c[0] == "PUT"])

    def test_a_listed_change_that_breaks_a_lock_is_named_not_carded(self):
        b, _, tg, _ = self.setup(pull=full(fork=True))
        self.assertIn(346, M.offer(b, [pr()]))
        self.assertEqual(b.st.d["approvals"], {})
        self.assertIn("needs a person", self.sent(tg))

    def test_a_cancelled_check_that_passes_on_rerun_still_gets_its_card(self):
        b, _, _, st = self.setup(runs=checks({"kits": "cancelled"}))
        M.offer(b, [pr()])
        st["runs"] = checks()
        M.offer(b, [pr()])
        self.assertEqual(len(b.st.d["approvals"]), 1)

    def test_a_card_that_ran_out_is_offered_again(self):
        b, _, _, _ = self.setup()
        M.offer(b, [pr()])
        for a in b.st.d["approvals"].values():
            a.update(status="expired", expires="2026-12-20T00:00:00Z")
        M.offer(b, [pr()])
        self.assertTrue(any(a["status"] == "waiting" for a in b.st.d["approvals"].values()))

    def test_he_sees_all_the_readers_words(self):
        words = "It tidies the page. " * 18 + "WARNING: the old gallery goes."  # at the workflow's 400 limit
        b, _, tg, _ = self.setup(ready={"346": dict(READY["346"], words=words)})
        M.offer(b, [pr()])
        self.assertIn("WARNING: the old gallery goes.", self.sent(tg))
        b, _, tg, _ = self.setup(ready={"346": dict(READY["346"], words=words * 2)})
        self.assertIn("longer than a card", M.offer(b, [pr()])[346])

    def test_every_page_of_files_is_read(self):
        many = [dict(FILES[0], filename=f"08-microapps/x/{i}.md") for i in range(100)]
        b, gh, _, _ = self.setup()
        pages = {1: many, 2: mod("00-hq/brain/brain.py")}
        gh.table[0] = ("GET", rf"/repos/{R}/pulls/346/files", lambda _: (200, pages[int(gh.calls[-1][1].rsplit("page=", 1)[1])]))
        self.assertIn("00-hq/brain/brain.py", M.offer(b, [pr()])[346])


if __name__ == "__main__":
    unittest.main()
