#!/usr/bin/env python3
"""Written job R03 in plain code (31 Dec 2026): every price on our public pages and launch facts, held against the
locked prices in company-facts.md. No model: a price is either in Akhil's locked list or it is not.

Output: one row per price that is not in the locked list (file, line, the price, a few words around it), plus counts.
A price change is Akhil's; this only reports what differs. Usage: price_check.py [--json]"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FACTS = os.path.join(HERE, "company-facts.md")
PLACES = ("00-hq/site", "00-hq/marketing/launch")
EXT = (".html", ".md", ".txt", ".json")
SKIP = ("node_modules", "/tests/", "/data/", "/fonts/", "/media/", "/kits/notes/")  # study notes hold sums, not prices
PRICE = re.compile(r"(₹|Rs\.?\s?|INR\s?|\$|USD\s?)\s?(\d{1,3}(?:,\d{2,3})*(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)")


def amounts(text):
    """(currency, value, start, end) for each price in the text."""
    for m in PRICE.finditer(text):
        cur = "USD" if m.group(1).strip().upper() in ("$", "USD") else "INR"
        yield cur, float(m.group(2).replace(",", "")), m.start(), m.end()


def locked(path=FACTS):
    with open(path, encoding="utf-8") as f:
        return {(c, v) for c, v, _, _ in amounts(f.read())}


def files(root=ROOT):
    for place in PLACES:
        for d, _, names in os.walk(os.path.join(root, place)):
            if any(s in d.replace(os.sep, "/") + "/" for s in SKIP):
                continue
            for n in sorted(names):
                if n.endswith(EXT) and n != "package-lock.json":
                    yield os.path.join(d, n)


def check(root=ROOT, facts=FACTS):
    ok, rows, seen = locked(facts), [], 0
    for path in files(root):
        try:
            text = open(path, encoding="utf-8").read()
        except (OSError, UnicodeDecodeError):
            continue
        for cur, val, a, b in amounts(text):
            seen += 1
            if (cur, val) in ok or val == 0:  # "₹0 to try" is a free plan, not a price
                continue
            line = text.count("\n", 0, a) + 1
            near = re.sub(r"<[^>]+>|\s+", " ", text[max(0, a - 60):b + 40]).strip()
            rows.append({"file": os.path.relpath(path, root), "line": line, "price": text[a:b].strip(), "near": near[:110]})
    return {"prices_seen": seen, "not_locked": len(rows), "locked": len(ok), "rows": rows}


def table(res, limit=40):
    out = [f"{res['prices_seen']} prices found; {res['not_locked']} are not in the locked list ({res['locked']} locked prices).",
           "", "| File | Line | Price | Words around it |", "|---|---|---|---|"]
    out += [f"| {r['file']} | {r['line']} | {r['price']} | {r['near'].replace('|', '/')} |" for r in res["rows"][:limit]]
    if res["not_locked"] > limit:
        out.append(f"| ... | | | {res['not_locked'] - limit} more |")
    return "\n".join(out)


if __name__ == "__main__":
    r = check()
    print(json.dumps(r, ensure_ascii=False, indent=1) if "--json" in sys.argv else table(r))
