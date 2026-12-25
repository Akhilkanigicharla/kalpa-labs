#!/usr/bin/env python3
"""Money scout report (A583): the ranked idea list as markdown, from 00-hq/status/money-scout.json (job summaries, Telegram)."""
import json, os, sys

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "status", "money-scout.json")


def report(path=PATH, top=15):
    d = json.load(open(path, encoding="utf-8"))
    f = d["funnel"]
    out = [f"## Money scout · {d['at'][:16]} UTC", "",
           "Funnel: " + " · ".join(f"{k} {v}" for k, v in f.items() if v), "",
           "| # | Idea | World | Score | Stage | Quoted money | Sources that open |", "|---|---|---|---|---|---|---|"]
    for i in d["ideas"][:top]:
        ok = sum(1 for s in i["sources"] if s["ok"])
        quote = (i.get("money_quote") or "unproven").replace("|", "/")[:80]
        out.append(f"| {i['id']} | {(i['concept'] or '').replace('|', '/')[:60]} | {i.get('world')} | {i.get('score')} | {i.get('stage')} | {quote} | {ok} |")
    if d.get("notes"):
        out += ["", "Sources that did not answer: " + "; ".join(d["notes"][:8])]
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    print(report(*sys.argv[1:2]))
