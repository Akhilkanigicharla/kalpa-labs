#!/usr/bin/env python3
"""Kalpa Labs Marketing Team v4: 26 Scored Hook Formulas, Caption Linter, Weekly Retro & 30-Day Niche Radar (27 Dec 2026).

Original Kalpa Labs code (MIT-compatible). Works alongside Tula (train_hooks.py), Abhyas (learner.py),
and Nadi (trends.py) to lift real click-through and conversion across all 7 live revenue products.
"""
from __future__ import annotations

import re
from typing import Any

# 26 high-performing short-form & social hook formulas scored by baseline engagement weight (0.70..0.98).
HOOK_FORMULAS: list[dict[str, Any]] = [
    {"id": "H01", "name": "Tool-First Proof", "weight": 0.96, "template": "{product}: {result} in {time} without {pain}."},
    {"id": "H02", "name": "Cost Shock", "weight": 0.95, "template": "Stop paying {high_cost} for {job} when {product} costs {price} once."},
    {"id": "H03", "name": "Loss Aversion", "weight": 0.94, "template": "One {failure} can wipe out {loss}. Here is the 1-click fix."},
    {"id": "H04", "name": "Before / After", "weight": 0.93, "template": "Before: {before}. After {product}: {after}."},
    {"id": "H05", "name": "Specific Number", "weight": 0.92, "template": "{count} {items} tested — only {winner} actually worked."},
    {"id": "H06", "name": "Contrarian Truth", "weight": 0.91, "template": "Everyone tells you to {common_bad}. Do {better_way} instead."},
    {"id": "H07", "name": "60-Second Demo", "weight": 0.91, "template": "Watch {product} turn {input} into {output} in 60 seconds."},
    {"id": "H08", "name": "Zero-Subscription", "weight": 0.90, "template": "No monthly fee, no account: pay {price} once and own {product}."},
    {"id": "H09", "name": "Privacy Proof", "weight": 0.89, "template": "Your {data} never leaves your browser. {product} runs 100% locally."},
    {"id": "H10", "name": "Pain-Agitate-Solve", "weight": 0.89, "template": "Tired of {pain}? {product} fixes it in {steps} steps."},
    {"id": "H11", "name": "Creator Secret", "weight": 0.88, "template": "How faceless channels make {output} without After Effects."},
    {"id": "H12", "name": "Exam Countdown", "weight": 0.88, "template": "90 days to {exam}? Stop re-reading and track every topic free."},
    {"id": "H13", "name": "Founder Transparency", "weight": 0.87, "template": "We built {product} because every existing tool charged {high_cost}."},
    {"id": "H14", "name": "Checklist Hook", "weight": 0.87, "template": "5 checks before you {action} (number 3 saves the most money)."},
    {"id": "H15", "name": "Side-by-Side", "weight": 0.86, "template": "Manual way: {slow_time}. With {product}: {fast_time}."},
    {"id": "H16", "name": "Hidden Leak", "weight": 0.86, "template": "You are losing {leak} every week without noticing. Check this first."},
    {"id": "H17", "name": "Myth Buster", "weight": 0.85, "template": "You don't need {expensive_thing} to get {result}."},
    {"id": "H18", "name": "Real Metric", "weight": 0.85, "template": "We audited {sample} and found {finding}."},
    {"id": "H19", "name": "One-Habit Fix", "weight": 0.84, "template": "One 2-minute habit that prevents {failure} forever."},
    {"id": "H20", "name": "Local-Language Edge", "weight": 0.84, "template": "Works in English, Telugu, and Hindi — because real customers don't type textbook English."},
    {"id": "H21", "name": "Free-to-Pro Ladder", "weight": 0.83, "template": "Start free today on {product}; upgrade only when you need {pro_feature}."},
    {"id": "H22", "name": "Mistake Warning", "weight": 0.83, "template": "The #1 mistake people make with {topic} (and how to fix it in 1 minute)."},
    {"id": "H23", "name": "Time-Back Promise", "weight": 0.82, "template": "Get back {hours} hours every week by automating {boring_task}."},
    {"id": "H24", "name": "Single-Question", "weight": 0.81, "template": "What happens if {disaster} hits tomorrow?"},
    {"id": "H25", "name": "Step-by-Step Recipe", "weight": 0.80, "template": "Exact 3-step workflow to go from {start} to {finish}."},
    {"id": "H26", "name": "Direct Offer", "weight": 0.79, "template": "{product} is live worldwide today ({price}) — link below."},
]

AI_SLOP_PHRASES = (
    "delve", "game-changer", "game changer", "in today's fast-paced", "unleash",
    "revolutionize", "elevate your", "tapestry", "unlock the power of", "seamless experience",
    "cutting-edge", "supercharge your", "guaranteed results", "100% guaranteed",
)

NICHE_30D_QUERIES = {
    "b8-map-story": ["animated map reel tutorial", "vox style map video ai", "faceless history reel map"],
    "b8-chart-story": ["bar chart race video maker", "animated data reel csv", "chart video without after effects"],
    "b4-tab-lifeboat": ["chrome crashed lost all tabs", "save chrome tab groups backup", "tab manager local privacy"],
    "hq-agent-team": ["free ai agent workflow github", "multi agent checker prompt", "claude code agent team"],
    "b6-ledger-peaks": ["openai api bill too high", "llm cost optimization per customer", "ai finops audit"],
    "b3-tracker": ["tgpsc group 2 study plan", "upsc ssc active recall tracker", "free exam syllabus tracker"],
    "hq-book1-part107": ["faa part 107 study guide 2027", "part 107 remote id practice test", "pass part 107 first try"],
}


def lint_caption(text: str, require_link: bool = False) -> dict[str, Any]:
    """Lint a social caption for AI tells, hook length, hashtag spam, and missing CTA."""
    issues: list[str] = []
    clean = (text or "").strip()
    if len(clean) < 30:
        issues.append("too_short(<30 chars)")
    first_line = (clean.splitlines() or [""])[0].strip()
    if len(first_line) > 125:
        issues.append(f"hook_too_long({len(first_line)}>125 chars)")
    low = clean.lower()
    for phrase in AI_SLOP_PHRASES:
        if phrase in low:
            issues.append(f"ai_slop_phrase({phrase})")
    tags = re.findall(r"(?<!\w)#[A-Za-z0-9_]+", clean)
    if len(tags) > 5:
        issues.append(f"too_many_hashtags({len(tags)}>5)")
    if require_link and "https://" not in clean:
        issues.append("missing_https_link")
    return {"ok": len(issues) == 0, "issues": issues, "hook_chars": len(first_line), "hashtags": len(tags)}


def pick_top_hooks(n: int = 5) -> list[dict[str, Any]]:
    return sorted(HOOK_FORMULAS, key=lambda h: h["weight"], reverse=True)[:n]


def weekly_retro(posts: list[dict[str, Any]]) -> dict[str, Any]:
    """Turn last week's post metrics into next week's keep/drop hook plan."""
    scored: dict[str, list[float]] = {}
    for p in posts:
        hid = str(p.get("hook_id") or "unknown")
        imp = max(1, int(p.get("impressions") or 0))
        eng = int(p.get("clicks") or 0) * 3 + int(p.get("saves") or 0) * 2 + int(p.get("likes") or 0)
        scored.setdefault(hid, []).append(eng / imp)
    ranked = sorted(((hid, sum(v) / len(v)) for hid, v in scored.items()), key=lambda x: x[1], reverse=True)
    return {
        "posts_read": len(posts),
        "keep_top": [h for h, _ in ranked[:3]],
        "drop_weak": [h for h, _ in ranked[-2:]] if len(ranked) >= 4 else [],
    }
