"""A519: the wild-gold cut v1.9 ships with = the A517 Q1 rule's pick for the latest quarter (chosen on all earlier
trades, as in the walk-forward test). Prints every quarter's pick so the history is visible.
Usage (from 07-trading): python3 research/v19_cut.py /tmp/oanda_m1.parquet [out_dir]"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation"))
import brain_findings as BF  # noqa: E402
import live_gates as L  # noqa: E402
import loss_audit_v17 as LA  # noqa: E402
import meta_brain as MB  # noqa: E402
import new_families as N  # noqa: E402
import quant_ml_final as QF  # noqa: E402
import stack_hours_v17 as S  # noqa: E402


def picks(t):
    w = np.isin(t.name.values, QF.WILD); vr = t.vol_ratio.values; r = t.r_stress.values; out = {}
    qs_all = list(pd.date_range(MB.FIRST_TEST, t.t_in.max() + pd.DateOffset(months=3), freq="QS-JAN"))
    for qs in qs_all:
        tr = np.flatnonzero(t.t_out.values < np.datetime64(qs - MB.EMBARGO))
        best, bv = None, -1e18
        for cut in (1.25, 1.5, 1.75, 2.0, None):
            k = ~(w[tr] & (vr[tr] > cut)) if cut else np.ones(len(tr), bool)
            v = float((r[tr] * t.w.values[tr])[k].sum())
            if v > bv + 1e-9:
                best, bv = cut, v
        out[str(qs.date())] = best
    return out


def main(path, out_dir=None):
    out = Path(out_dir) if out_dir else HERE.parent / "reports"; out.mkdir(parents=True, exist_ok=True)
    m = L.load(path); gs, ge = L.gates(m, events_csv=S.events_file(m), extended=True); closed = N.closed_mask(m, gs, ge)
    a17 = LA.v17_account(m, closed); t17 = a17.drop(columns=["skip", "lot", "usd"]); v18 = t17[t17.name != "EMT M5"].reset_index(drop=True)
    v18 = v18.assign(side=np.where(v18.side.astype(str).str.lower().isin(["buy", "1", "1.0"]), 1, -1))[MB.COLS]
    t = BF.features(m, v18); p = picks(t); last = list(p.items())[-1]
    print("PICKS", p, flush=True); print("SHIP_CUT", last, flush=True)
    vr = t.vol_ratio.values; w = np.isin(t.name.values, QF.WILD)
    print("SHARE_SKIPPED_AT_CUT", {str(c): round(float((w & (vr > c)).sum() / max(w.sum(), 1)), 3) for c in (1.25, 1.5, 1.75, 2.0)}, flush=True)
    (out / "v19-cut-2026-12-22.json").write_text(json.dumps(dict(picks=p, ship=last), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None))
