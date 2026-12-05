"""A423: every brain member on the last trading week in the data, open trades included (marked at the last price).

The research lists drop a trade whose exit lies after the data (new_families._run skips it); here such a trade is kept and
closed on paper at the open of the last minute, flagged "open". No new rule, no tuning: the A419/A420 rules as they are.
Usage (from 07-trading): python3 research/last_week.py /tmp/gold_m1_stitched_srv.parquet /tmp/mq/5m 2026-11-30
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
import brain_v5 as W  # noqa: E402
import brain_v7 as B7  # noqa: E402
import e8_account as E  # noqa: E402
import forecast_brain as F  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402
import scalp_trend as S  # noqa: E402
import brain_v6 as G  # noqa: E402
import trend_session as T  # noqa: E402

OUT = HERE.parent / "reports" / "last-week-2026-12-06.json"
CSV = HERE / "validation" / "last-week-trades-2026-12-06.csv"
_orig = N._run


def _keep_open(o, h, l, closed, ei, side, stop_px, stop_dist, tgt_px, tgt_r, xi, spread, min_risk):
    return _orig(o, h, l, closed, ei, side, stop_px, stop_dist, tgt_px, tgt_r, np.minimum(xi, len(o) - 1), spread, min_risk)


def members(m1, folder5) -> pd.DataFrame:
    N._run = _keep_open
    try:
        m = L.load(m1); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); times, state = S.h4_state(m); u = V.universe(m, closed)
        p = [B7.as_list(u[u.strategy == 0].assign(side=lambda x: np.where(x.side > 0, "buy", "sell")), "12h buy", 1.0),
             B7.as_list(u[u.strategy == 1].assign(side=lambda x: np.where(x.side > 0, "buy", "sell")), "Donchian H4", 1.0)]
        for name, tf, w in (("Donchian H1 (H4 trend, Asia/London)", "1h", 0.5), ("Donchian M30 (H4 trend, Asia/London)", "30min", 0.35)):
            p.append(B7.as_list(N.trades(m, closed, T.in_session(m, S.with_trend(m, N.donchian(m, tf), times, state)), N.SPREAD), name, w))
        for name, tf, w in (("X 15min entry, H4 exit", "15min", 0.25), ("X 5min entry, H4 exit", "5min", 0.125)):
            p.append(B7.as_list(N.trades(m, closed, T.in_session(m, B7.entry_exit(m, tf, times, state)), N.SPREAD), name, w))
        m5 = F.load5(folder5); g5 = L.gates(m5, extended=True)
        p.append(B7.as_list(N.trades(m5, N.closed_mask(m5, *g5), W.news_signals(m5, W.news_moves(m5), False), N.SPREAD), "News drift", 1.0))
        t = pd.concat(p).sort_values("t_in").reset_index(drop=True); last = m.index[-1]
        t["status"] = np.where(t.t_out >= last - pd.Timedelta(minutes=1), "open", "closed"); t["session"] = G.session(t.t_in)
        sess = t.strategy.isin(["12h buy", "Donchian H4", "News drift"])
        t["in_session_brain"] = (sess & ((t.strategy == "News drift") == (t.session == "New York"))) | (t.strategy == "12h buy")
        t.loc[(t.strategy == "Donchian H4") & (t.session == "New York"), "in_session_brain"] = False
        return t, last
    finally:
        N._run = _orig


def money(t: pd.DataFrame, size: float, risk: float) -> list:
    """Dollars on a fresh account (EA sizing, one lot cap per size), trade by trade, no day limits."""
    return [round(E.lots(size, abs(r.entry - r.stop), risk * r.w) * float(r.usd_001), 2) for r in t.itertuples()]


def main(m1, folder5, week_start):
    t, last = members(m1, folder5); ws = pd.Timestamp(week_start)
    wk = t[(t.t_out >= ws) | (t.status == "open")].copy(); wk = wk[wk.t_in >= ws - pd.Timedelta(days=14)]
    allb = wk.copy(); sess = wk[wk.in_session_brain].copy()
    allb["usd_demo_alltf_10k"] = money(allb, 10_000.0, 0.80); sess["usd_e8_10k"] = money(sess, 10_000.0, 0.30)
    res = dict(data_ends=str(last), week_start=week_start,
               session_brain=dict(trades=int(len(sess)), r=round(float(sess.r.sum()), 3), usd_e8_10k_030=round(float(sess.usd_e8_10k.sum()), 2)),
               all_timeframes=dict(trades=int(len(allb)), weighted_r=round(float((allb.r * allb.w).sum()), 3), usd_demo_10k_080=round(float(allb.usd_demo_alltf_10k.sum()), 2),
                                   by_member={k: [int(len(g)), round(float((g.r * g.w).sum()), 3)] for k, g in allb.groupby("strategy")}))
    allb.assign(side=np.where(allb.side > 0, "buy", "sell"), r=allb.r.round(3)).to_csv(CSV, index=False); OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1)); return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
