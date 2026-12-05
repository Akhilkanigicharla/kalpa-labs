"""A410: brain v5 plumbing: the fund table's publication lag, the fund rule, news inputs that use finished moves only,
and the committed news-drift trade list."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research")); sys.path.insert(0, str(ROOT / "research" / "validation"))
import brain_v5 as W  # noqa: E402


def test_fund_table_is_usable_four_days_after_the_report_date():
    f = W.funds(); raw = pd.read_csv(W.COT)
    assert len(f) == len(raw) == 1069 and f.index[0] == pd.Timestamp("2006-06-17") and f.index[-1] == pd.Timestamp("2026-12-05")      # Tuesday report, usable Saturday
    net = (raw.m_money_positions_long_all - raw.m_money_positions_short_all) / raw.open_interest_all
    assert abs(f.mm_net.iloc[-1] - net.iloc[-1]) < 1e-12 and abs(f.mm_chg4.iloc[-1] - (net.iloc[-1] - net.iloc[-5])) < 1e-12 and 0 < f.mm_pct3y.iloc[-1] <= 1
    g = W.B.at_entry(f, [pd.Timestamp("2026-12-04 10:00"), pd.Timestamp("2026-12-05 00:30")])
    assert abs(g.mm_net[0] - net.iloc[-2]) < 1e-12 and abs(g.mm_net[1] - net.iloc[-1]) < 1e-12                                      # Friday still sees last week's report


def test_fund_rule_keeps_buys_when_funds_add_and_sells_when_they_cut():
    u = pd.DataFrame(dict(side=[1, 1, -1, -1])); g = pd.DataFrame(dict(mm_chg4=[0.02, -0.02, -0.02, 0.02]))
    assert W.fund_rule(u, g).tolist() == [True, False, True, False]


def test_news_inputs_use_only_moves_that_are_complete():
    d = pd.DataFrame(dict(t=pd.to_datetime(["2026-03-06 15:30", "2026-03-11 14:30"]), move=[2.0, -1.5]))
    x = W.news_inputs(d, pd.to_datetime(["2026-03-06 17:00", "2026-03-06 17:30", "2026-03-11 16:29", "2026-03-12 16:30"]))
    assert np.isnan(x.news_move[0]) and x.news_move[1] == 2.0 and x.news_days[1] == 0.0 and x.news_move[2] == 2.0 and x.news_move[3] == -1.5 and x.news_days[3] == 1.0


def test_news_signals_follow_or_fade_big_moves_only():
    idx = pd.date_range("2026-03-02", periods=12 * 24 * 10, freq="5min"); m5 = pd.DataFrame(dict(open=1.0, high=1.0, low=1.0, close=1.0), index=idx)
    d = pd.DataFrame(dict(kind=["cpi", "fomc", "nfp"], t=pd.to_datetime(["2026-03-03 15:30", "2026-03-04 21:00", "2026-03-06 15:30"]), atr=[5.0, 6.0, 7.0], move=[1.4, -0.9, -2.0]))
    a = W.news_signals(m5, d, fade=False); f = W.news_signals(m5, d, fade=True)
    assert a.side.tolist() == [1, -1] and f.side.tolist() == [-1, 1] and a.stop_dist.tolist() == [10.0, 14.0]
    assert m5.index[a.ei[0]] == pd.Timestamp("2026-03-03 17:35") and m5.index[a.xi[0]] == pd.Timestamp("2026-03-04 17:35") and W.MIN_MOVE == 1.0


def test_committed_drift_list_matches_the_report():
    t = pd.read_csv(ROOT / "research" / "validation" / "brain-v5-news-drift-trades-2009-2026.csv", parse_dates=["t_in", "t_out"])
    assert len(t) == 334 and abs(t.r.mean() - 0.129) < 0.002 and set(t.kind) == {"cpi", "fomc", "nfp"}
    assert abs(t.r[t.kind == "fomc"].mean() - 0.468) < 0.003 and t.r[t.t_in >= "2018-01-01"].mean() < 0.03
