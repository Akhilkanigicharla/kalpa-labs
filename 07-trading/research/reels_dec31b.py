"""A640, second reading: what the 67 reels of 21 to 31 December 2026 showed beyond the first notes, tested on gold.
Rules, our own assumptions and the pass marks: research/reels-2026-12-31.md (written before any result).
Usage (from 07-trading): python3 research/reels_dec31b.py M1.parquet GVZ.csv OUT_DIR
Every rule runs twice: with the exits the reel shows ("reel's exits") and with Akhil's trailing steps ("his exits"). Research only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)]
import reels_dec31 as A  # noqa: E402
from learn import judge as J  # noqa: E402
from learn import market as K  # noqa: E402
from learn import sim  # noqa: E402

T, EARLIER, NEVER = pd.Timedelta, 42, np.datetime64("2100-01-01", "ns")


@sim.njit(cache=True)
def fixed(o, h, l, slip, a, x, s, entry, stop, target, spread, one):
    """Stop and target stay where they are. A minute that touches both counts as the stop. -> r before costs, exit index, kind (-1 left out)"""
    n = len(a); r = np.zeros(n); e = np.zeros(n, np.int64); k = np.full(n, -1, np.int64); busy = -1; last = len(o) - 1
    for j in range(n):
        if one and a[j] <= busy:
            continue
        sd = s[j]; ask = spread if sd < 0 else 0.0; end = min(x[j], last); i = a[j]; px = o[end] + ask; kind = 0
        while i < end:
            bad = l[i] <= stop[j] if sd > 0 else h[i] + ask >= stop[j]; good = h[i] >= target[j] if sd > 0 else l[i] + ask <= target[j]
            if bad:
                px = (min(stop[j], o[i]) - slip[i]) if sd > 0 else (max(stop[j], o[i] + ask) + slip[i]); kind = 1; break
            if good:
                px = target[j]; kind = 2; break
            i += 1
        r[j] = sd * (px - entry[j]) / abs(entry[j] - stop[j]); e[j] = i; k[j] = kind; busy = i
    return r, e, k


def table(m, rows):
    """rows: (minute the order goes in, side, stop price, target in R or a price, own exit time)"""
    t = pd.DataFrame(rows, columns=["a", "side", "stop", "tr", "tp", "out"]) if rows else pd.DataFrame(columns=["a", "side", "stop", "tr", "tp", "out"]); t = t[t.a < len(m.idx) - 1].sort_values("a", kind="mergesort").reset_index(drop=True)
    a = t.a.values.astype(np.int64); s = t.side.values.astype(np.int64); e = m.o[a] + np.where(s > 0, sim.SPREAD, 0.0); risk = s * (e - t.stop.values.astype(float)); ok = risk > 1.5 * sim.SPREAD
    gain = np.where(np.isfinite(t.tr.values.astype(float)), t.tr.values.astype(float) * risk, s * (t.tp.values.astype(float) - e)); ok &= gain > 0; x = np.maximum(A.at(m, t.out.values), a + 1)
    return pd.DataFrame(dict(a=a, side=s, risk=risk, gain=gain, x=np.minimum(x, len(m.idx) - 1)))[ok].reset_index(drop=True)


def play(m, t, exits, double=True, one=True):
    if exits == "his exits" or not len(t):                                     # the bot leaves out a stop that is too wide for its smallest lot; the reel's own version keeps it
        return A.play(m, t[sim.fits_min_lot(t.risk.values)].reset_index(drop=True) if len(t) else t, one=one, double=double)
    a, s = t.a.values.astype(np.int64), t.side.values.astype(np.int64); e = m.o[a] + np.where(s > 0, sim.SPREAD, 0.0); r, z, k = fixed(m.o, m.h, m.l, m.slip, a, t.x.values.astype(np.int64), s, e, e - s * t.risk.values, e + s * t.gain.values, sim.SPREAD, one)
    t = t.assign(t_in=m.idx[a], t_out=m.idx[z], r0=r, kind=k); t = t[t.kind >= 0].reset_index(drop=True); return t.assign(r=sim.net_r(t.r0.values, t.risk.values, t.side.values, t.t_in, t.t_out, double))


# ---- the rules ----
def channel(m, days_back, sl_atr):
    """Reel 67 (Michael Schouten): break of the highest high or lowest low of the last 1 to 5 closed days, stop 1.5 to 4 ATR, target 2R."""
    d = m.bars("D1"); hi, lo = d.high.rolling(days_back).max().shift(), d.low.rolling(days_back).min().shift(); atr = d.atr.shift(); day = m.memo("day_code", lambda: np.searchsorted(d.index.values, m.idx.normalize().values)); H, L, V = hi.values[day], lo.values[day], atr.values[day]
    up, dn = m.h > H, m.l < L; first = np.r_[True, day[1:] != day[:-1]]; rows = []
    for flag, side in ((up, 1), (dn, -1)):
        k = np.flatnonzero(flag); k = k[np.r_[True, day[k][1:] != day[k][:-1]]] if len(k) else k               # the first touch of the day; order goes in at the next minute
        k = k[np.isfinite(V[k]) & (k < len(m.idx) - 2)]; rows += [(i + 1, side, m.o[i + 1] + (sim.SPREAD if side > 0 else 0) - side * sl_atr * V[i], 2.0, np.nan, NEVER) for i in k]
    assert first.any(); return rows


def orb(m, zone, clock, sweeps_too):
    """Reel 60 (PropLens) with the exits it draws: stop at the bottom of the 30-minute range, target the same distance up. Sweeps: same 1:1 (ours)."""
    rows = A.opening_range(m, zone, clock, 30, "4h", True, True, 5) + (A.sweeps(m, zone, clock, 30, "4h") if sweeps_too else []); return [(a, s, st, 1.0, np.nan, out) for a, s, st, out in rows]


def first_bar(m, zone, clock):
    """Reel 66 (Samir Varma): break of the first 15-minute bar, held for the rest of the day, no target; stop on the bar's other side (ours)."""
    return [(a, s, st, 1000.0, np.nan, out) for a, s, st, out in A.opening_range(m, zone, clock, 15, "2h", False, False, 1)]


def wall_turn(m, vol, period, to):
    """Reels 63 and 65 (ATrain Trades) as drawn: in at the volatility wall against the move, stop at the wall's far side, target the middle of
    the range or the opposite wall. Ours: the wall is 1 deviation of gold's implied volatility from the opening price, 0.2 deviations thick."""
    d = m.bars("D1"); day = m.memo("day_code", lambda: np.searchsorted(d.index.values, m.idx.normalize().values)); dates = d.index if period == "day" else d.index - pd.to_timedelta(d.index.weekday, unit="D"); key = pd.factorize(dates)[0][day]; st = np.flatnonzero(np.r_[True, key[1:] != key[:-1]])
    days = pd.DatetimeIndex(dates.unique()); v = A.gvz(vol, days).values.astype(float) / 100 * np.sqrt((1 if period == "day" else 5) / 252); en = np.r_[st[1:], len(key)]; rows = []
    for q in range(len(st)):
        em = m.o[st[q]] * v[q]
        if not np.isfinite(em):
            continue
        op = m.o[st[q]]; out = days[q] + (T(A.DAY_END) if period == "day" else T("4D") + T("22h"))
        for side in (1, -1):
            wall = op - side * em; w = slice(st[q], en[q]); k = np.flatnonzero(m.l[w] <= wall) if side > 0 else np.flatnonzero(m.h[w] >= wall)
            if len(k) and st[q] + k[0] < len(m.idx) - 2:
                rows.append((st[q] + k[0] + 1, side, wall - side * 0.2 * em, np.nan, op if to == "middle" else op + side * em, out))
    return rows


def equal_time(m):
    """Reel 49 (The Candle Analytics) as a repeating rule: a swing of 5 to 15 days, a pullback of the same number of days (one more or less) to
    55 to 68% of it, the last two daily lows within 0.15 ATR of each other. Stop 0.5 ATR past the low, target the swing's end. Mirror for sells."""
    d = m.bars("D1"); h, l, atr, nx = d.high.values, d.low.values, d.atr.values, d.next.values; rows = []
    for i in range(40, len(d) - 1):
        for side in (1, -1):
            up, dn = (h, l) if side > 0 else (-l, -h)                      # work on a mirrored chart for sells
            if abs(dn[i] - dn[i - 1]) > 0.15 * atr[i]:
                continue
            for n in range(5, 16):
                hit = False
                for b in (n - 1, n, n + 1):
                    p = i - b; q = p - n
                    if q < 0 or up[p] < up[q:i + 1].max() or dn[q] > dn[q:p + 1].min():
                        continue
                    back = (up[p] - min(dn[i], dn[i - 1])) / (up[p] - dn[q])
                    if 0.55 <= back <= 0.68:
                        hit = True; break
                if hit:
                    rows.append((nx[i], side, side * (min(dn[i], dn[i - 1]) - 0.5 * atr[i]), np.nan, side * up[p], NEVER)); break
    return rows


def rules(m, vol):
    R = {}
    for c in range(1, 6):
        for s in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
            R[f"C1 break of the last {c} day{'s' * (c > 1)}, stop {s} ATR, target 2R"] = table(m, channel(m, c, s))
    for nm, z in A.OPENS.items():
        R[f"C2 {nm}: 30-minute range, target 1:1"] = table(m, orb(m, *z, False)); R[f"C2 {nm}: the same plus both sweeps"] = table(m, orb(m, *z, True)); R[f"C3 {nm}: first 15-minute bar, no target"] = table(m, first_bar(m, *z))
    for p in ("day", "week"):
        for to in ("middle", "opposite wall"):
            R[f"C4 turn at the volatility wall of the {p}, target {to}"] = table(m, wall_turn(m, vol, p, to))
    R["C5 equal-time pullback to 61.8% with twin lows"] = table(m, equal_time(m)); return R


def leak(m1, vol, whole, cuts=8, seed=21):
    rng = np.random.default_rng(seed); bad = n = 0
    for c in rng.integers(len(m1) // 3, len(m1) - 5000, cuts):
        lo = max(0, c - 700_000); z = K.Market(m1.iloc[lo:c]); warm, last = m1.index[lo] + T("200D"), m1.index[c - 1] - T("4D")
        for k, t in rules(z, vol).items():
            def pick(q, idx):
                w = idx[q.a.values]; return {(str(x), int(s), round(float(r), 1)) for x, s, r in zip(w, q.side, q.risk) if warm < x < last}
            u, v = pick(t, z.idx), pick(whole[k], m1.index); n += len(v)
            if len(u ^ v) > 0.02 * max(1, len(v)): bad += 1; print("LEAK?", k, len(u ^ v), "of", len(v), list(u ^ v)[:3], flush=True)
    return n, bad


def copies(m, t, exits, runs=100, seed=5):
    rng = np.random.default_rng(seed); day = pd.DatetimeIndex(t.t_in).normalize(); mi = (pd.DatetimeIndex(t.t_in) - day).values; yr = day.year.values; d = pd.DatetimeIndex(np.unique(m.idx.values.astype("datetime64[D]"))); by = {y: d[d.year == y].values for y in np.unique(yr)}; hold = t.x.values - t.a.values; out = []
    for _ in range(runs):
        w = np.array([by[y][rng.integers(len(by[y]))] for y in yr]) + mi; a = A.at(m, w); ok = a < len(m.idx) - 1
        out.append(play(m, pd.DataFrame(dict(a=a, side=t.side.values, risk=t.risk.values, gain=t.gain.values, x=np.minimum(a + hold, len(m.idx) - 1)))[ok], exits, one=False).r.mean())
    return np.array(out)


def main(argv):
    m1 = K.load_parquet(argv[0]); m = K.Market(m1); print("PRICES", m.idx[0], m.idx[-1], len(m.idx), flush=True); R = rules(m, argv[1]); n, bad = leak(m1, argv[1], R); print("LEAK_TEST signals compared", n, "rules that changed", bad, flush=True); M, U = J.MARKS["learn"], J.MARKS["unseen"]; tests = 2 * len(R); res = {"tests": tests, "leak_checked": n, "leak_bad": bad, "rules": {}}
    for k, t in R.items():
        for ex in ("reel's exits", "his exits"):
            f = play(m, t, ex); v = J.numbers(f, J.LEARN); why = []; one = play(m, t, ex, double=False)
            for flag, text in ((v["trades"] < M["trades"], "too few trades"), (v["net_r"] <= 0, "loses after costs"), (v["net_r"] > 0 and v["pf"] < M["pf"], "wins too small for its losses"), (v["good_years"] < M["good_years"], "too many losing years"), (v["t"] < M["t_read"], "could be luck")):
                if flag: why.append(text)
            if not why:
                q = J.part(f, J.LEARN); v["beats"] = int((copies(m, q, ex) < q.r.mean()).sum())
                if v["beats"] < M["beats"]: why.append("random entries do as well")
            row = dict(learn=v, normal_costs=J.numbers(one, J.LEARN)["net_r"], why="; ".join(why))
            if not why:
                q = J.part(f, J.UNSEEN); u, w = J.numbers(f, J.UNSEEN), J.numbers(f, J.WEAK); u["luck"] = J.luck(J.weekly(q, J.UNSEEN)); u["beats"] = int((copies(m, q, ex) < q.r.mean()).sum())
                row.update(unseen=u, weak=w, why="; ".join(x for flag, x in ((u["trades"] < U["trades"], "too few trades"), (u["net_r"] <= 0, "loses after costs"), (u["pf"] < U["pf"], "wins too small for its losses"), (u["good_years"] < U["good_years"], "too many losing years"), (u["drop_r"] > U["drop_r"], "losing stretch too deep"),
                                                                             (w["net_r"] < 0, "loses in 2025-2026"), (u["beats"] < U["beats"], "random entries do as well"), (u["luck"] > U["luck"] / (tests + EARLIER), "could be luck")) if flag)); row["passed"] = not row["why"]
            res["rules"][f"{k} | {ex}"] = row; print("RULE", k, "|", ex, json.dumps(row), flush=True)
    # The reel's own way: best of its 30 settings on 2018 to 5 March 2024, then one look at 6 March 2024 to 26 October 2026. Shown beside its claim, not a pass mark.
    pick = None
    for k in [q for q in R if q.startswith("C1")]:
        for ex in ("reel's exits", "his exits"):
            f = play(m, R[k], ex); a, b = f[(f.t_in >= "2018-01-01") & (f.t_in < "2024-03-06")], f[(f.t_in >= "2024-03-06") & (f.t_in < "2026-10-27")]; w = lambda q, s, e: pd.Series(q.r.values, index=pd.DatetimeIndex(q.t_out)).resample("D").sum().reindex(pd.date_range(s, e), fill_value=0.0)  # noqa: E731
            sh = lambda x: float(x.mean() / x.std() * np.sqrt(365)) if x.std() > 0 else 0.0  # noqa: E731
            row = (sh(w(a, "2018-01-01", "2024-03-05")), k, ex, len(a), round(a.r.sum(), 1), len(b), round(b.r.sum(), 1), round(sh(w(b, "2024-03-06", "2026-10-26")), 2))
            if ex == "reel's exits" and (pick is None or row[0] > pick[0]): pick = row
            print("REEL67", row, flush=True)
    print("REEL67_PICK (Sharpe, rule, exits, trades and R first part, trades, R and Sharpe sealed part)", pick, flush=True); res["reel67"] = pick; out = Path(argv[2]); out.mkdir(parents=True, exist_ok=True); (out / "reels-2026-12-31b.json").write_text(json.dumps(res, indent=1, default=str)); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
