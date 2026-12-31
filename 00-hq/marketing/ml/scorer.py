#!/usr/bin/env python3
"""Tula, the ML scorer of the marketing team: ranks hooks and posts (stdlib, no model calls, runs inside swarm.py).

Models, best available first (all small JSON weight files in 00-hq/knowledge/marketing/ml/):
1. post_model.json: learned from Kalpa's own post results (learner.py trains it once 150+ results exist).
2. hook_model.json: learned from the Upworthy Research Archive (32,487 real headline A/B tests, CC BY 4.0; train_hooks.py).
   It only replaces the prior when it beat the prior on a later, held-out time period.
3. PRIOR: hand weights taken from published studies (signs and rough sizes only). Used until a trained model exists.
Scores are 0-1 and only ever RANK drafts of one campaign; they are never shown as a promise of reach.
"""
from __future__ import annotations

import json
import math
import os

try:
    from . import features as F
    from . import hooks_and_lint as HL
except ImportError:  # run as a script
    import features as F  # type: ignore
    import hooks_and_lint as HL  # type: ignore

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
MODELS = os.path.join(ROOT, "00-hq", "knowledge", "marketing", "ml")
# Signs from: Robertson et al. 2023 (negative words +, longer +), Gligoric et al. 2023 (longer +, readability no effect),
# Hu et al. 2025 (numbers and "you" +, "?" and ALL CAPS -). Sizes are deliberately small: a prior, not a finding.
PRIOR = {"name": "prior", "dense": {"words_15": 0.3, "has_number": 0.2, "starts_number": 0.1, "question": -0.15,
                                    "exclaim": -0.2, "caps_ratio": -1.5, "hashtags": -0.05, "you": 0.15, "neg_words": 0.25,
                                    "pos_words": 0.05, "cta": 0.1},
         "hash": {}, "source": "hand prior from published studies (not trained)"}
LIMITS = {"telegram": 700, "instagram": 900, "facebook": 900, "threads": 480, "bluesky": 280}  # mkt-copywriter SOP


def load_model(name: str, root: str | None = None):
    path = os.path.join(root or MODELS, f"{name}.json")
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        return m if isinstance(m.get("dense"), dict) and isinstance(m.get("hash", {}), dict) else None
    except (OSError, ValueError):
        return None


def active(kind: str = "hook", root: str | None = None) -> dict:
    """The model Tula uses now: own-results model for posts when present, then the Upworthy hook model, then the prior."""
    if kind == "post":
        m = load_model("post_model", root)
        if m:
            return m
    return load_model("hook_model", root) or PRIOR


def raw(text: str, model: dict) -> float:
    d = F.dense(text)
    s = sum(float(w) * d.get(k, 0.0) for k, w in model.get("dense", {}).items())
    hw = model.get("hash") or {}
    if hw:
        s += sum(float(hw.get(str(k), 0.0)) * v for k, v in F.hashed(text).items())
    return s


def score(text: str, model: dict | None = None) -> float:
    z = raw(text, model or active("hook"))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))


def first_line(text: str) -> str:
    return next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")


def score_post(text: str, channels=(), root: str | None = None) -> float:
    """0 when the post is over a channel's limit; else the post model (or hook model) minus AI-slop penalties."""
    if any(len(text or "") > LIMITS.get(c, 10_000) for c in channels):
        return 0.0
    m = active("post", root)
    base = score(text if m.get("name") == "post_model" else first_line(text), m)
    lint = HL.lint_caption(text or "")
    slop = sum(1 for i in lint["issues"] if i.startswith(("ai_slop_phrase", "too_many_hashtags")))
    return round(max(0.05, base * (0.5 ** slop)), 6) if slop else base


def rank_hooks(hooks: list[str], root: str | None = None) -> list[tuple[float, str]]:
    m = active("hook", root)
    seen, out = set(), []
    for h in hooks:
        key = " ".join(h.lower().split())
        if key and key not in seen:
            seen.add(key)
            out.append((round(score(h, m), 4), h.strip()))
    return sorted(out, key=lambda x: -x[0])
