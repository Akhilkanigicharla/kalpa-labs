#!/usr/bin/env python3
"""Kalpa Labs b7 Gold (XAU/USD) Quant Desk Gates & 7-Factor Research Engine (27 Dec 2026).

Original Kalpa Labs code (zero third-party code copied). Implements:
  1. Strategy promotion pipeline: HOLD_OUT -> INCUBATION -> LIBRARY with independent
     Analyst, Builder, Verifier, and Head-of-Desk gates (prevents overfitted strategies
     from ever reaching real money).
  2. Seven XAU/USD research & no-trade filters:
     - Macro Intelligence (DXY trend, US10Y yield, Fed stance)
     - Liquidity Behaviour (sweep + displacement confirmation)
     - Session Specialist (Asian / London / New York session rules)
     - Economic Event Impact (CPI, NFP, PCE, FOMC blackout window)
     - Volatility Strategist (ATR / ADR regime -> breakout, pullback, range, or flat)
     - Gold-DXY Correlation Analyst (rolling correlation alignment)
     - Rule-Based No-Trade Guard (hard blocks when risk/edge conditions fail)
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

STAGES = ("HOLD_OUT", "INCUBATION", "LIBRARY")
HIGH_IMPACT_EVENTS = frozenset({"CPI", "NFP", "PCE", "FOMC"})
SESSIONS = ("ASIAN", "LONDON", "NEW_YORK", "OVERLAP")


@dataclass(frozen=True)
class GoldMarketContext:
    dxy_trend: str          # "up" | "down" | "flat"
    us10y_trend: str        # "up" | "down" | "flat"
    fed_stance: str         # "hawkish" | "dovish" | "neutral"
    liquidity_sweep: bool   # swept prior high/low with close-back confirmation
    session: str            # ASIAN | LONDON | NEW_YORK | OVERLAP
    mins_to_high_event: int # minutes to nearest CPI/NFP/PCE/FOMC (999 if none)
    event_name: str         # "" or one of HIGH_IMPACT_EVENTS
    atr_ratio: float        # current ATR / 20-day median ATR
    adr_used_pct: float     # % of Average Daily Range already consumed (0..150)
    xau_dxy_corr: float     # rolling 20-bar correlation (-1.0 .. +1.0)
    direction: str          # "long" | "short"


def macro_score(ctx: GoldMarketContext) -> int:
    """Factor 1: Macro alignment score (-3..+3) for the proposed direction."""
    bull = 0
    bull += 1 if ctx.dxy_trend == "down" else (-1 if ctx.dxy_trend == "up" else 0)
    bull += 1 if ctx.us10y_trend == "down" else (-1 if ctx.us10y_trend == "up" else 0)
    bull += 1 if ctx.fed_stance == "dovish" else (-1 if ctx.fed_stance == "hawkish" else 0)
    return bull if ctx.direction == "long" else -bull


def volatility_regime(atr_ratio: float, adr_used_pct: float) -> str:
    """Factor 5: Classify current XAU/USD regime."""
    if adr_used_pct >= 95.0 or atr_ratio >= 2.2:
        return "EXHAUSTED_NO_TRADE"
    if atr_ratio < 0.70:
        return "RANGE"
    if atr_ratio <= 1.35:
        return "PULLBACK"
    return "BREAKOUT"


def evaluate_seven_factors(ctx: GoldMarketContext) -> dict[str, Any]:
    """Run all 7 XAU/USD research filters and return tradeable verdict + reasons."""
    blocks: list[str] = []
    notes: list[str] = []

    # 1. Macro Intelligence
    m_score = macro_score(ctx)
    if m_score <= -2:
        blocks.append(f"macro_headwind(score={m_score})")
    else:
        notes.append(f"macro_ok(score={m_score})")

    # 2. Liquidity Behaviour
    if not ctx.liquidity_sweep:
        blocks.append("no_liquidity_sweep_confirmation")

    # 3. Session Specialist (avoid thin Asian chop for breakout/trend entries)
    sess = ctx.session.upper()
    if sess not in SESSIONS:
        blocks.append(f"unknown_session({ctx.session})")
    elif sess == "ASIAN" and ctx.atr_ratio < 0.85:
        blocks.append("asian_low_vol_chop")

    # 4. Economic Event Impact (hard blackout +/- 30 min around CPI/NFP/PCE/FOMC)
    ev = ctx.event_name.upper().strip()
    if ev in HIGH_IMPACT_EVENTS and abs(ctx.mins_to_high_event) <= 30:
        blocks.append(f"event_blackout({ev},{ctx.mins_to_high_event}m)")

    # 5. Volatility Strategist
    regime = volatility_regime(ctx.atr_ratio, ctx.adr_used_pct)
    if regime == "EXHAUSTED_NO_TRADE":
        blocks.append(f"volatility_exhausted(atr={ctx.atr_ratio:.2f},adr={ctx.adr_used_pct:.0f}%)")

    # 6. Gold-DXY Correlation Analyst (classic inverse corr <= -0.35; warn/block on broken regime)
    if ctx.xau_dxy_corr > 0.25 and m_score < 1:
        blocks.append(f"broken_gold_dxy_corr({ctx.xau_dxy_corr:.2f})")

    # 7. Rule-Based No-Trade Guard
    allow = len(blocks) == 0
    return {
        "allow_trade": allow,
        "regime": regime,
        "macro_score": m_score,
        "blocks": blocks,
        "notes": notes,
    }


def evaluate_desk_promotion(card: dict[str, Any]) -> dict[str, Any]:
    """Independent 4-role Quant Desk gate: Analyst -> Builder -> Verifier -> Head of Desk.

    Promotes a strategy through HOLD_OUT -> INCUBATION -> LIBRARY only when out-of-sample
    hold-out metrics, trade sample size, drawdown, and verifier conformance all pass.
    """
    reasons: list[str] = []
    stage = str(card.get("stage", "HOLD_OUT")).upper()
    if stage not in STAGES:
        return {"approved": False, "next_stage": "HOLD_OUT", "reasons": ["invalid_stage"]}

    # Analyst gate: clear thesis + explicit no-trade filter
    if not card.get("rationale") or not card.get("no_trade_rules"):
        reasons.append("analyst:missing_rationale_or_no_trade_rules")

    # Builder gate: minimum walk-forward sample size & realistic costs included
    trades = int(card.get("oos_trades", 0))
    if trades < 60:
        reasons.append(f"builder:insufficient_oos_trades({trades}<60)")
    if not card.get("spread_and_slippage_modeled", False):
        reasons.append("builder:missing_costs_model")

    # Verifier gate: out-of-sample profit factor, drawdown cap, and zero lookahead
    pf = float(card.get("oos_profit_factor", 0.0))
    dd = float(card.get("max_drawdown_pct", 100.0))
    if pf < 1.35:
        reasons.append(f"verifier:oos_pf_below_1.35({pf:.2f})")
    if dd > 12.0:
        reasons.append(f"verifier:drawdown_above_12pct({dd:.1f}%)")
    if not card.get("verifier_conforms", False):
        reasons.append("verifier:reverification_pending")

    # Head-of-Desk gate: live paper incubation days required before LIBRARY
    inc_days = int(card.get("incubation_days", 0))
    if stage == "INCUBATION" and inc_days < 14:
        reasons.append(f"head_of_desk:incubation_under_14d({inc_days}d)")

    approved = len(reasons) == 0
    if not approved:
        return {"approved": False, "next_stage": stage, "reasons": reasons}
    next_stage = "INCUBATION" if stage == "HOLD_OUT" else "LIBRARY"
    return {"approved": True, "next_stage": next_stage, "reasons": []}
