#!/usr/bin/env python3
"""Two code checks on agent drafts, ported from DeepSeek Harness's own review skills (github.com/deepseek-ai/deepseek-harness,
MIT, read 23 Dec 2026; notes in 00-hq/research/deepseek-harness-2026-12-23.md). They run inside facts_check.check, before any
LLM judge, at 0 tokens.

1. Leaked working (dsh skill `dsh-trim-cot-leakage`): "could a reader with no access to the session verify every
   reference?" A deliverable must not carry the model's thinking, chat filler or our own prompt's section names
   ("COMPANY FACTS", "Vigil", "LAST DRAFT"). Those lines reach customers as nonsense and show how the agents are built.
2. Unproven trust claims (dsh skill `dsh-public-content-check`): words such as private, anonymous, secure, encrypted,
   "never stores", official, verified, partner need proof. In a draft they pass only when the same words are in the repo
   files the agent was given, or the line says UNVERIFIED. (facts_check.BANNED already covers guarantees, #1, 100%, savings %.)

    python3 00-hq/agents/draft_checks.py            # scan every draft in 00-hq/knowledge (counts, for before/after)
Standard library only.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# (label, pattern) for leaked working. Matched per line, case-insensitive. Each was tried on a known-bad and a clean draft.
LEAKS = [
    ("thinking tags", r"</?think>|</?thought>|</?reasoning>"),
    ("talks as an AI", r"\bas an ai\b|\bas a (?:large )?language model\b|\bi(?:'m| am) an ai\b"),
    ("talks about the prompt", r"\bthe (?:prompt|task|brief) (?:asked|asks|wants|requested|says|said)\b|\bper (?:the|your) instructions\b|\bthe user (?:asked|requested) (?:me|for)\b"),
    ("thinking out loud", r"^\s*(?:okay|ok|alright|hmm+|wait)[,.!]\s+(?:so|let|i|the|now|first|looking|actually|no)\b|^\s*let me (?:think|check|start|draft|write|re-?read|look)\b|^\s*first,? i (?:need|will|'ll) "),
    ("chat filler", r"^\s*(?:sure|certainly|of course)[,!.]\s+here(?:'s| is)\b|^\s*here(?:'s| is) (?:the|your|my) (?:revised|corrected|updated|final|full) (?:draft|version|deliverable)\b|\bi hope (?:this|that) helps\b"),
    ("our prompt's labels", r"\bCOMPANY FACTS\b|\bREPO FILES\b|\bLAST DRAFT\b|<<<|>>>|\bVigil\b|\bKALPA RULES\b"),
]
CLAIM = re.compile(r"\b(?:100\s?%\s*(?:private|secure|anonymous)|fully (?:private|secure|anonymous|encrypted)|completely (?:private|secure|anonymous)"
                   r"|end[- ]to[- ]end encrypted|bank[- ]grade (?:security|encryption)|military[- ]grade"
                   r"|(?:we|it|botbhai|kalpa) (?:never|don['’]t|do not) (?:store|save|keep|share|sell|see|read)s?\b[^.\n]{0,40}"
                   r"|(?:official|authori[sz]ed|certified|verified|approved) (?:partner|reseller|app|vendor)\b"
                   r"|(?:partnered|partners?) with (?:google|meta|whatsapp|razorpay|amazon|openai|microsoft)\b"
                   r"|(?:recommended|endorsed|approved) by (?:google|meta|whatsapp|razorpay|amazon|tgpsc|upsc|sebi|rbi)\b)", re.I)
# Lines that quote a bad example on purpose ("don't write ...", "banned: ...") are not claims.
QUOTED = re.compile(r"\b(?:don['’]?t|do not|avoid|never (?:say|write|claim|use)|banned|wrong:|bad:|instead of)\b|unverified", re.I)
KIND_SKIP_LEAKS = {"code"}  # code may print '>>>' or name Vigil in its own sources
# Customer-facing kinds (runner ROUTES). Only these get the prompt-label and trust-claim checks: internal notes may cite
# "COMPANY FACTS" as their source, but a post, page or message must not.
PUBLIC_KINDS = {"copy", "mkt_copy", "mkt_script", "mkt_reel", "mkt_hooks", "mkt_outreach", "telugu", "hindi", "indic"}
PUBLIC_ONLY = {"our prompt's labels", "talks about the prompt"}


def leaks(draft, kind=""):
    if kind in KIND_SKIP_LEAKS:
        return []
    out, fence = [], False
    for line in (draft or "").splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
            continue
        if fence or QUOTED.search(line):
            continue
        for label, pat in LEAKS:
            if label in PUBLIC_ONLY and kind not in PUBLIC_KINDS:
                continue
            m = re.search(pat, line, 0 if label == "our prompt's labels" else re.I)
            if m:
                out.append(f"leaked working ({label}): \"{m.group(0).strip()[:50]}\": a reader can't use this; cut it")
    return out


def cut_leaks(draft, kind=""):
    """24 Dec 2026: the leak check's own advice is "cut it", so a customer-facing draft has those lines cut in code instead of
    going back to a model (Hindi and SEO stages looped on "as per COMPANY FACTS" lines). Returns (draft, lines cut)."""
    if kind not in PUBLIC_KINDS or not draft:
        return draft, 0
    keep, cut, fence = [], 0, False
    for line in draft.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if not fence and leaks(line, kind):
            cut += 1
            continue
        keep.append(line)
    out = "\n".join(keep).strip()
    return (out, cut) if out else (draft, 0)


def claims(draft, context=""):
    out, ctx = [], (context or "").lower()
    for line in (draft or "").splitlines():
        if QUOTED.search(line):
            continue
        m = CLAIM.search(line)
        if m and m.group(0).strip().lower() not in ctx:
            out.append(f"trust claim \"{m.group(0).strip()[:60]}\" needs proof in the repo files (cut it: a public draft can't carry UNVERIFIED)")
    return out


# A622 (24 Dec 2026): a false "free" claim slipped past the price check (a fabricated caption called a paid skill free).
# Flag a WHOLE-PRODUCT free claim ("free tool", "free to use", "is free") in a public draft unless the fact sheet backs
# it. Narrow free offers ("free 14-day pilot", "free plan", "one free change") are not matched, so real free offers pass.
FREE_CLAIM = re.compile(r"\bfree (?:to use|tool|app|software|version|forever|for life|for everyone)\b"
                        r"|\b(?:is|it'?s|are|it is)\s+free\b|\bfor free\b"
                        r"|\b(?:completely|totally|100\s?%|entirely|always)\s+free\b", re.I)


def _free_today(context):
    for line in (context or "").splitlines():
        if line.lower().lstrip().startswith("free today"):
            return line.split(":", 1)[-1].lower()
    return ""


def free_claims(draft, context=""):
    """Whole-product 'free' claims that the fact sheet does not back (it shows a price or a paid plan)."""
    out, ctx, free_list = [], (context or "").lower(), _free_today(context)
    for line in (draft or "").splitlines():
        if QUOTED.search(line):
            continue
        m = FREE_CLAIM.search(line)
        if not m or m.group(0).strip().lower() in ctx:
            continue
        if free_list and any(w in free_list for w in re.findall(r"[a-z]{4,}", line.lower())):
            continue  # a product the fact sheet lists as free today is named on this line
        out.append(f"free-claim \"{m.group(0).strip()[:40]}\": the fact sheet shows a price or a paid plan, so cut 'free' or name the real free offer")
    return out


# A622 (24 Dec 2026, round 2): catch a wrong price, an invented feature, and a missing paid-plan line, not just "free".
NUM = re.compile(r"(?:₹|\bRs\.?\s?|\bINR\s?|\$|€)\s?\d[\d,]*(?:\.\d+)?"
                 r"|\b\d[\d,]*(?:\.\d+)?\s?(?:%|x|sec|secs|second|seconds|min|mins|minute|minutes|hour|hours|hrs|day|days|week|weeks|month|months|year|years|spaces?)\b", re.I)
SKILL_HINT = re.compile(r"\b(?:the )?(?:map story|chart story)\s+skill\b|\bskill for claude\b|\badd (?:it|the skill) to claude\b", re.I)
PLAN_LINE = re.compile(r"paid claude plan|code execution", re.I)
# The same condition in Telugu (a Telugu reader needs it in Telugu): "code execution" transliterated, or
# "చెల్లింపు" (paid) near "ప్లాన్"/plan/Claude. A Telugu skill post that keeps "code execution" in English also passes.
PLAN_LINE_TE = re.compile(r"\u0c15\u0c4b\u0c21\u0c4d\s*\u0c0e\u0c17\u0c4d\u0c1c\u0c3f\u0c15\u0c4d\u0c2f\u0c42\u0c37\u0c28\u0c4d|\u0c1a\u0c46\u0c32\u0c4d\u0c32\u0c3f\u0c02\u0c2a\u0c41[^.\n]{0,25}(?:\u0c2a\u0c4d\u0c32\u0c3e\u0c28\u0c4d|plan|claude)", re.I)
MADE_FOR_YOU = re.compile(r"\bmade[- ]for[- ]you\b|\bwe (?:make|create) (?:it|the video)\b|\bno claude plan needed\b", re.I)


def _never_say(context):
    phrases, grab = [], False
    for line in (context or "").splitlines():
        if line.lstrip().startswith("##"):
            grab = "never say" in line.lower()
            continue
        if grab and line.lstrip().startswith("- "):
            phrases.append(line.split("- ", 1)[1].strip().lower())
    return [p for p in phrases if p]


def never_say(draft, context=""):
    low = re.sub(r"\s+", " ", (draft or "").lower())
    return [f"false claim \"{p[:50]}\": the fact sheet lists this under 'never say' (it is not true of the product)"
            for p in _never_say(context) if re.sub(r"\s+", " ", p) in low]


def numbers(draft, context=""):
    ctx_nums = set(re.findall(r"\d+", (context or "").replace(",", "")))
    out, seen = [], set()
    for line in (draft or "").splitlines():
        if QUOTED.search(line):
            continue
        for m in NUM.findall(line):
            digits = re.sub(r"[^\d]", "", m)
            if digits and digits not in ctx_nums and m.strip() not in seen:
                seen.add(m.strip())
                out.append(f"number \"{m.strip()[:30]}\" is not in this product's fact sheet (wrong or invented; cut it or use a figure from the sheet)")
    return out[:2]


def skill_plan(draft):
    d = draft or ""
    if SKILL_HINT.search(d) and not (PLAN_LINE.search(d) or PLAN_LINE_TE.search(d)) and not MADE_FOR_YOU.search(d):
        return ["the skill post must say it needs a paid Claude plan with code execution turned on (in the post's language)"]
    return []


# 25 Dec 2026: an outreach reply carrying "(UNVERIFIED)" and a FAQ with "NEEDS AKHIL" answers were scored 5/5. A
# customer-facing draft with an open question in it is not finished, whatever a judge says.
PLACEHOLDER = re.compile(r"\bUNVERIFIED\b|\bNEEDS AKHIL\b|\bTODO\b|\bTBD\b|\[\?\]|\bNEEDS (?:CHECK|REVIEW|SOURCE)\b", re.I)


def placeholders(draft):
    hits = sorted({m.group(0).upper() for m in PLACEHOLDER.finditer(draft or "")})
    return [f"open question left in a public draft ({', '.join(hits)}): answer it from the fact sheet or cut the line"] if hits else []


def check(draft, context="", kind=""):
    seen, out = set(), []
    extra = (placeholders(draft) + claims(draft, context) + free_claims(draft, context) + never_say(draft, context)
             + numbers(draft, context) + skill_plan(draft)) if kind in PUBLIC_KINDS else []
    for issue in leaks(draft, kind) + extra:
        key = issue.split(":")[0]
        if key not in seen:
            seen.add(key); out.append(issue)
    return out[:4]


def kinds(root=ROOT):
    """{draft file name: task kind} from the task queues (runner.task_kind decides when a task has no kind field)."""
    import glob, json
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import runner
    out = {}
    for f in glob.glob(os.path.join(root, "00-hq/tasks/*.json")):
        data = json.load(open(f, encoding="utf-8"))
        for t in data if isinstance(data, list) else data.get("tasks", []):
            if isinstance(t, dict) and t.get("output"):
                out[os.path.basename(t["output"])] = runner.task_kind(t)
    return out


def scan(root=ROOT):
    """Counts over the drafts already in 00-hq/knowledge (all passed the current gates and the judge)."""
    folder, hits, files, kind_of = os.path.join(root, "00-hq/knowledge"), {}, 0, kinds(root)
    for name in sorted(os.listdir(folder)):
        if not name.endswith(".md") or not os.path.isfile(os.path.join(folder, name)):
            continue
        body = open(os.path.join(folder, name), encoding="utf-8").read().split("\n", 3)[-1]
        files += 1
        for issue in check(body, kind=kind_of.get(name, "")):
            label = issue.split(":")[0]
            hits.setdefault(label, []).append(name)
    return files, hits


if __name__ == "__main__":
    n, hits = scan()
    flagged = {f for v in hits.values() for f in v}
    public = sum(1 for k in kinds().values() if k in PUBLIC_KINDS)
    print(f"{n} drafts in 00-hq/knowledge ({public} customer-facing by task kind); {len(flagged)} would now be sent back")
    for label, names in sorted(hits.items(), key=lambda x: -len(x[1])):
        print(f"  {len(names):4}  {label}  e.g. {', '.join(names[:3])}")
    sys.exit(0)
