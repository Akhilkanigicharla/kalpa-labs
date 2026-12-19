"""Reference checks for research/reel_options_quiz.py (reel 18 Dec 2026): Black-Scholes pinned to Hull's textbook
values, the reel card's IV-rank sum, and the shape of the gamma / hedge / crush answers. Synthetic data only; no network."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import reel_options_quiz as Q  # noqa: E402


def test_black_scholes_matches_hull():
    # Hull, Options Futures and Other Derivatives, example 15.6: S=42, K=40, r=10%, v=20%, T=0.5 -> call 4.76, put 0.81
    assert Q.bs(42, 40, 0.5, 0.20, r=0.10)["price"] == pytest.approx(4.76, abs=0.005)
    assert Q.bs(42, 40, 0.5, 0.20, r=0.10, kind="put")["price"] == pytest.approx(0.81, abs=0.005)
    # 100/100/1y/5%/20% call = 10.4506 (the standard textbook value)
    assert Q.bs(100, 100, 1.0, 0.20)["price"] == pytest.approx(10.4506, abs=1e-4)


def test_put_call_parity_and_greeks():
    c, p = Q.bs(100, 105, 0.25, 0.3), Q.bs(100, 105, 0.25, 0.3, kind="put")
    assert c["price"] - p["price"] == pytest.approx(100 - 105 * math.exp(-Q.R * 0.25), abs=1e-9)
    assert c["delta"] - p["delta"] == pytest.approx(1.0, abs=1e-12)
    h = 1e-4   # vega per vol point = finite difference of price
    assert c["vega"] == pytest.approx((Q.bs(100, 105, 0.25, 0.3 + h)["price"] - Q.bs(100, 105, 0.25, 0.3 - h)["price"]) / (2 * h) / 100, rel=1e-6)


def test_card_iv_rank():
    assert Q.iv_rank(45, 15, 55) == pytest.approx(0.75)


def test_gamma_grows_toward_expiry():
    g = Q.q2_gamma()
    assert list(g["gamma"].values()) == sorted(g["gamma"].values())
    assert g["ratio_7_vs_45"] == pytest.approx(math.sqrt(45 / 7), rel=0.02)


def test_delta_hedge_cuts_risk():
    h = Q.q3_delta_hedge(paths=4000)
    assert h["shares_per_contract"] == 40 and h["sd_cut_pct"] > 70


def test_iv_crush_seller_wins_flat_loses_big_move():
    c = Q.q4_iv_crush()
    assert c["card_vega_x_points"] == pytest.approx(4.0)
    assert c["seller_gain_by_move_pct"][0] > 0 > c["seller_gain_by_move_pct"][20]
