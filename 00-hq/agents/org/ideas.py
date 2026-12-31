"""A530: every agent proposes ideas to make Kalpa more professional, reliable and to earn more (Akhil, 22 Dec 2026: "come up
with ideas ... money making through APIs and apps and different ways to make bread"). R&D scores them; only the best, with
evidence, enter the stage-gate pipeline (pipeline.py G0).

  RICE = reach x impact x confidence / effort   (Intercom, intercom.com/blog/rice-prioritization)
    reach      buyers or users per month the idea touches (a number from a source, not a guess)
    impact     3 massive, 2 high, 1 medium, 0.5 low, 0.25 minimal
    confidence 1.0 / 0.8 / 0.5, and capped at 0.5 when the idea has fewer than 2 source links
    effort     agent-weeks (free-model work), at least 0.25
  An idea with no source link is kept as "needs data"; it is never scored above one that has evidence, and never promoted.
  Expected revenue per month must come with a source for the price and the reach, else it is shown as unproven.

Weekly (agent-eval.yml mode=ideas, or the editor job): each department's gate role asks one free model for at most 2 ideas from
that department's recent results, in strict JSON; propose() validates them. Promote the top ones with --promote N.

  python3 00-hq/agents/org/ideas.py --report         backlog ranked by RICE (markdown)
  python3 00-hq/agents/org/ideas.py --promote 3      open the top 3 evidenced ideas at G0 in the pipeline
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import org  # noqa: E402

PATH = os.path.join(HERE, "ideas.json")
IMPACT = {3, 2, 1, 0.5, 0.25}
URL = re.compile(r"https?://[^\s)>\]\"']+")
FAKE = re.compile(r"https?://(?:[^/]*\.)?(?:example\.(?:com|org|net)|localhost|internal\.[a-z.]+|kalpa\.com|[^/]+\.(?:test|invalid|local))(?:[/:?#]|$)", re.I)
KINDS = {"api", "app", "extension", "kit", "service", "content", "process", "reliability", "other"}


def load(path=PATH):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"ideas": []}


def save(data, path=PATH):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")


def rice(idea):
    srcs = idea.get("sources") or []
    conf = min(float(idea.get("confidence", 0.5)), 1.0 if len(srcs) >= 2 else 0.5)
    effort = max(0.25, float(idea.get("effort_weeks", 1)))
    return round(float(idea.get("reach", 0)) * float(idea.get("impact", 0.25)) * conf / effort, 2)


def validate(raw, role_id):
    """Clean one proposed idea or say why it is refused. Returns (idea, problems)."""
    rs, probs = org.roles(), []
    if role_id not in rs:
        probs.append(f"unknown role {role_id}")
    title = str(raw.get("title", "")).strip()
    if not 8 <= len(title) <= 140:
        probs.append("title must be 8 to 140 characters")
    kind = str(raw.get("kind", "other")).lower()
    if kind not in KINDS:
        kind = "other"
    try:
        reach, impact, conf, effort = float(raw.get("reach", 0)), float(raw.get("impact", 0.25)), float(raw.get("confidence", 0.5)), float(raw.get("effort_weeks", 1))
    except (TypeError, ValueError):
        return None, probs + ["reach, impact, confidence and effort_weeks must be numbers"]
    if impact not in IMPACT:
        probs.append("impact must be 3, 2, 1, 0.5 or 0.25")
    if not 0 < conf <= 1:
        probs.append("confidence must be above 0 and at most 1")
    srcs = sorted(u for u in set(URL.findall(" ".join(map(str, raw.get("sources") or [])))) if not FAKE.search(u))  # 24 Dec: models invented internal.kalpa.com
    issues = org.gate_check(None, json.dumps(raw, ensure_ascii=False))  # no secrets, address or repo link, ever
    probs += issues
    idea = {"title": title, "kind": kind, "why": str(raw.get("why", ""))[:500], "by": role_id, "reach": max(0.0, reach), "impact": impact,
            "confidence": conf, "effort_weeks": max(0.25, effort), "sources": srcs,
            "revenue_month_inr": raw.get("revenue_month_inr") if srcs else None,
            "status": "scored" if srcs else "needs data"}
    idea["rice"] = rice(idea) if srcs else 0.0
    return idea, probs


def propose(raw, role_id, path=PATH):
    idea, probs = validate(raw, role_id)
    if probs:
        return None, probs
    data = load(path)
    key = re.sub(r"\W+", " ", idea["title"].lower()).strip()
    if any(re.sub(r"\W+", " ", i["title"].lower()).strip() == key for i in data["ideas"]):
        return None, ["duplicate of an idea already in the backlog"]
    idea["id"] = f"IDEA{len(data['ideas']) + 1:04d}"
    idea["at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    data["ideas"].append(idea)
    save(data, path)
    return idea, []


def ranked(data):
    return sorted(data["ideas"], key=lambda i: (i["status"] != "scored", -i["rice"], i["at"]))


def promote(n, pipeline, path=PATH, actor="rnd-gate"):
    """Open the top n evidenced ideas at G0 (owner: the role that proposed it)."""
    data, done = load(path), []
    for i in ranked(data):
        if len(done) >= n:
            break
        if i["status"] != "scored":
            continue
        pipeline.open_item(i["id"], i["title"], i["by"], i["kind"], actor, rice=i["rice"], sources=i["sources"])
        i["status"] = "in pipeline"
        done.append(i["id"])
    save(data, path)
    pipeline.save()
    return done


IDEA_PROMPT = ("You are the {name} of Kalpa Labs (exam kits, browser extensions, small apps, BotBhai chatbots, APIs; sold worldwide; "
               "runs on free tools). From the recent results below, propose at most 2 ideas that would make Kalpa more professional, "
               "more reliable or earn more money (a sellable API, an app, a new offer, a fix that stops lost sales). Use only facts in the "
               "results or a source you can link. Answer ONLY a JSON list: [{{\"title\":..., \"kind\": one of {kinds}, \"why\":..., "
               "\"reach\": users per month (number), \"impact\": 3|2|1|0.5|0.25, \"confidence\": 0.5|0.8|1, \"effort_weeks\": number, "
               "\"sources\": [links], \"revenue_month_inr\": number or null}}]. No link = it will be kept as 'needs data'. Never invent a link: "
               "every link is opened by code, and a made-up one is removed.")


def generate(dept, env, post=None, results="", path=PATH):
    """One free-model call per department gate; returns (added, refused)."""
    sys.path.insert(0, os.path.dirname(HERE))
    import runner
    gate = org.roles()[org.load()["departments"][dept]["gate"]]
    msgs = [{"role": "system", "content": IDEA_PROMPT.format(name=gate["name"], kinds=sorted(KINDS))},
            {"role": "user", "content": f"RECENT RESULTS ({dept}):\n{results[:6000] or '(none yet)'}"}]
    text, _ = runner.call(runner.ROUTES["reasoning"], msgs, env, post or runner.http_post)
    m = re.search(r"\[[\s\S]*\]", text or "")
    added, refused = [], []
    try:
        items = json.loads(m.group(0)) if m else []
    except ValueError:
        items = []
    for raw in items[:2]:
        if not isinstance(raw, dict):
            continue
        idea, probs = propose(raw, gate["id"], path)
        (added if idea else refused).append(idea["id"] if idea else "; ".join(probs))
    return added, refused


def report(path=PATH):
    lines = ["# Idea backlog (R&D)", "", "| # | Idea | By | RICE | Status | Sources |", "|---|---|---|---|---|---|"]
    for k, i in enumerate(ranked(load(path)), 1):
        lines.append(f"| {k} | {i['title']} ({i['kind']}) | {i['by']} | {i['rice']} | {i['status']} | {len(i['sources'])} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--promote" in a:
        import pipeline
        print(promote(int(a[a.index("--promote") + 1]), pipeline.Pipeline()))
    elif "--daily" in a:  # the editor job: one department a day (13 days a round), 1 free call; the best evidenced idea goes to G0
        import pipeline
        from datetime import date
        depts = list(org.load()["departments"])
        d = depts[date.today().toordinal() % len(depts)]
        try:
            perf = json.load(open(os.path.join(HERE, "performance.json"), encoding="utf-8"))["roles"]
        except (OSError, ValueError, KeyError):
            perf = {}
        res = "\n".join(f"{r['name']}: {r['tasks']} tasks, {r['good']} good, {r['stars']} stars" for r in perf.values() if r.get("dept") == d)
        print(d, generate(d, os.environ, results=res))
        print("promoted", promote(1, pipeline.Pipeline()))
    elif "--generate" in a:  # python3 ideas.py --generate <dept> [results file]
        d = a[a.index("--generate") + 1]
        res = open(a[a.index("--generate") + 2], encoding="utf-8").read() if len(a) > a.index("--generate") + 2 else ""
        print(generate(d, os.environ, results=res))
    else:
        print(report())
