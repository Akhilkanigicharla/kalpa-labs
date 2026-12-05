"""A410: brain v5. (1) what gold does after a big news move; (2) hedge-fund positioning (CFTC managed money) on the
benchmark trades; (3) one learned brain with technical + driver + fund + news inputs.

Rules: research/validation/brain-v5-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/brain_v5.py /tmp/mq/5m /tmp/gold_m1_stitched_srv.parquet /tmp/ctx
Research only, not investment advice."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_v3 as V  # noqa: E402
import brain_v4 as B  # noqa: E402
import forecast_brain as F  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
from winner_anatomy import utc_to_srv  # noqa: E402

OUT = HERE.parent / "reports" / "brain-v5-2026-12-05.json"
COT = HERE / "validation" / "cot-gold-managed-money-2006-2026.csv"
MIN_MOVE, WAIT, HOLD = 1.0, "125min", "24h"
FUND = ["mm_net", "mm_chg4", "mm_pct3y"]; NEWS = ["news_days", "news_move"]


def news_moves(m5: pd.DataFrame) -> pd.DataFrame:
    """One row per release: kind, server time, ATR(14) of H1 before it, the move from 5 minutes before to 120 minutes after
    (in ATR), and the move over the following 24 hours (in ATR). Rows without prices within 15 minutes are dropped."""
    ev = pd.read_csv(L.EVENTS); t = utc_to_srv(pd.DatetimeIndex(pd.to_datetime(ev.event_utc, utc=True).dt.tz_localize(None)))
    h = m5.resample("1h").agg(N.AGG).dropna(); pc = h.close.shift(1)
    atr = pd.concat([h.high - h.low, (h.high - pc).abs(), (h.low - pc).abs()], axis=1).max(axis=1).rolling(14).mean(); atr.index = atr.index + pd.Timedelta("1h")
    idx = m5.index.values; c = m5.close.values
    def close_at(when):                                             # close of the 5-minute bar that ends at `when`
        k = np.searchsorted(idx, (when - pd.Timedelta("5min")).values, "right") - 1
        ok = (k >= 0) & ((when - pd.Timedelta("5min")).values - idx[np.maximum(k, 0)] <= np.timedelta64(15, "m"))
        return np.where(ok, c[np.maximum(k, 0)], np.nan)
    pre = close_at(t - pd.Timedelta("5min")); post = close_at(t + pd.Timedelta("120min"))
    kx = np.searchsorted(idx, (t + pd.Timedelta("120min") + pd.Timedelta(HOLD)).values)          # first price 24 hours later (Monday's open after a Friday release)
    later = np.where(kx < len(idx), m5.open.values[np.minimum(kx, len(idx) - 1)], np.nan)
    a = atr.reindex(t - pd.Timedelta("5min"), method="ffill").values
    d = pd.DataFrame(dict(kind=ev.event_type.values, t=t, atr=a, move=(post - pre) / a, after=(later - post) / a))
    return d.dropna(subset=["atr", "move"]).sort_values("t").reset_index(drop=True)


def news_table(d: pd.DataFrame) -> dict:
    out = {}
    for kind, g in list(d.groupby("kind")) + [("all", d)]:
        big = g[(g.move.abs() >= MIN_MOVE) & g.after.notna()]; f = g[g.after.notna() & (g.move != 0)]
        out[kind] = dict(releases=int(len(g)), median_move_atr=round(float(g.move.abs().median()), 2), big_share=round(float((g.move.abs() >= MIN_MOVE).mean()), 3),
                         same_way_24h=round(float((np.sign(f.after) == np.sign(f.move)).mean()), 3), big_moves=int(len(big)),
                         big_same_way_24h=round(float((np.sign(big.after) == np.sign(big.move)).mean()), 3) if len(big) else None)
    return out


def news_signals(m5, d: pd.DataFrame, fade: bool) -> pd.DataFrame:
    g = d[d.move.abs() >= MIN_MOVE]; start = pd.DatetimeIndex(g.t) + pd.Timedelta(WAIT); side = np.sign(g.move.values).astype(int) * (-1 if fade else 1)
    return N._sig(N._at(m5, start), side, N._at(m5, start + pd.Timedelta(HOLD)), stop_dist=2.0 * g.atr.values)


def funds() -> pd.DataFrame:
    """Weekly managed-money table indexed by the day each report may first be used (Tuesday's report + 4 days)."""
    d = pd.read_csv(COT); t = pd.to_datetime(d.report_date_as_yyyy_mm_dd); net = (d.m_money_positions_long_all - d.m_money_positions_short_all) / d.open_interest_all
    x = pd.DataFrame(dict(mm_net=net.values, mm_chg4=(net - net.shift(4)).values, mm_pct3y=net.rolling(156, min_periods=52).rank(pct=True).values), index=(t + pd.Timedelta("4D")).values)
    return x.sort_index()


def fund_rule(u: pd.DataFrame, g: pd.DataFrame) -> np.ndarray:
    """Buy kept when funds added to their net long over the last 4 reports; sell kept when they cut it."""
    return np.where(u.side.values > 0, g.mm_chg4.values > 0, g.mm_chg4.values < 0)


def news_inputs(d: pd.DataFrame, t_in) -> pd.DataFrame:
    """Days since the last release whose 120-minute move is already complete, and that move (signed, in ATR)."""
    done = (pd.DatetimeIndex(d.t) + pd.Timedelta("120min")).values; T = pd.DatetimeIndex(t_in).values; k = np.searchsorted(done, T, "right") - 1; kk = np.maximum(k, 0)
    days = (T - done[kk]) / np.timedelta64(1, "D")
    return pd.DataFrame(dict(news_days=np.where(k >= 0, days, np.nan), news_move=np.where(k >= 0, d.move.values[kk], np.nan)))


def main(folder5, m1_path, ctx):
    m5 = F.load5(folder5); gs, ge = L.gates(m5, extended=True); closed5 = N.closed_mask(m5, gs, ge); weeks = (m5.index[-1] - m5.index[0]).days / 7
    d = news_moves(m5); res = dict(news=news_table(d), news_rules={}); lists = {}; print("news", res["news"], flush=True)
    for name, fade in (("drift", False), ("fade", True)):
        sig = news_signals(m5, d, fade); t = N.trades(m5, closed5, sig, N.SPREAD); s = N.stats(t, weeks); s["r_stress"] = N.stats(N.trades(m5, closed5, sig, N.STRESS), weeks)["r"]
        s["pass"] = N.passes(s); g = d[d.move.abs() >= MIN_MOVE]; kind = pd.Series(g.kind.values, index=m5.index[np.minimum(N._at(m5, pd.DatetimeIndex(g.t) + pd.Timedelta(WAIT)), len(m5) - 1)])
        t["kind"] = kind[~kind.index.duplicated()].reindex(t.t_in).values; s["by_kind"] = {k: [int(len(x)), round(float(x.r.mean()), 3)] for k, x in t.groupby("kind")}
        s["held_over_weekend"] = [int((t.t_out - t.t_in > pd.Timedelta("36h")).sum()), round(float(t.r[t.t_out - t.t_in > pd.Timedelta("36h")].mean()), 3)]
        res["news_rules"][name] = s; lists[name] = t; print(name, s, flush=True)
    m = L.load(m1_path); g1, g2 = L.gates(m, extended=True); closed = N.closed_mask(m, g1, g2); u = V.universe(m, closed)
    fd = B.at_entry(funds(), u.t_in); has = ~fd.mm_chg4.isna().values; keep_f = fund_rule(u, fd); res["fund_rule"] = B.halves(u, keep_f, has); print("funds", res["fund_rule"], flush=True)
    X = pd.concat([V.inputs(m, u), B.at_entry(B.drivers(ctx), u.t_in)[B.DRIVERS], fd[FUND], news_inputs(d, u.t_in)[NEWS]], axis=1)
    scored, keep = V.walk_forward(u, X); _, ks = V.walk_forward(u, X, shuffle=True); res["learned"] = V.skill(u, scored, keep, ks); res["learned"]["inputs"] = int(X.shape[1])
    rec = scored & (u.t_in.values >= np.datetime64(N.RECENT)); res["learned"]["last_two_years"] = dict(all=round(float(u.r.values[rec].mean()), 3), kept=round(float(u.r.values[rec & keep].mean()), 3))
    print("learned", res["learned"], flush=True)
    if res["fund_rule"]["skill"]:
        res["e8_fund_rule_0.50%"] = V.e8(u[keep_f | ~has], 0.50); print("E8 funds", res["e8_fund_rule_0.50%"])
    if res["learned"]["skill"]:
        res["e8_learned_0.50%"] = V.e8(u[~scored | keep], 0.50); res["summary_learned"] = V.summary(u[~scored | keep]); print("E8 learned", res["e8_learned_0.50%"], res["summary_learned"])
    for name, s in res["news_rules"].items():
        if s["pass"]:                                               # Part 4: the passer joins the benchmark
            t = lists[name]; add = pd.DataFrame(dict(strategy=2, t_in=t.t_in.values, t_out=t.t_out.values, side=np.where(t.side == "buy", 1, -1), entry=t.entry.values, stop=t.stop.values,
                                                     usd_001=t.usd_001.values, r=t.r.values))
            big = pd.concat([u, add]).sort_values("t_in").reset_index(drop=True); be = V.e8(u, 0.50); ge8 = V.e8(big, 0.50)
            res["part4"] = dict(rule=name, benchmark=V.summary(u), enlarged=V.summary(big), e8_benchmark=be, e8_enlarged=ge8, more_money=S.more_money(V.summary(u), V.summary(big), be, ge8))
            t.assign(r=t.r.round(3)).to_csv(HERE / "validation" / f"brain-v5-news-{name}-trades-2009-2026.csv", index=False); print("part4", res["part4"], flush=True)
    res["anything_passed"] = bool(any(s["pass"] for s in res["news_rules"].values()) or res["fund_rule"]["skill"] or res["learned"]["skill"])
    print("anything passed:", res["anything_passed"]); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
