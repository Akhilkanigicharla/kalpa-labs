#!/usr/bin/env python3
"""A491: code checks for the legal and advisory teams, run before the LLM judge (same place as facts_check.py).

Why in code: legal AI tools still invent 17-33% of their answers even with retrieval (Magesh et al. 2024, arXiv 2405.20362) and
models get finance maths wrong (FinanceBench, arXiv 2311.11944). So a legal finding must quote words that really are in the file it
reviews, and an advisory brief must cite sources that exist and do arithmetic that adds up. Research: 00-hq/research/agent-patterns-2026-12-13.md.

    check("legal", draft, context)   -> [] when clean, else short fix lines
    check("advice", draft, context, root)
Standard library only.
"""
import html, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

FINDING = re.compile(r"^\s*(?:[-*]\s*)?(?:\*\*)?(?:\d{1,2}[.)]\s*)?(?:\*\*)?\s*(P[012])\b(?!\s*=)")  # "1. P0 · L12 · ..."
QUOTE = re.compile(r"[\"“]([^\"“”\n]{3,240})[\"”]")
ABSENT = re.compile(r"\b(?:missing|absent|not (?:found|present|stated|shown|listed|given|mentioned|named)|no (?:mention|sign) of|"
                    r"does not (?:say|state|show|list|mention|name|give)|nowhere)\b", re.I)
CHECK_ID = re.compile(r"\bL(?:[1-9]|[12]\d|30)\b")
CERTAIN = re.compile(r"\b(?:fully|100\s?%|completely|totally)\s+(?:legal|compliant|safe)\b|\bno legal (?:risk|issues?)\b|"
                     r"\b(?:this|the) (?:page|draft|offer|listing|site|post) is (?:legal|compliant|legally safe)\b|\bguaranteed? (?:to be )?compliant\b", re.I)
VERDICT = re.compile(r"^\s*(?:[-*]\s*)?\**\s*verdict\s*\**\s*:\s*\**\s*(RECOMMEND|DON['’]?T|DO NOT|INSUFFICIENT DATA)\b", re.I | re.M)
SOURCES = re.compile(r"^\s*(?:#+\s*)?\**\s*sources?\s*\**\s*:?(.*)$", re.I | re.M)
URL = re.compile(r"https?://[^\s)\]>`\"']+")
PATH = re.compile(r"`([0-9A-Za-z_.-]+(?:/[0-9A-Za-z_.\[\]-]+)+)(?:#L\d+-L\d+)?`")
NUM = r"[₹$]?\s?(\d[\d,]*(?:\.\d+)?)"
EQ = r"\s*(?:=|≈|~=)\s*"
SUM = re.compile(NUM + r"\s*([×x*/÷+−-])\s*" + NUM + EQ + NUM)
DOLLAR = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)")
PCT = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s?%\s*(?:of|×|x|\*)\s*" + NUM + EQ + NUM)  # "2.36% of ₹999 = ₹23.58"
PCT2 = re.compile(NUM + r"\s*(?:×|x|\*)\s*(\d[\d,]*(?:\.\d+)?)\s?%" + EQ + NUM)  # "₹999 × 2.36% = ₹23.58"
DOMAIN = re.compile(r"^[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|in|io|org|net|co|ai|app|dev|so|gg|me|us|uk)(?:/|$)", re.I)


def plain(text):
    """Page text as a reader sees it: tags removed, entities decoded, quotes and spaces normalised, lower case."""
    t = html.unescape(re.sub(r"<[^>]+>", " ", text or ""))
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    return re.sub(r"\s+([.,;:!?])", r"\1", re.sub(r"\s+", " ", t)).strip().lower()


def quote_found(q, ctx_plain):
    """Every part of the quote (split at ... or …) of 2+ words must appear in the files, ignoring case and spacing."""
    parts = [p.strip(" .,;:") for p in re.split(r"\.\.\.|…", q)]
    parts = [p for p in parts if len(p.split()) >= 2 or (p and len(parts) == 1)]
    return all(plain(p) in ctx_plain for p in parts) if parts else True


def legal(draft, context):
    issues, ctx = [], plain(context)
    findings = 0
    for n, line in enumerate((draft or "").splitlines(), 1):
        if not FINDING.match(line) or len(re.findall(r"[A-Za-z0-9]+", FINDING.sub("", line, 1))) < 4:
            continue  # not a finding, or a heading such as "**P0 (fix now)**"
        findings += 1
        quotes = QUOTE.findall(re.split(r"\b(?:rule|fix|why|replace(?:ment)?)\s*:", line, maxsplit=1, flags=re.I)[0])  # quotes in the fix are new text
        if not quotes and not ABSENT.search(line):
            issues.append(f"line {n}: a finding must quote the exact words from the file in \"double quotes\", or say MISSING: <what>")
        for q in quotes:
            if not quote_found(q, ctx):
                issues.append(f"line {n}: the quoted words \"{q[:50]}\" are not in the file reviewed; copy them exactly or drop the finding")
                break
        if not CHECK_ID.search(line):
            issues.append(f"line {n}: name the checklist rule it breaks (L1-L30)")
    m = CERTAIN.search(draft or "")
    if m:
        issues.append(f"never certify: \"{m.group(0)}\"; write 'no issue found against checks L1-L30; not legal advice'")
    if not re.search(r"not legal advice", draft or "", re.I):
        issues.append("add the line 'Not legal advice: checked against Kalpa checks L1-L30 only.'")
    if not re.search(r"^\s*\**\s*lawyer read\s*\**\s*:", draft or "", re.I | re.M):
        issues.append("end with 'Lawyer read: NEEDS LAWYER - <why>' or 'Lawyer read: none needed for these findings'")
    if not findings and not re.search(r"no (?:issue|finding|problem)s? found", draft or "", re.I):
        issues.append("no findings listed: list them as '1. P0 · L<id> · \"quote\" · Rule · Fix', or write 'No issues found against checks L1-L30'")
    return issues


def _num(s):
    return float(s.replace(",", ""))


def maths(draft):
    """Re-do every 'a op b = c' in the draft. Rupee and dollar rounding: within half a unit (rounding) or 1%."""
    bad = []
    for m in SUM.finditer(draft or ""):
        a, op, b, c = _num(m.group(1)), m.group(2), _num(m.group(3)), _num(m.group(4))
        if op in "/÷" and b == 0:
            bad.append(f"maths: division by zero in \"{m.group(0)[:40]}\"")
            continue
        want = {"×": a * b, "x": a * b, "*": a * b, "/": a / b if b else 0, "÷": a / b if b else 0, "+": a + b, "-": a - b, "−": a - b}[op]
        if abs(want - c) > max(0.51, 0.01 * abs(want)):
            bad.append(f"maths: \"{m.group(0)[:50]}\" is wrong; {m.group(1)} {op} {m.group(3)} = {round(want, 2):g}")
    for m in _pcts(draft):
        want, c = _num(m.group(1)) / 100 * _num(m.group(2)), _num(m.group(3))
        if abs(want - c) > max(0.51, 0.01 * abs(want)):
            bad.append(f"maths: \"{m.group(0)[:50]}\" is wrong; {m.group(1)}% of {m.group(2)} = {round(want, 2):g}")
    return bad


class _Pct:  # "₹999 × 2.36% = c" read as "2.36% of ₹999 = c"
    def __init__(self, m):
        self.m = m

    def group(self, i):
        return self.m.group(0) if i == 0 else self.m.group({1: 2, 2: 1, 3: 3}[i])


def _pcts(draft):
    return list(PCT.finditer(draft or "")) + [_Pct(m) for m in PCT2.finditer(draft or "")]


def derived(draft):
    """Results of the draft's own correct sums ('a op b = c' → c): worked out, not invented, so facts_check lets them through.
    Only results: every input still has to be in COMPANY FACTS or the files given."""
    out = set()
    for m in list(SUM.finditer(draft or "")) + _pcts(draft):
        if not maths(m.group(0)):
            out.add((m.group(4) if isinstance(m, re.Match) and m.re is SUM else m.group(3)).replace(",", "").split(".")[0])
    return out


def advice(draft, context, root=ROOT, allowed=None):
    issues, d = [], draft or ""
    if not VERDICT.search(d):
        issues.append("add a line 'Verdict: RECOMMEND <option> | DON'T | INSUFFICIENT DATA - <why>'")
    insufficient = bool(re.search(r"verdict\s*\**\s*:\s*\**\s*insufficient data", d, re.I))
    src = SOURCES.search(d)
    tail = d[src.start():] if src else ""
    paths = PATH.findall(tail)
    urls = URL.findall(tail)
    if not src or not (paths or urls):
        if not insufficient:
            issues.append("add 'Sources:' with the repo files (in `backticks`) your numbers came from")
    ctx_low = (context or "").lower()
    for p in paths:
        if DOMAIN.match(p):  # `rival.com/pricing` is a link, not a repo file: it must appear in the files given
            if p.lower().rstrip("/") not in ctx_low:
                issues.append(f"source {p[:60]} is not in the files given; cite only links that appear there (no invented URLs)")
            continue
        if not os.path.exists(os.path.join(root, p)):
            issues.append(f"source `{p}` does not exist in the repo; cite only files you were given")
    for u in urls:
        if u.rstrip(".,;").lower() not in ctx_low:
            issues.append(f"source {u[:60]} is not in the files given; cite only links that appear there (no invented URLs)")
    issues += maths(d)
    if allowed is not None:
        for amt in DOLLAR.findall(d):
            n = amt.replace(",", "").split(".")[0]
            if n not in allowed:
                issues.append(f"price ${amt} is not in COMPANY FACTS or the files given")
    return issues


def check(kind, draft, context="", root=ROOT, allowed=None):
    if kind == "legal":
        out = legal(draft, context)
    elif kind == "advice":
        out = advice(draft, context, root, allowed)
    else:
        return []
    seen, res = set(), []
    for i in out:
        if i not in seen:
            seen.add(i); res.append(i)
    return res[:8]
