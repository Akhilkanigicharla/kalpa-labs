"""A553 daily loop: builds a 7-setup plan, scores yesterday's plan and logs the judge's proposal, from local files only."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import quant_daily as Q  # noqa: E402


def hours_csv(tmp, start, n=24 * 420, seed=1):
    rng = np.random.default_rng(seed); idx = pd.date_range(start, periods=n, freq="1h")
    c = 2000 + np.cumsum(rng.normal(0, 2, n))
    df = pd.DataFrame(dict(Open=c, High=c + 1.5, Low=c - 1.5, Close=c, Volume=1), index=idx); f = tmp / "gc.csv"; df.to_csv(f)
    return f


def macro_csv(tmp):
    d = pd.DataFrame(dict(date=pd.date_range("2025-01-01", periods=500, freq="B"), dxy=np.linspace(120, 118, 500), ry=np.linspace(2.0, 1.8, 500)))
    f = tmp / "macro.csv"; d.to_csv(f, index=False); return f


def test_plan_replan_and_judge(tmp_path):
    rc = hours_csv(tmp_path, "2025-01-01"); mc = macro_csv(tmp_path)
    brain = tmp_path / "brain.json"; brain.write_text(json.dumps({"verdict": {"winners": []}}))
    out = tmp_path / "out"
    args = ["--recent", str(rc), "--macro", str(mc), "--brain", str(brain), "--out", str(out)]
    assert Q.main(args) == 0
    rep = json.loads((out / "latest.json").read_text())
    assert 1 <= len(rep["setups"]) <= Q.N_SETUPS and [s["rank"] for s in rep["setups"]] == list(range(1, len(rep["setups"]) + 1))
    assert all(0 <= s["p_reach_24h"] <= 1 and 0 <= s["p_side_24h"] <= 1 for s in rep["setups"])
    assert rep["judge"]["proposal"] == "keep v1.9 on the demo" and rep["macro"]["gold_reading"] == "tailwind"
    assert rep["yesterday"] is None and (out / f"{rep['made_at_utc'][:10]}.md").exists()
    # a day later: yesterday's plan is scored against the new prices
    rc2 = hours_csv(tmp_path, "2025-01-01", n=24 * 421)
    Q.main(["--recent", str(rc2), "--macro", str(mc), "--brain", str(brain), "--out", str(out)])
    rep2 = json.loads((out / "latest.json").read_text())
    y = rep2["yesterday"]
    assert y["n"] == len(rep["setups"]) and all(s["status"] in ("reached", "cancelled", "not reached") for s in y["setups"])
    assert rep2["scorecard"]["plans_scored"] == 1
    assert len((out / "proposals.csv").read_text().splitlines()) == 2


def test_wild_gold_blocks_two_setups():
    reg = dict(kind="wild", d1_volatility_vs_100d=1.8, h4_trend_strength=0.2, h4_ema50_side=1, wild_gold_skip_on=True)
    idx = pd.date_range("2025-01-01", periods=24 * 200, freq="1h"); c = 2000 + np.cumsum(np.random.default_rng(2).normal(0, 2, len(idx)))
    h = pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=idx)
    rows = Q.plan(h, reg, dict(p_up=0.5), {"available": False})
    assert all(r["setup"] not in Q.WILD_SETUPS for r in rows if r["score"] > 0)


def test_events_include_payrolls():
    ev = Q.events_ahead(pd.Timestamp("2026-02-05 12:00"), None, hours=48)     # first Friday: 6 Feb 2026 08:30 New York = 13:30 UTC
    assert any(e["name"].startswith("US jobs") and e["time_utc"].startswith("2026-02-06 13:30") for e in ev)


def test_no_breakout_level_already_passed():
    idx = pd.date_range("2025-01-01", periods=24 * 200, freq="1h"); c = 2000 + np.cumsum(np.random.default_rng(5).normal(0, 2, len(idx)))
    h = pd.DataFrame(dict(open=c, high=c + 1, low=c - 1, close=c), index=idx); px = h.close.iloc[-1]
    reg = dict(kind="range", d1_volatility_vs_100d=1.0, h4_trend_strength=0.0, h4_ema50_side=1, wild_gold_skip_on=False)
    for r in Q.plan(h, reg, dict(p_up=0.5), {"available": False}):
        if not r["setup"].startswith("Pullback"):
            assert (r["trigger"] - px) * r["side"] > 0

