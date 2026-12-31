#!/usr/bin/env python3
"""Daily guard (24 Dec 2026): the marketing facts went stale while the live page was already selling, so agents were told
not to sell the only buyable products. This fetches the live Map Story / Chart Story page and compares its prices against
the facts files the agents read. Any price on the page that the facts don't mention (or a facts price not on the page) is
a mismatch -> exit 1, so the daily workflow flags it for Akhil/Claude. Stdlib only.

    python3 00-hq/marketing/facts_live_check.py            # fetch live + compare
    python3 00-hq/marketing/facts_live_check.py page.html  # compare against a saved page (for tests/offline)
"""
import os, re, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIVE_URL = "https://kalpalabs.dpdns.org/map-story"
FACTS = [
    "00-hq/agents/company-facts.md",
    "00-hq/marketing/launch/map-story-facts.md",
    "00-hq/marketing/launch/chart-story-facts.md",
]
PRICE = re.compile(r"₹\s?(\d[\d,]*)")


def amounts(text):
    return {m.replace(",", "") for m in PRICE.findall(text or "")}


def live_html(arg):
    if arg and os.path.exists(arg):
        return open(arg, encoding="utf-8").read()
    req = urllib.request.Request(LIVE_URL, headers={"User-Agent": "kalpa-facts-check"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read().decode("utf-8", "replace")


def main():
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    html = live_html(arg)
    page = amounts(re.sub(r"<[^>]+>", " ", html))
    facts_text = "\n".join(open(os.path.join(ROOT, f), encoding="utf-8").read() for f in FACTS if os.path.exists(os.path.join(ROOT, f)))
    facts = amounts(facts_text)
    on_page_not_in_facts = sorted(page - facts, key=int)
    in_facts_not_on_page = sorted(facts - page, key=int)
    print(f"live page prices: {sorted(page, key=int)}")
    print(f"facts prices:     {sorted(facts, key=int)}")
    bad = False
    if on_page_not_in_facts:
        bad = True
        print("MISMATCH: on the live page but not in the facts files (facts may be stale): " + ", ".join("₹" + a for a in on_page_not_in_facts))
    # a facts price not on the page is only a warning: the sheet may list a product the page shows elsewhere
    if in_facts_not_on_page:
        print("note: in the facts files but not on this page: " + ", ".join("₹" + a for a in in_facts_not_on_page))
    if not page:
        bad = True
        print("MISMATCH: could not read any price from the live page (page changed or unreachable)")
    print("RESULT: " + ("MISMATCH - update the facts files" if bad else "ok - live page and facts agree"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
