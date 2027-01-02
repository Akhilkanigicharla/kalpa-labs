"""A670: the stored answers of the two slow models (rows 3 and 10) laid on trades made anew with the bots' own first stop step. Same part and same entry minute = same trade; a trade the models never saw gets no answer.
Usage: fourteen_again.py OLD_PREP NEW_PREP TABICL.npz MODEL.csv OUT. The models themselves were trained on the older results, and the log says so. Simulated. Research only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def lay(a, b):
    """For every new trade, its row among the old ones, or -1."""
    k = [pd.MultiIndex.from_arrays([x["name"], pd.DatetimeIndex(x.t_in)]) for x in (a, b)]; assert k[0].is_unique; return k[0].get_indexer(k[1])


def main(old, new, tab, mod, out):
    a, b = (pd.read_parquet(Path(p) / "base.parquet") for p in (old, new)); j = lay(a, b); hit = j >= 0; Path(out).mkdir(parents=True, exist_ok=True)
    p = np.load(tab)["p"]; q = np.full(len(b), np.nan); q[hit] = p[j[hit]]; np.savez(Path(out) / "tabicl.npz", p=q)
    M = pd.read_csv(mod); at = pd.Series(np.flatnonzero(hit), index=j[hit]); M = M[M.j.isin(at.index)].copy(); M["j"] = at[M.j.values].values; M.to_csv(Path(out) / "model.csv", index=False)
    same = (a.net.values[j[hit]] - b.net.values[hit]); print("AGAIN | trades before, now, in both, with another result, R before and now on those in both", len(a), len(b), int(hit.sum()), int((np.abs(same) > 1e-9).sum()), round(float(a.net.values[j[hit]].sum()), 1), round(float(b.net.values[hit].sum()), 1), flush=True)
    assert len(a) != len(b) or np.abs(same).max() > 1e-9, "the trades didn't change: not made anew"


if __name__ == "__main__": main(*sys.argv[1:])
