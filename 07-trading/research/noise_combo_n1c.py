"""A368 follow-up N1c: risk-neutral reweighting of bot trades by the 24-hour noise state. Rules in
research/validation/noise-combo-test-2026-12-04.md. Usage: python3 research/noise_combo_n1c.py M1.parquet wa21.pkl"""
import json, pickle, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import noise_combo as N, scalp14 as S
from winner_anatomy import srv_to_utc

m1 = S.load_m1(sys.argv[1])
b = pickle.loads(Path(sys.argv[2]).read_bytes()); b = b[0] if isinstance(b, tuple) else b
b = b.assign(t_in_u=srv_to_utc(b.t_in), t_out_u=srv_to_utc(b.t_out))
b = b[(b.t_in_u >= m1.index[0] + pd.Timedelta("20D")) & (b.t_out_u <= m1.index[-1])].reset_index(drop=True)
days, st = N.state_lookup(m1); b["state"] = N.state_at(days, st, b.t_in_u)
agree = (b.state != 0) & (b.state == b.side); oppose = (b.state != 0) & (b.state != b.side)
w = b.w * np.where(agree, 1.5, np.where(oppose, 0.5, 1.0)); b["w_c"] = w * b.w.sum() / w.sum()
base, c = N.bot_metrics(b), N.bot_metrics(b, "w_c")
c["scale"] = round(float(b.w.sum() / w.sum()), 4)
for h, lo, hi in (("2009_2017", None, N.SPLIT), ("2018_2026", N.SPLIT, None)):
    m = np.ones(len(b), bool)
    if lo is not None: m &= b.t_in_u >= lo
    if hi is not None: m &= b.t_in_u < hi
    c[f"avg_r_agree_{h}"] = round(float(b.r[agree & m].mean()), 4); c[f"avg_r_rest_{h}"] = round(float(b.r[~agree & m].mean()), 4)
c["pass"] = bool(c["sharpe_2009_2017"] > base["sharpe_2009_2017"] and c["sharpe_2018_2026"] > base["sharpe_2018_2026"]
                 and c["total_r_2009_2017"] > base["total_r_2009_2017"] and c["total_r_2018_2026"] > base["total_r_2018_2026"]
                 and c["worst_drop_r"] >= 1.10 * base["worst_drop_r"])
print("bot", base); print("N1c", c)
p = HERE.parent / "reports" / "noise-combo-2026-12-04.json"; r = json.loads(p.read_text()); r["N1c same total risk"] = c
p.write_text(json.dumps(r, indent=1, default=str))
