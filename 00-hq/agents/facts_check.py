#!/usr/bin/env python3
"""Deterministic claim check for agent drafts (A479, 11 Dec 2026). Runs in code before any LLM judge.

Why: drafts kept inventing company facts (prices, "official WhatsApp API", savings %, customer counts) and an LLM judge
misses some of them (FActScore, Min et al. 2023: only 58% of a chat model's atomic facts were supported; CRITIC, Gou et al.
2023: critique works when it is checked with an outside tool). This file is that outside tool: every rupee amount must
exist in the locked price files or in the repo files the agent was given, and banned claims fail unless the same words
are in those files or the line is marked UNVERIFIED.

    python3 00-hq/agents/facts_check.py            # scan every draft in 00-hq/knowledge (baseline numbers, JSON)
    python3 00-hq/agents/facts_check.py --md       # same, as a short table
Standard library only.
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import draft_checks  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRICE_FILES = ["00-hq/agents/company-facts.md", "01-botbhai/docs/sales/prices.json", "03-kits/shop/shop.json", "06-finops/README.md"]

# (label, pattern). Matched case-insensitively per line; skipped when the line says UNVERIFIED or the repo files say it too.
BANNED = [
    ("guarantee", r"(?:\b(?:we|kalpa|botbhai|our \w+)\s+guarantees?\b|\bguaranteed\s+(?:results?|bookings?|sales|profits?|returns?|savings|ranks?|selection|marks|success|leads)|money[- ]back guarantee)"),
    ("100% claim", r"\b100\s?%\s*(?:accurate|guaranteed|safe|results?|success|satisfaction)"),
    ("certified", r"\bcertified\b"),
    ("number one", r"(?:(?<![#\w])#1\s+(?:choice|rated|app|bot|platform|tool|in)\b|\bnumber one\b|\bbest in (?:india|hyderabad|telangana)\b)"),
    ("invented customers", r"\b(?:trusted by|loved by|used by|join)\s+\d[\d,]*\+?\s+(?:happy\s+)?(?:customers|clients|salons|gyms|users|students|businesses|buyers)"),
    ("whatsapp api claim", r"\b(?:official\s+whatsapp(?:\s+business)?\s+api|whatsapp\s+business\s+api|built on (?:the )?(?:official )?whatsapp)"),
    ("savings %", r"(?:\b(?:save|saves|saving|cut|cuts|reduce[sd]?|boost[s]?|increase[sd]?|more|fewer|less)\b[^.\n]{0,30}?\b\d{1,3}\s?(?:-|–|to)?\s?\d{0,3}\s?%[^.\n]{0,25}?\b(?:costs?|bills?|spend|bookings?|sales|revenue|leads?|no-shows?|customers?|profits?|savings|footfall|enquiries)|\b\d{1,3}\s?(?:-|–|to)\s?\d{1,3}\s?%\s+(?:savings|cheaper|more bookings|more sales))"),
]
# 12 Dec 2026 (Akhil: "Does our business agents know that"): nothing is on sale until company-facts.md says so, so a line that
# names a price and says it can be bought now is a false claim.
SALE_CLAIM = r"\b(?:buy now|order now|shop now|pay now|purchase now|available now|now available|on sale now|now on sale|get it (?:now|today)|grab (?:it|yours)|checkout now)\b"
PRICED = r"(?:₹|\bRs\.?\s?|\bINR\s?|\$|€)\s?\d"
PLACEHOLDER = r"(\[(?:PRICE|AMOUNT|NUMBER|X+)\]|\bTBD\b|lorem ipsum|<insert|\bXXX+\b)"  # [Name]/{{name}} are merge fields, not gaps
MONEY = r"(?:₹|\bRs\.?\s?|\bINR\s?)\s?(\d[\d,]*(?:\.\d+)?)"


def _nums(text):
    return {n.replace(",", "").rstrip(".").split(".")[0] for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text or "")}


def allowed_amounts(context="", root=ROOT):
    """Every number in the locked price files plus every number in the repo files the agent was shown."""
    ok = set()
    for p in PRICE_FILES:
        try:
            ok |= _nums(open(os.path.join(root, p), encoding="utf-8").read())
        except OSError:
            pass
    return ok | _nums(context)


def check(draft, context="", root=ROOT, allowed=None, kind=""):
    """Return a list of short issue strings ([] = clean). context = the repo files and task text the agent was given.
    kind "code": rupee amounts in code and test data are not price claims, so only banned claims and placeholders count."""
    issues, ctx_low = [], (context or "").lower()
    allowed = allowed if allowed is not None else allowed_amounts(context, root)
    for line in (draft or "").splitlines():
        low = line.lower()
        if "unverified" in low or re.search(r"\b(?:don['’]?t|do not|avoid|never say|banned|wrong:|bad:)", low):
            continue  # marked, or a "don't write this" example
        example = re.search(r"\b(?:example|e\.g\.|sample|illustrat|assume|suppose|for instance)\w*|ఉదాహరణ|उदाहरण|\?\s*$", low)
        for amt in ([] if kind == "code" or example else re.findall(MONEY, line, re.I)):
            n = amt.replace(",", "").split(".")[0]
            if n and n not in allowed:
                issues.append(f"price ₹{amt} is not in the price files or the repo files given")
        for label, pat in BANNED:
            m = re.search(pat, low, re.I)
            if m and m.group(0).strip() not in ctx_low:
                issues.append(f"{label}: \"{m.group(0).strip()[:60]}\" is not backed by the repo files (cut it; only internal notes may mark it UNVERIFIED)")
        m = re.search(SALE_CLAIM, low)
        if m and re.search(PRICED, line, re.I):
            issues.append(f"sale claim: \"{m.group(0)}\" next to a price, but nothing is on sale yet (company-facts.md): write 'opens soon'")
        m = re.search(PLACEHOLDER, line, re.I)
        if m:
            issues.append(f"unfinished placeholder \"{m.group(0)[:30]}\"")
    issues += draft_checks.check(draft, context, kind)  # 23 Dec 2026: leaked working + trust claims (DeepSeek Harness skills)
    seen, out = set(), []
    for i in issues:  # one line per distinct issue, at most 8
        if i not in seen:
            seen.add(i); out.append(i)
    return out[:8]


def as_fix(issues):
    return "FIX:\n" + "\n".join(f"- {i}" for i in issues[:5])


def _task_index(root):
    idx = {}
    for f in sorted(os.listdir(os.path.join(root, "00-hq/tasks"))):
        if f.endswith(".json"):
            for t in json.load(open(os.path.join(root, "00-hq/tasks", f), encoding="utf-8")):
                idx[t["id"]] = t
    return idx


def scan(root=ROOT):
    """Check every saved draft against the files its task read. Returns per-draft results."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from runner import read_context, MAX_CONTEXT_CAP  # noqa: E402
    idx, rows = _task_index(root), []
    kdir = os.path.join(root, "00-hq/knowledge")
    for f in sorted(os.listdir(kdir)):
        if not f.endswith(".md") or f.upper() == f:  # README.md, REVIEW-QUEUE.md
            continue
        tid = f[:-3]
        t = idx.get(tid, {})
        ctx = read_context(t.get("read"), root, MAX_CONTEXT_CAP) + "\n" + t.get("title", "") + "\n" + t.get("details", "")
        body = open(os.path.join(kdir, f), encoding="utf-8").read()
        body = body.split("\n", 3)[-1] if body.startswith("# ") else body  # skip the runner's header lines
        if t.get("status") == "rejected":   # dropped drafts are not used anywhere (22 Dec 2026: they still counted as problems)
            continue
        issues = check(body, ctx, root)
        if t.get("world") == "b7":   # market prices in Trading Lab research are data, not sale prices (b7 is never sold)
            issues = [i for i in issues if not i.startswith("price ")]
        rows.append({"id": tid, "owner": t.get("owner", "?"), "status": t.get("status", "?"), "issues": issues})
    return rows


def summary(rows):
    n = len(rows)
    bad = [r for r in rows if r["issues"]]
    kinds = {}
    for r in bad:
        for i in r["issues"]:
            k = i.split(":")[0].split(" ")[0] if not i.startswith("price") else "price"
            kinds[k] = kinds.get(k, 0) + 1
    return {"drafts": n, "with_issues": len(bad), "clean_pct": round(100 * (n - len(bad)) / n, 1) if n else 0, "issue_kinds": kinds}


if __name__ == "__main__":
    rows = scan()
    s = summary(rows)
    if "--md" in sys.argv:
        print(f"{s['drafts']} drafts, {s['with_issues']} with issues, {s['clean_pct']}% clean")
        for k, v in sorted(s["issue_kinds"].items(), key=lambda x: -x[1]):
            print(f"- {k}: {v}")
    else:
        print(json.dumps({"summary": s, "rows": [r for r in rows if r["issues"]]}, ensure_ascii=False, indent=1))
