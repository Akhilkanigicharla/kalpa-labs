"""Money scout on what Kalpa already has (A583, 24 Dec 2026; Akhil: "What about existing one").

recheck()  every idea already in the agents' backlog (00-hq/agents/org/ideas.json): each source link is opened; placeholder,
           internal or dead links are removed; an idea left in the pipeline on links that don't exist is put on hold there
           (audit trail kept); money ideas with no source get the same evidence search the scout uses (GitHub + Hacker News),
           and are rescored when 3 working sources turn up; process and reliability ideas go to the brain's internal list.
products() every Kalpa product scored on its real numbers (sales from the checkout records, whether its buy page takes
           money, the production-grade check) plus the best outside ideas for its world, written to products.md for the
           product rebuild work."""
import json, os, re, sys, urllib.parse
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "00-hq", "agents", "org"))
import cards, score as S, sources  # noqa: E402

IDEAS = os.path.join(ROOT, "00-hq", "agents", "org", "ideas.json")
MONEY_KINDS = {"api", "app", "extension", "kit", "service", "content", "other"}
CFG = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))


def evidence(title, get, env=os.environ, now=None):
    """Up to 6 working sources for an idea title: GitHub repositories and Hacker News stories that share its words."""
    q = " ".join(sorted(cards.words(title), key=len, reverse=True)[:4])
    if not q:
        return []
    now = now or datetime.now(timezone.utc)
    found = []
    gh, _ = sources.github({"budget": 3, "queries": [q + " stars:>50"]}, now, get, env)
    hn, _ = sources.hn({"budget": 3, "queries": [q]}, now, get)
    want = cards.words(title)
    for f in gh + hn:  # only results about the same thing: most of the idea's words, at least two, in the result's own text
        same = want & cards.words(f["title"] + " " + f.get("text", "")[:400])
        if len(same) >= min(2, len(want)) and len(same) >= 0.5 * len(want) and S.link_ok(f["url"])[0]:
            found.append(f)
    return found


def recheck(get=sources.http, pipe=None, path=IDEAS, env=os.environ):
    import pipeline  # noqa: PLC0415
    pipe = pipe or pipeline.Pipeline()
    data = json.load(open(path, encoding="utf-8"))
    counts = {"ideas": len(data["ideas"]), "kept": 0, "fixed": 0, "dropped": 0, "internal": 0, "evidenced": 0, "links_removed": 0}
    for i in data["ideas"]:
        before = list(i.get("sources") or [])
        good = [u for u in before if S.link_ok(u, get)[0]]
        counts["links_removed"] += len(before) - len(good)
        i["sources"], cat = good, ("fixed" if good != before else "kept")
        if not good and i.get("status") == "in pipeline":  # promoted on links that don't exist: taken back out (hold)
            it = pipe.data["items"].get(i["id"])
            if it and it["state"] == "open":
                pipe.sign(i["id"], "product-gate" if it["owner"] == "rnd-gate" else "rnd-gate", "hold",
                          f"money scout recheck {datetime.now(timezone.utc):%Y-%m-%d}: its only source link does not exist ({', '.join(before)[:200]})")
            i["status"], cat = "needs data", "dropped"
        elif i.get("kind") in ("process", "reliability"):
            i["status"] = i["status"] if good else "internal"
            counts["internal"] += 1
        elif not good and i.get("kind") in MONEY_KINDS:
            found = evidence(i["title"], get, env)
            if len({urllib.parse.urldefrag(f["url"])[0].rstrip("/") for f in found}) >= 3:  # 3 different pages (HN items differ by ?id=)
                i["sources"], i["status"], cat = [f["url"] for f in found][:6], "scored", "fixed"
                r = S.score({"finds": found, "lookalikes": sum(f["source"] == "github" for f in found)}, CFG, CFG["weights"])
                i["money_scout"] = {"score": r["score"], "features": r["features"], "at": datetime.now(timezone.utc).isoformat()}
                counts["evidenced"] += 1
        counts[cat] += 1
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    pipe.save()
    return counts


def products():
    """products.md: each product's real numbers and the outside ideas that fit its world best."""
    prods = json.load(open(os.path.join(ROOT, "00-hq", "marketing", "autopilot", "products.json"), encoding="utf-8"))["products"]
    money = json.load(open(os.path.join(ROOT, "00-hq", "status", "money.json"), encoding="utf-8"))
    pages = {s["world"]: s.get("page", "?") for s in money.get("streams", [])}
    sales = money.get("money", {}).get("by_world30", {})
    ideas = json.load(open(os.path.join(HERE, "ideas.json"), encoding="utf-8")).get("ideas", {}) if os.path.exists(os.path.join(HERE, "ideas.json")) else {}
    lines = [f"# Kalpa products on real numbers ({datetime.now(timezone.utc):%d %b %Y})", "",
             "Numbers: sales in the last 30 days from the checkout records (00-hq/status/money.json), buy page state, and the",
             "production-grade check (marketing/autopilot/products.json). Outside ideas: the money scout's best scored ideas for that world.", "",
             "| Product | World | Sales 30 d | Buy page | Grade | What blocks money | Best outside ideas |", "|---|---|---|---|---|---|---|"]
    for pid, p in prods.items():
        w = pid.split("-")[0]
        best = sorted((v for v in ideas.values() if v.get("world") == w and v.get("stage") not in ("blocked",)), key=lambda v: -v.get("score", 0))[:2]
        block = "; ".join(filter(None, ["fails the production-grade check" if p.get("grade") != "pass" else "",
                                        "no buy page" if pages.get(w) in (None, "none") else ("buy page closed" if pages.get(w) == "closed" else "")])) or "none found"
        lines.append(f"| {p.get('name', pid)} | {w} | {sales.get(w, 0)} | {pages.get(w, 'none')} | {p.get('grade', '?')} | {block} | "
                     + ("; ".join(f"{v['id']} {v['concept']} ({v['score']})" for v in best) or "none scored yet") + " |")
    out = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, "products.md"), "w", encoding="utf-8") as f:
        f.write(out)
    return out
