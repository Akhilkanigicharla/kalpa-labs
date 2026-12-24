#!/usr/bin/env python3
"""Cross-family fact-grounding judge for public drafts (24 Dec 2026).

Akhil, via the coordinator: "a judge from another model family compares each claim with the sheet and
quotes the line that supports it, or fails the draft."

Why a quote that is checked in code: an LLM judge that only says PASS can hallucinate agreement
(FActScore, Min et al. 2023; CRITIC, Gou et al. 2023 - both cited in facts_check.py). So the judge must
QUOTE the fact-sheet line that backs each claim, and this module verifies IN CODE (0 tokens): (1) the
quote is really a line in the sheet, and (2) the quote is relevant to the claim - every number in the
claim must appear in the quote, and an English claim must share a content word with it, so a real but
UNRELATED sheet line can't be passed off as support. A claim that fails either check fails the draft,
whatever the judge says. The judge model must be from a different family than the writer (judges favour
their own family; Panickssery et al. 2024); runner.judges_for already picks one, so the caller passes a
cross-family `call`. The paid-Claude-plan disclosure a skill post must carry is a required line, not a
claim, so the judge reports it as MISSING and that also fails.

Fail CLOSED: if no judge family answers, the result is UNCHECKED - neither PASS nor FIX. An UNCHECKED
draft is NOT approved and must not reach Sir's approval queue; it waits and is re-checked later with
another family. Only PASS (gate clean + every claim grounded) clears a draft.

This runs AFTER facts_check (the deterministic regex gate) and strengthens the existing Vigil judge; it
replaces nothing. The model call is injected, so the whole module is tested with no network (see
test_facts_judge.py). Standard library only.
"""
import re

STOP = {"the", "a", "an", "and", "or", "is", "are", "it", "for", "with", "your", "you", "our", "we", "in",
        "on", "of", "to", "one", "per", "at", "most", "from", "needs", "need", "that", "this", "its", "as"}

PROMPT = (
    "You are Vigil, Kalpa Labs' fact-grounding judge. You are given a FACT SHEET and a DRAFT marketing post.\n"
    "The DRAFT may state ONLY things the FACT SHEET supports. For EVERY factual claim in the DRAFT - each price, "
    "offer, feature, number, timing and the 'needs a paid Claude plan' line - output exactly one line:\n"
    "  CLAIM: <the claim, short> | QUOTE: <the verbatim words copied from the FACT SHEET that support it>\n"
    "If the FACT SHEET does not support a claim, write QUOTE: UNSUPPORTED (copy nothing).\n"
    "If the DRAFT sells a skill but never says it needs a paid Claude plan with code execution, add a line:\n"
    "  MISSING: paid-Claude-plan line\n"
    "Copy each QUOTE word for word from the FACT SHEET; do not paraphrase it. End with 'VERDICT: PASS' only if "
    "every claim has a real QUOTE and nothing is MISSING, otherwise 'VERDICT: FIX'."
)


def _norm(s):
    return re.sub(r"\s+", " ", (s or "").lower()).strip()


def verify(verdict_text, sheet):
    """Parse the judge's CLAIM/QUOTE and MISSING lines and check them in code.
    A claim passes only when its QUOTE is a verbatim (whitespace-normalised) substring of the sheet.
    Returns (ok: bool, issues: list[str])."""
    s = _norm(sheet)
    issues = []
    claims = re.findall(r"CLAIM:\s*(.*?)\s*\|\s*QUOTE:\s*(.*)", verdict_text or "", re.I)
    if not claims:
        return False, ["the judge returned no CLAIM/QUOTE lines"]
    for claim, quote in claims:
        claim = claim.strip()
        q = _norm(quote)
        if not q or q in ("unsupported", "none", "n/a") or quote.strip().upper().startswith("UNSUPPORTED"):
            issues.append(f'unsupported claim: "{claim[:70]}" is not in the fact sheet')
            continue
        if len(q) < 6 or q not in s:
            issues.append(f'claim "{claim[:50]}" cites a quote that is not a line in the fact sheet')
            continue
        # Relevance: a real line is not proof. Every number in the claim must be in the quote, and an
        # English claim must share a content word with it, or the quote is an unrelated line.
        missing = {n for n in re.findall(r"\d+", claim.replace(",", ""))} - {n for n in re.findall(r"\d+", quote.replace(",", ""))}
        words = {w for w in re.findall(r"[a-z]{4,}", claim.lower()) if w not in STOP}
        if missing:
            issues.append(f'the quote for "{claim[:40]}" is missing {sorted(missing)[0]} from the claim - wrong line')
        elif words and not (words & set(re.findall(r"[a-z]{4,}", q))):
            issues.append(f'the quoted line looks unrelated to the claim "{claim[:50]}"')
    for miss in re.findall(r"MISSING:\s*(.+)", verdict_text or "", re.I):
        issues.append(f"missing required line: {miss.strip()[:60]}")
    seen, out = set(), []
    for i in issues:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return (not out), out[:8]


def judge(draft, sheet, call):
    """call(messages) -> the judge model's reply text; inject runner's cross-family call.
    Returns (label, issues): PASS/[] (every claim grounded), FIX/[...] (a claim fails), or
    UNCHECKED/[] when no judge family answered. Fail closed: UNCHECKED is NOT a pass - the draft
    is held out of the approval queue and re-checked later with another family."""
    messages = [{"role": "system", "content": PROMPT},
                {"role": "user", "content": f"FACT SHEET:\n{sheet}\n\nDRAFT:\n{draft}"}]
    text = call(messages) or ""
    if not re.search(r"CLAIM:", text, re.I):   # unavailable or off-format: not checked, not passed
        return "UNCHECKED", []
    ok, issues = verify(text, sheet)
    return ("PASS" if ok else "FIX"), issues
