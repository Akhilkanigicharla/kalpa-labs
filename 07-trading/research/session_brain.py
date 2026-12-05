"""A419: the session brain: brain v3's entries in Asia and London only, the news drift in New York; E8 replay against brain v3.

Rules: research/validation/session-brain-2026-12-05.md section 0 (committed before results).
Usage (from 07-trading): python3 research/session_brain.py /tmp/mq/5m /tmp/gold_m1_stitched_srv.parquet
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
import brain_v6 as G  # noqa: E402
import brain_v7 as B7  # noqa: E402
import forecast_brain as F  # noqa: E402
import live_gates as L  # noqa: E402
import new_families as N  # noqa: E402

OUT = HERE.parent / "reports" / "session-brain-2026-12-05.json"
CSV = HERE / "validation" / "session-brain-trades-2009-2026.csv"
NEWS_WEIGHTS = {"news at full risk": 1.0, "news at half risk": 0.5}


def build(v3: pd.DataFrame, news: pd.DataFrame, news_w: float) -> pd.DataFrame:
    """v3 trades entered in Asia or London (weight 1) + news trades entered in New York (weight news_w)."""
    a = v3[G.session(v3.t_in) != "New York"].assign(w=1.0); n = news[G.session(news.t_in) == "New York"].assign(w=news_w)
    return pd.concat([a, n]).sort_values("t_in").reset_index(drop=True)


def main(folder5, m1_path):
    m = L.load(m1_path); gs, ge = L.gates(m, extended=True); closed = N.closed_mask(m, gs, ge); u = V.universe(m, closed)
    v3 = u.assign(strategy=np.where(u.strategy == 0, "12h buy", "Donchian H4"), w=1.0)
    m5 = F.load5(folder5); g5 = L.gates(m5, extended=True); t = N.trades(m5, N.closed_mask(m5, *g5), W.news_signals(m5, W.news_moves(m5), False), N.SPREAD); news = B7.as_list(t, "News drift", 1.0)
    res = dict(brains={"brain v3": B7.wsummary(v3)}, e8={"brain v3": {f"{r_:.2f}%": B7.e8w(v3, r_) for r_ in (0.50, 0.30)}}, more_money={}); print("brain v3", res["brains"]["brain v3"], res["e8"]["brain v3"], flush=True)
    for name, w in NEWS_WEIGHTS.items():
        b = build(v3, news, w); res["brains"][name] = dict(B7.wsummary(b), by_session={s: [int(len(x)), round(float(x.r.mean()), 3)] for s, x in b.groupby(G.session(b.t_in))})
        res["e8"][name] = {f"{r_:.2f}%": B7.e8w(b, r_) for r_ in (0.50, 0.30)}
        res["more_money"][name] = B7.more_money(res["brains"]["brain v3"], res["brains"][name], res["e8"]["brain v3"]["0.50%"], res["e8"][name]["0.50%"]); print(name, res["brains"][name], res["e8"][name], res["more_money"][name], flush=True)
        if w == 1.0:
            b.assign(side=np.where(b.side > 0, "buy", "sell"), r=b.r.round(3), session=G.session(b.t_in)).to_csv(CSV, index=False)
    res["winner"] = next((k for k, v in res["more_money"].items() if v), "brain v3"); print("winner:", res["winner"]); OUT.write_text(json.dumps(res, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
