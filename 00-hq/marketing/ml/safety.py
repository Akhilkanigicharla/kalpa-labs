#!/usr/bin/env python3
"""Kavach, the code safety screen: hard rules every post must pass before it reaches the outbox (stdlib, no model calls).

It runs before the legal team reads the pack (its flags are printed in the pack for Vidhi) and again when cleared posts go to
the outbox: a post with a hard flag is held back even after legal clears it. Rules come from the Kalpa rules (CLAUDE.md
rule 4 and the mkt-copywriter SOP): no promises of results, no prices or offers in tips posts, only Kalpa's own links,
at most 3 hashtags, within each channel's length.
"""
from __future__ import annotations

import re

try:
    from .scorer import LIMITS
except ImportError:
    from scorer import LIMITS  # type: ignore

PROMISE = re.compile(r"\b100\s?%|\b(guarantee[sd]?|assured|sure[- ]shot|selection (is )?certain|rank ?(no\.? ?)?1|number one|"
                     r"no\.? ?1|best in india|risk[- ]free|double your|get rich)\b", re.I)
PRICE = re.compile(r"(₹|\bRs\.?\s?\d|\bINR\s?\d|\$\s?\d|\d+\s?%\s?off|\bdiscount\b|\bcoupon\b)", re.I)
LINK = re.compile(r"(https?://[^\s)>\]]+|\bt\.me/[^\s)>\]]+|\bwww\.[^\s)>\]]+)", re.I)
OWN = ("kalpalabs.dpdns.org", "t.me/kalpalabs")


def flags(text: str, channels=(), product: bool = False, extra_links=()) -> list[str]:
    t = text or ""
    out = []
    if PROMISE.search(t):
        out.append(f"promise of results: '{PROMISE.search(t).group(0)}'")
    if not product and PRICE.search(t):
        out.append(f"price or offer in a tips post: '{PRICE.search(t).group(0)}'")
    allowed = tuple(OWN) + tuple(x.split("://")[-1].rstrip("/").lower() for x in extra_links if x)
    for m in LINK.finditer(t):
        link = m.group(0).split("://")[-1].lower()
        if not any(link.startswith(a) or link.startswith("www." + a) for a in allowed):
            out.append(f"link not Kalpa's own: '{m.group(0)}'")
    if len(re.findall(r"(?<!\w)#\w", t)) > 3:
        out.append("more than 3 hashtags")
    for c in channels:
        if len(t) > LIMITS.get(c, 10_000):
            out.append(f"over the {c} limit ({len(t)} > {LIMITS[c]} characters)")
    return out
