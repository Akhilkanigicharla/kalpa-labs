#!/usr/bin/env python3
"""Akhil's 155 code checks on every product (25 Dec 2026: "Like wise I want 155 checks for vibe coading patterns and engineering
standards and pure human based highly skilled software developer"). Rules: rules.json. Products: products.json. Text: ../CODE-155.md.

  python3 00-hq/quality/code155/code155.py --out /tmp/code155 [--only qr photo] [--root CHECKOUT]   # score.json + score.md
  python3 00-hq/quality/code155/code155.py --changed origin/main --before ../before --out /tmp/x    # only new faults fail
  python3 00-hq/quality/code155/code155.py --md                                                     # rewrite ../CODE-155.md

Each check on each product has one answer: pass or miss (measured), look (a reader must decide; read.json holds what readers
found), or na (the product has nothing of the kind). "look" is never counted as a pass. 16 checks are about the company, not one
product: company.json holds their answers."""
import argparse
import collections
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import checks_build  # noqa: E402,F401  (each file adds its checks to CHECKS)
import checks_craft  # noqa: E402,F401
import checks_pages  # noqa: E402,F401
from checks_safe import CHECKS, Look, Na  # noqa: E402
from facts import Facts  # noqa: E402

ROOT = HERE.parents[2]
GROUPS = ["Vibe coding mistakes", "Engineering standards", "A skilled human developer"]


def load(name, empty=None):
    path = HERE / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else empty


RULES = load("rules.json")
PRODUCTS = load("products.json")["products"]
COMPANY = load("company.json")


def applies(rule, product):
    need = rule["needs"]
    traits = set(product["traits"]) | {"all", "code", "ship", "key", "money" if "pay" in product["traits"] else "code"}
    if need == "env":
        return "server" in traits or product["id"] == "ledger"
    if need == "pay" and product.get("sells") == "checkout" and rule["n"] in SHARED:
        return False
    return need in traits


# asked once, of the shared checkout under "site"; the products that sell through it use that code
SHARED = {4, 33, 74, 75, 76, 78, 79}


def readers(pid, read):
    """Check 49: another maker's model or a person has read this product, with at least 20 answers on file."""
    by = [a for a in read.get(pid, {}).values() if "claude" not in a["by"].lower()]
    return [] if len(by) >= 20 else [[pid, 1, "nobody but its maker has read this code yet"]]


def judge(x, read):
    """{check number: [answer, why, [[file, line, note]]]} for one product."""
    out = {}
    for r in RULES["rules"]:
        n, key = r["n"], str(r["n"])
        if r["check"] == "company":
            continue
        if not applies(r, x.p):
            out[key] = ["na", "in the shared checkout, scored under the site" if n in SHARED and x.p.get("sells") == "checkout" else "nothing of the kind here", []]
            continue
        found = readers(x.p["id"], read) if n == 49 else CHECKS[n](x) if n in CHECKS else Look()
        if isinstance(found, Na):
            out[key] = ["na", str(found), []]
        elif isinstance(found, Look):
            out[key] = ["look", "", list(found)[:12]]
        else:
            out[key] = ["miss" if found else "pass", "", sorted(found)[:40] if n not in KEEP_ORDER else found[:40]]
        said = read.get(x.p["id"], {}).get(key)
        if said and out[key][0] == "look":
            out[key] = [said["a"], "read by " + said["by"], said.get("where", [])]
    return out


KEEP_ORDER = {38, 118, 119, 121, 127}  # worst first


def tally(answers):
    c = {g: collections.Counter() for g in GROUPS}
    for r in RULES["rules"]:
        if str(r["n"]) in answers:
            c[r["group"]][answers[str(r["n"])][0]] += 1
    return c


def table(score):
    head = "| Product | " + " | ".join(GROUPS) + " | Pass | Miss | Still to be read | Serious misses |\n|" + "---|" * 8
    serious = {str(r["n"]) for r in RULES["rules"] if r["weight"] == 1}
    rows = []
    for p in PRODUCTS:
        if p["id"] in score:
            c = tally(score[p["id"]])
            t = sum(c.values(), collections.Counter())
            bad = [k for k, a in score[p["id"]].items() if a[0] == "miss" and k in serious]
            rows.append(f"| {p['name']} | " + " | ".join(f"{c[g]['pass']} / {c[g]['miss']}" for g in GROUPS) + f" | {t['pass']} | {t['miss']} | {t['look']} | {', '.join(sorted(bad, key=int)) or 'none'} |")
    return "Each group shows pass / miss. Serious = money, customer data or the law.\n\n" + head + "\n" + "\n".join(rows)


def markdown():
    test = sum(r["check"] == "test" for r in RULES["rules"])
    out = ["# The Kalpa code standard: 155 checks", "", "Made by `code155/code155.py --md` from `code155/rules.json`; change the check there. " + RULES["said"], "",
           "It holds every point of the 15 engineering and security lists Akhil shared (`code155/his_lists.json`: 271 rows, 205 different points; each is inside one of the 155), "
           "and fills the gaps from OWASP ASVS 5.0 and its cheat sheets, Google's engineering practices, the Twelve-Factor App, the Google SRE book, WCAG 2.2 and the payment companies' own pages. "
           "Its twin for screens is `00-hq/design/UI-155.md`.", "",
           f"**test** ({test}) = measured on the code. **read** ({sum(r['check'] == 'review' for r in RULES['rules'])}) = judged by a person or a model of another maker than the author, with file and line as proof. "
           f"**company** ({sum(r['check'] == 'company' for r in RULES['rules'])}) = asked once for the whole company. Weight 1 = money, customer data or the law; 2 = a customer is hurt; 3 = the next change is slower.", ""]
    for g in GROUPS:  # one table per group
        mine = [r for r in RULES["rules"] if r["group"] == g]
        out += [f"## {g} ({len(mine)})", "", "| No. | Fault it stops | What must be true | How it is checked | Weight | From his lists | Source |", "|---|---|---|---|---|---|---|"]
        for r in mine:
            head, _, tail = r["source"].partition(":")
            url = RULES["sources"].get(r["source"]) or RULES["sources"][head].format(tail)
            label = {"asvs": "OWASP ASVS " + tail, "ow": "OWASP " + tail.replace("_", " "), "gg": "Google " + tail, "12f": "12 factors: " + tail, "wcag": "WCAG " + tail}.get(head, r["source"].replace(":", " "))
            out.append(f"| {r['n']} | {r['title']} | {r['rule']} | {'read' if r['check'] == 'review' else r['check']}: {r['how'].replace('|', '/')} | {r['weight']} | {', '.join(r['his']) or 'new'} | [{label}]({url}) |")
        out.append("")
    out += [f"## The 16 checks about the company, asked on {COMPANY['asked']}", "", "| No. | Check | Answer | What was looked at |", "|---|---|---|---|"]
    out += [f"| {r['n']} | {r['title']} | {COMPANY['answers'][str(r['n'])]['a']} | {COMPANY['answers'][str(r['n'])]['why']} |" for r in RULES["rules"] if r["check"] == "company"]
    return "\n".join(out) + "\n"


def changed(ref, root):
    names = subprocess.run(["git", "-C", str(root), "diff", "--name-only", f"{ref}...HEAD"], capture_output=True, text=True, check=True).stdout.split()
    return [p["id"] for p in PRODUCTS if any(n.startswith(tuple(p["src"] + p["server"] + p["tests"] + p.get("sql", []) + p.get("pkg", []))) for n in names)]


def fault(hit):
    """A fault without its line number and counts, so moving a line is not a new fault."""
    import re
    return hit[0], re.sub(r"\d+", "#", hit[2])


def new_faults(now, before):
    """Faults that are in `now` and were not in `before`: a check that was fine and is missed, or one more place in a missed check."""
    out = []
    for r in RULES["rules"]:
        k = str(r["n"])
        a, b = now.get(k, ["na", "", []]), before.get(k, ["na", "", []])
        if a[0] == "miss":
            left = collections.Counter(fault(h) for h in b[2] if b[0] in ("miss", "look"))
            fresh = []
            for h in a[2]:
                left[fault(h)] -= 1
                if left[fault(h)] < 0:
                    fresh.append(h)
            out += [(r, h) for h in fresh]
    return out


def score_all(ids, root, read, numbers):
    def one(p):
        return p["id"], judge(Facts({**p, "measured": numbers.get(p["id"], {})}, root), read)
    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(one, [p for p in PRODUCTS if p["id"] in ids]))


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--out", type=Path, default=Path("/tmp/code155")); a.add_argument("--only", nargs="*"); a.add_argument("--root", type=Path, default=ROOT)
    a.add_argument("--changed", metavar="REF"); a.add_argument("--before", type=Path); a.add_argument("--md", action="store_true")
    a = a.parse_args(argv)
    if a.md:
        (HERE.parent / "CODE-155.md").write_text(markdown(), encoding="utf-8")
        return 0
    ids = changed(a.changed, a.root.resolve()) if a.changed else a.only or [p["id"] for p in PRODUCTS]
    read, numbers = load("read.json", {}), load("measured.json", {})
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / "score.json"
    score = json.loads(path.read_text(encoding="utf-8")) if path.exists() and not a.before else {}
    score.update(score_all(ids, a.root.resolve(), read, numbers))
    path.write_text(json.dumps(score, ensure_ascii=False, indent=1), encoding="utf-8")
    (a.out / "score.md").write_text(table(score) + "\n", encoding="utf-8")
    print(table(score))
    if not a.before:
        return 0
    old, bad = score_all(ids, a.before.resolve(), read, numbers), []
    for pid in ids:
        bad += [f"- {pid}, check {r['n']} ({r['title']}): {h[0]}:{h[1]} {h[2]}" for r, h in new_faults(score[pid], old[pid])]
    print("\n".join(["\nNew faults in this change:"] + bad) if bad else "\nNo new fault in this change.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
