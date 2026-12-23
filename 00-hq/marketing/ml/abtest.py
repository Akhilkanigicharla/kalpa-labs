#!/usr/bin/env python3
"""Prayog, the A/B agent: Bayesian comparison of post variants for small samples (stdlib).

Each variant's engagement rate gets a Beta(1 + engaged, 1 + not engaged) belief. Monte Carlo draws give P(B beats A) and the
expected loss of picking B (how much rate we give up if B is really worse). Stop rule: pick B when its expected loss is under
0.1 percentage point (Stucchio, VWO SmartStats whitepaper; Kamalbasha & Eugster, arXiv 2003.02769).
Caveat written into every report: organic feeds do not randomise who sees a post, so variants posted on different days are
also compared on different days; Prayog only compares variants posted in the same time block.
"""
from __future__ import annotations

import random

STOP_LOSS = 0.001  # 0.1 percentage point


def compare(eng_a: int, n_a: int, eng_b: int, n_b: int, draws: int = 20000, seed: int = 7) -> dict:
    if min(n_a, n_b) <= 0 or eng_a > n_a or eng_b > n_b or min(eng_a, eng_b) < 0:
        raise ValueError("need 0 <= engaged <= shown and shown > 0 for both variants")
    rng = random.Random(seed)
    wins = loss_b = loss_a = 0.0
    for _ in range(draws):
        a = rng.betavariate(1 + eng_a, 1 + n_a - eng_a)
        b = rng.betavariate(1 + eng_b, 1 + n_b - eng_b)
        wins += b > a
        loss_b += max(a - b, 0.0)
        loss_a += max(b - a, 0.0)
    out = {"p_b_beats_a": round(wins / draws, 4), "loss_if_b": round(loss_b / draws, 5), "loss_if_a": round(loss_a / draws, 5)}
    out["decision"] = "B" if out["loss_if_b"] < STOP_LOSS and out["p_b_beats_a"] > 0.5 else \
        "A" if out["loss_if_a"] < STOP_LOSS and out["p_b_beats_a"] < 0.5 else "keep testing"
    return out


def best_of(variants: dict, draws: int = 20000, seed: int = 7) -> dict:
    """{name: (engaged, shown)} -> {name: P(this one is best)}."""
    rng = random.Random(seed)
    names = [k for k, (e, n) in variants.items() if n > 0 and 0 <= e <= n]
    if not names:
        return {}
    count = dict.fromkeys(names, 0)
    for _ in range(draws):
        s = {k: rng.betavariate(1 + variants[k][0], 1 + variants[k][1] - variants[k][0]) for k in names}
        count[max(s, key=s.get)] += 1
    return {k: round(v / draws, 4) for k, v in count.items()}
