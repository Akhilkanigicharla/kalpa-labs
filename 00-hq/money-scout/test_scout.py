#!/usr/bin/env python3
"""Offline tests for the money scout (no network, no model). Run: python3 00-hq/money-scout/test_scout.py"""
import json, os, shutil, sys, tempfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import board, cards, existing, ms_taps, report, score as S, scout, sources  # noqa: E402

n = 0
def check(c, name):
    global n
    assert c, name
    n += 1

NOW = datetime(2026, 12, 24, 9, 0, tzinfo=timezone.utc)
CFG = scout.CFG
GH = {"items": [{"html_url": "https://github.com/acme/tabsaver", "full_name": "acme/tabsaver", "description": "Chrome extension that saves browser tabs. Pro plan $4/month",
                 "topics": ["chrome-extension", "productivity"], "stargazers_count": 3000, "created_at": "2026-11-24T00:00:00Z", "license": {"spdx_id": "MIT"}},
                {"html_url": "https://github.com/acme/agpl-crm", "full_name": "acme/agpl-crm", "description": "Open source sales CRM", "topics": ["saas"],
                 "stargazers_count": 900, "created_at": "2026-10-01T00:00:00Z", "license": {"spdx_id": "AGPL-3.0"}}]}
HN = {"hits": [{"objectID": "1", "title": "Show HN: Tab saver for Chrome hits $2k MRR", "url": "https://tabsaver.dev", "points": 320, "num_comments": 140,
                "created_at": "2026-12-20T00:00:00Z", "story_text": ""},
               {"objectID": "3", "title": "Show HN: Tab saver Chrome extension, 400 paying users", "url": "https://tabkeep.dev", "points": 150,
                "num_comments": 40, "created_at": "2026-12-21T00:00:00Z", "story_text": ""},
               {"objectID": "2", "title": "Show HN: Forex signal bot", "url": "https://fx.dev", "points": 90, "num_comments": 10, "created_at": "2026-12-20T00:00:00Z"}]}
RD = {"data": {"children": [{"data": {"permalink": "/r/SaaS/x", "title": "My tab saver Chrome extension makes $900/month", "selftext": "paying customers love it",
                                      "ups": 410, "num_comments": 60, "created_utc": 1766000000}}]}}
HF = [{"id": "u/tab-saver-demo", "likes": 50, "cardData": {"title": "Tab saver demo", "short_description": "browser tabs extension"}, "tags": []}]
AX = ("<feed xmlns='http://www.w3.org/2005/Atom'><entry><id>http://arxiv.org/abs/2612.1</id><title>Agents for small business sales</title>"
      "<summary>We study agents.</summary><published>2026-12-20T00:00:00Z</published></entry></feed>")


def fake_get(url, headers=None):
    if "api.github.com" in url:
        return 200, json.dumps(GH)
    if "hn.algolia" in url:
        return 200, json.dumps(HN)
    if "reddit.com/r/SaaS/" in url:
        return 200, json.dumps(RD)
    if "reddit" in url:
        return 403, ""
    if "dev.to/api" in url:
        return 200, json.dumps([{"url": "https://dev.to/a/how-my-saas-hit-1k-mrr", "title": "How my SaaS hit $1k MRR", "description": "lessons",
                                 "public_reactions_count": 120, "comments_count": 30, "published_at": "2026-12-20T00:00:00Z"}])
    if "huggingface" in url:
        return 200, json.dumps(HF)
    if "arxiv" in url:
        return 200, AX
    return 200, "ok"


# sources: every reader, and one closed door never stops the others
finds, notes = sources.scout(CFG["sources"], {k: v["budget"] for k, v in CFG["sources"].items()}, NOW, fake_get, {})
srcs = {f["source"] for f in finds}
check({"github", "hn", "reddit", "devto", "huggingface", "arxiv"} <= srcs, f"all readers return finds {srcs}")
check(any("reddit" in x and "403" in x for x in notes), "a refused source is a note, not a crash")
gh = next(f for f in finds if f["url"].endswith("tabsaver"))
check(gh["signals"]["stars_per_day"] == round(3000 / 30.375, 2) and gh["licence"] == "MIT", "stars per day from the repo's own numbers")
check(sources.reels({"glob": "00-hq/research/reels*.md", "budget": 5}, NOW)[0] is not None, "reels reader runs on the real notes")

# links: placeholders and internal hosts never count (two old ideas cited internal.kalpa.com)
ok = lambda h, p: None
check(not S.link_ok("https://internal.kalpa.com/recent-results", None, ok)[0], "internal.kalpa.com refused")
check(not S.link_ok("https://example.com/x", None, ok)[0] and not S.link_ok("javascript:alert(1)", None, ok)[0], "placeholder / non-http refused")
check(S.link_ok("https://github.com/a/b", None, ok)[0], "a real address passes")
check(not S.link_ok("https://gone.dev/x", None, lambda h, p: (_ for _ in ()).throw(OSError()))[0], "an address that does not resolve fails")
check(not S.link_ok("https://x.dev", lambda u: (404, ""), ok)[0], "a dead page fails")

# cards: the model names ideas; numbers and links from a model are thrown away
def ask(m):  # a stand-in model: tab finds are one idea, every other find keeps its own name
    out = []
    for line in m[1]["content"].split("\n"):
        i, rest = line.split(". ", 1)
        title = rest.split("] ", 1)[1].split(" :: ")[0]
        tab = "tab" in rest.lower()
        out.append({"i": int(i), "concept": "Tab saver extension" if tab else title.replace("Show HN: ", "")[:40],
                    "who_pays": "people with many tabs" if tab else "", "how_earns": "Pro plan" if tab else "", "kalpa_angle": "upgrade Tab Lifeboat" if tab else ""})
    return json.dumps(out)
got = cards.make_cards([dict(f) for f in finds if f["source"] in ("github", "hn", "reddit")], ask)
check(sum(f["concept"] == "Tab saver extension" for f in got) == 4, "model concepts applied")
bad = cards.make_cards([{"source": "hn", "title": "Show HN: Thing", "text": "x"}], lambda m: json.dumps([{"i": 0, "concept": "Earn $5000 fast", "how_earns": "$99/mo"}]))
check(bad[0]["concept"] == "Thing" and bad[0]["how_earns"] == "", "numbers and prices from the model are dropped")
check(cards.make_cards([{"source": "hn", "title": "Show HN: A", "text": ""}], lambda m: 1 / 0)[0]["by"] == "title", "model outage: titles stand in")
ideas = [i for i in cards.group(got) if i["concept"] == "Tab saver extension"]
check(len(ideas) == 1 and len(ideas[0]["finds"]) == 4, "same idea from 3 sources is one idea")

# scoring in code: law blocks, copyleft, paid plans, proof
for f in ideas[0]["finds"]:
    f["ok"] = True
sc = S.score({**ideas[0], "money_quote": ""}, CFG, CFG["weights"])
check(sc["score"] >= scout.PLAN_SCORE and sc["features"]["proof"] == 1 and sc["features"]["revenue"] == 1.0, f"evidenced idea scores high {sc}")
check(sc["world"] == "b4", "fits the browser extension world")
fx = S.score({"finds": [f for f in finds if "Forex" in f["title"]], "lookalikes": 0}, CFG, CFG["weights"])
check(fx["score"] == 0 and "forex signal" in fx["blocked_why"], "trading signals are blocked (SEBI rule)")
agpl = S.score({"finds": [f for f in finds if "agpl" in f["url"]], "lookalikes": 1}, CFG, CFG["weights"])
check("idea only" in agpl["licence_note"], "AGPL code: idea only")
paid = S.score({"finds": [{"source": "hn", "url": "https://a.dev", "title": "x", "text": "requires OpenAI API key", "signals": {}}], "lookalikes": 0}, CFG, CFG["weights"])
check(paid["features"]["cost"] == 0, "needs a paid API: cost 0")
check(S.money_quote("We hit $2k MRR this month after launch") .startswith("We hit $2k MRR"), "money quoted word for word")
check(S.money_quote("I found a dead URL on a $3 shirt and registered it") == "", "a price that is not earnings is not quoted")

# learning: winners pull weight toward what they had; budgets follow yield
w2 = S.learn(CFG["weights"], [{"won": True, "features": {"demand": 1, "revenue": 1, "competition": 0, "cost": 1, "fit": 0, "proof": 1}}] * 5, 0.1)
check(w2["proof"] > CFG["weights"]["proof"] and w2["fit"] < CFG["weights"]["fit"] and w2["competition"] < CFG["weights"]["competition"] and abs(sum(w2.values()) - 1) < 1e-3, "weights learn and stay normalised")
b = S.budgets({"github": 20, "reddit": 20}, {"github": {"finds": 40, "planned": 4, "wins": 2}, "reddit": {"finds": 40, "planned": 0, "wins": 0}})
check(b["github"] > b["reddit"] >= 3, "sources that win get more reading time")

# the whole loop, offline: scout -> ideas -> pipeline G0+G1 signed -> 5 agent tasks -> hot card -> Build tap -> measure -> learn
tmp = tempfile.mkdtemp()
for sub in ("00-hq/tasks", "00-hq/status", "00-hq/agents/memory", "org"):
    os.makedirs(os.path.join(tmp, sub), exist_ok=True)
for w in ("hq", "legal", "b4"):
    json.dump([], open(os.path.join(tmp, "00-hq/tasks", w + ".json"), "w"))
json.dump({"money": {"by_world30": {"b4": 0}}}, open(os.path.join(tmp, "00-hq/status/money.json"), "w"))
scout.ROOT, scout.LEDGER, scout.WEIGHTS, scout.TAPS, scout.DASH = tmp, *(os.path.join(tmp, f) for f in ("ideas.json", "weights.json", "taps.json", "dash.json"))
sys.path.insert(0, os.path.join(HERE, "..", "agents", "org"))
import pipeline  # noqa: E402
pipe = pipeline.Pipeline(os.path.join(tmp, "org"))
sent = []
real_link_ok = S.link_ok
S.link_ok = lambda u, get=None, resolve=None: real_link_ok(u, get, lambda h, p: None)  # no real DNS in tests
args = SimpleNamespace(now=NOW.isoformat(), offline=False, dry_run=False)
scout.lesson = lambda w, i, t: sent.append(("lesson", w, t))
dash = scout.run(args, {}, ask=ask, get=fake_get, send=lambda env, t, b=None: sent.append((t, b)), pipe=pipe)
planned = [i for i in dash["ideas"] if i["stage"] == "planned"]
check(planned and planned[0]["world"] == "b4", "evidenced idea planned")
pid = planned[0]["id"]
check(pipe.data["items"][pid]["stage"] == "G2 spec" and pipe.verify(), "G0 and G1 signed with evidence; audit chain intact")
q = {w: json.load(open(os.path.join(tmp, "00-hq/tasks", w + ".json"))) for w in ("hq", "legal", "b4")}
roles = {t["role"] for v in q.values() for t in v}
check({"rnd-revenue-modeller", "fin-fpa", "legal-compliance", "rnd-experiment", "product-pm-extensions"} <= roles, f"five roles get tasks {roles}")
check(all("UNVERIFIED" in t["details"] and t["status"] == "todo" for v in q.values() for t in v), "tasks are drafts with the evidence rule")
cardmsg = [s for s in sent if s[0] != "lesson" and s[1]]
check(cardmsg and cardmsg[0][1][0]["callback_data"] == f"ms:y:{pid}", "hot idea card with Build / Skip")
check(any(i["stage"] == "blocked" for i in dash["ideas"]), "blocked ideas are kept visible with the reason")
dash2 = scout.run(args, {}, ask=ask, get=fake_get, send=lambda *a, **k: None, pipe=pipe)
check(len(dash2["ideas"]) == len(dash["ideas"]), "second run: nothing new, no duplicates")
json.dump({"taps": []}, open(scout.TAPS, "w"))
check(ms_taps.record("y", pid, scout.TAPS, NOW + timedelta(hours=1)).startswith("Build") and ms_taps.record("y", "x", scout.TAPS) == "Not a money scout button", "taps")
scout.run(SimpleNamespace(now=(NOW + timedelta(hours=2)).isoformat(), offline=True, dry_run=False), {}, ask=ask, get=fake_get, send=lambda *a, **k: None, pipe=pipe)
led = json.load(open(scout.LEDGER))
check(led["ideas"][pid]["stage"] == "building" and pipe.data["items"][pid]["stage"] == "G3 build", "Build tap: G2 signed, build starts")
check(any(t["role"] == "rnd-prototype" for t in json.load(open(os.path.join(tmp, "00-hq/tasks/b4.json")))), "Prototype engineer gets the build")
json.dump({"money": {"by_world30": {"b4": 3}}}, open(os.path.join(tmp, "00-hq/status/money.json"), "w"))
d3 = scout.run(SimpleNamespace(now=(NOW + timedelta(days=15)).isoformat(), offline=True, dry_run=False), {}, ask=ask, get=fake_get, send=lambda *a, **k: None, pipe=pipe)
check(json.load(open(scout.LEDGER))["ideas"][pid]["stage"] == "won", "measured after 14 days: sales went up = won")
check(any(s[0] == "lesson" for s in sent), "the result becomes a lesson for every agent")
check(json.load(open(scout.WEIGHTS))["history"], "weights learned from the result")
check(report.report(scout.DASH).startswith("## Money scout"), "report renders")

# research: a good idea standing on one source gets a search for more (once a day)
led = {"ideas": {"MS0100": {"id": "MS0100", "concept": "Tab saver Chrome extension", "stage": "watch", "score": 60, "features": {"proof": 0.333},
                            "finds": [{"source": "devto", "url": "https://dev.to/x", "ok": True, "title": "x", "text": "x", "signals": {}}]}}}
check(scout.research(led, fake_get, {}, NOW) == ["MS0100"] and len(led["ideas"]["MS0100"]["finds"]) >= 3, "research adds working sources")
check(scout.research(led, fake_get, {}, NOW + timedelta(hours=3)) == [], "researched at most once a day")

# existing ideas: fake links taken out, pipeline item held, money ideas searched for evidence
ideas_path = os.path.join(tmp, "old.json")
json.dump({"ideas": [{"id": "MS9001", "title": "Reliability dashboard API", "kind": "api", "sources": ["https://internal.kalpa.com/r"], "status": "in pipeline"},
                     {"id": "IDEA0002", "title": "Tab saver Chrome extension", "kind": "extension", "sources": [], "status": "needs data"},
                     {"id": "IDEA0003", "title": "Handoff protocol for roles", "kind": "process", "sources": [], "status": "needs data"}]}, open(ideas_path, "w"))
pipe.open_item("MS9001", "Reliability dashboard API", "exec-gatekeeper", "reliability", "test", sources=["https://internal.kalpa.com/r"])
c = existing.recheck(fake_get, pipe, ideas_path, {})
check(c["dropped"] == 1 and c["links_removed"] == 1 and pipe.data["items"]["MS9001"]["state"] == "held", f"fake link: removed, item held {c}")
check(c["fixed"] == 1 and c["evidenced"] == 1 and c["internal"] == 1, f"money idea found evidence; process idea goes internal {c}")
# board: escaped, only http(s) links that code opened, works with nothing in it
evil = {"at": "2026-12-24T09:00:00Z", "funnel": {"new": 1}, "notes": ["<b>x</b>"], "ideas": [
    {"id": "MS1", "concept": "<script>alert(1)</script>", "stage": "new", "score": 50, "world": "b4",
     "sources": [{"source": "hn", "url": "javascript:alert(1)", "ok": True}, {"source": "gh", "url": "https://github.com/a/b", "ok": True},
                 {"source": "rd", "url": "https://dead.dev", "ok": False}]}]}
page = board.render(evil)
check("<script>" not in page and "&lt;script&gt;" in page and "javascript:" not in page, "board escapes text and drops non-http links")
check("https://github.com/a/b" in page and "dead.dev" not in page, "board shows only links that opened")
check("No ideas yet" in board.render({"funnel": {}, "ideas": []}) and "prefers-reduced-motion" in page and "width=device-width" in page, "empty state, reduced motion, phone width")
check("#fff" in page and "noindex" in page, "white page, kept out of search")
print(f"money scout: {n} checks passed")
