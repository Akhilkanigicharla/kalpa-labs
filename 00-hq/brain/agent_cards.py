"""/agent <role words>: what one agent of the company is responsible for, what it checks, who checks it, and its last
job with the date (25 Dec 2026, Akhil: "our company needs to talk to every agent in the company"). Reads the role cards
in 00-hq/status/company-map.json, which 00-hq/tools/company_map.py builds daily from repo files; no model writes them."""
import json

SKIP = {"the", "agent", "is", "what", "doing", "head", "our", "a", "of", "team"}
SAY = {"idle": "idle: no job in the last 14 days", "active": "active: finished work in the last 14 days",
       "working": "has open work now"}


def find(cards, words):
    """Role cards whose id, name, department or alias match the words, best first."""
    w = [x for x in words.lower().replace("-", " ").split() if len(x) > 1 and x not in SKIP]
    scored = []
    for c in cards:
        hay = " ".join([c["id"].replace("-", " "), c["name"], c["dept"], " ".join(c.get("aliases", []))]).lower()
        n = sum(x in hay for x in w)
        if n:
            scored.append((n, c))
    return [c for _, c in sorted(scored, key=lambda p: -p[0])]


def card_text(raw_map, words):
    try:
        m = json.loads(raw_map)
    except (TypeError, ValueError):
        return "The company map isn't built yet. It is rebuilt every morning."
    hits = find(m.get("roles", []), words)
    if not hits:
        return "No agent matches that. Try a job name, like: /agent seo, /agent marketing head, /agent legal."
    c, last = hits[0], hits[0].get("last_job")
    lines = [f"{c['name']} ({c['dept']}): {SAY.get(c['state'], c['state'])}.",
             f"Responsible for: {c['responsible_for']}",
             "Must check: " + "; ".join(c.get("must_check", [])[:3]),
             f"Checked by: {c['checked_by']}. May not {c['may_not']}.",
             f"Last job ({last['date']}): {last['title']}, {last['result']}." if last else "Last job: none on record."]
    if len(hits) > 1:
        lines.append("Also matches: " + ", ".join(h["name"] for h in hits[1:4]))
    return "\n".join(lines + [f"(map built {str(m.get('built', '?'))[:10]}; /task gives it work)"])
