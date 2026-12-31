"""A593 (Akhil, 25 Dec 2026: "add everything in this final brain", "use orderflow and fvp order block and everything a quant can
think of", "Install all"): trains and tests the final gold brain. Plan written before any result: research/final-brain-2026-12-25.md.
  inputs OUT PRICES.parquet FX_DIR MACRO.csv    trades + exits + the EA's own inputs
  test   OUT                                    walk-forward 2017-2026, account replay beside the demo's setup
  export OUT                                    last fit on everything -> CFinalBrainModel.mqh, checked against LightGBM
Research only: no server, no orders. Simulated, not investment advice."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "validation")); sys.path.insert(0, str(HERE.parent))
import fb_core as C  # noqa: E402
import fb_export as X  # noqa: E402
import gq_inputs as G  # noqa: E402
import gq_judge as J  # noqa: E402
import gq_models as MD  # noqa: E402
import gq_sim as Q  # noqa: E402

V = HERE / "validation"; EXTRA = {"VWAP fail M5": "vwap-breakout-fail", "EMT M5": "exhaustion-mean", "Friend SMC M15": "friend-smc-f1"}   # built, off until now
SETUPS = G.SETUPS + list(EXTRA); W_EXTRA = 0.125; WIDE = (.5, .05, 1.5, .5, 3.0, 1.5, 5.0, .5)     # wider steps; the first step is his: breakeven + costs at +0.5R
GB = dict(MD.GB, n_estimators=250, num_leaves=11, min_child_samples=150, colsample_bytree=0.4); SEED = 0
TIERS = [(1 / 3, 0.5), (2 / 3, 1.0), (0.95, 1.5), (0.99, 2.0), (1.01, 3.0)]                         # share of past scores below -> lot size

# preset Demo_v28_active10_10K.set (28 Dec 2026); its three new H1 setups (Fresh long, QM long and short) have no trade list here
W28 = {"Donchian H1": 1.0, "Donchian M30": 0.75, "Pullback M15": 0.75, "Pullback M5": 0.5, "VWAP fail M5": 0.5, "EMT M5": 0.5, "Friend SMC M15": 0.5}


def say(tag, x):
    print(tag, json.dumps(x, default=str), flush=True)


def prices(path):
    from winner_anatomy import utc_to_srv
    d = pd.read_parquet(path); m = pd.DataFrame({c: d[c].values.astype(float) for c in ("open", "high", "low", "close", "vol")}, index=utc_to_srv(pd.DatetimeIndex(d.time_utc).tz_localize(None)))
    return m[~m.index.duplicated()].sort_index()


def fx(folder, name):
    from winner_anatomy import utc_to_srv
    d = pd.concat([pd.read_parquet(f) for f in sorted(Path(folder).glob(f"*{name}*.parquet"))]); s = pd.Series(d.close.values.astype(float), index=utc_to_srv(pd.DatetimeIndex(pd.to_datetime(d["time"], unit="s"))))
    return s[~s.index.duplicated()].sort_index()


def moves(s: pd.Series, ti, back):
    """Log move over the last `back` closed hours at each entry (the EA reads the same hourly closes from the broker)."""
    k = np.searchsorted(s.index.values, (pd.DatetimeIndex(ti) - pd.Timedelta(hours=1)).values, "right") - 1; v = np.log(s.values); out = np.full(len(k), np.nan); ok = k >= back
    out[ok] = v[k[ok]] - v[k[ok] - back]; age = pd.DatetimeIndex(ti).values - s.index.values[np.maximum(k, 0)]; out[age > np.timedelta64(4, "D")] = np.nan; return out * 100


def news_hours(ti):
    """Hours since and to the big US releases, from the very list the EA carries (CMlGate_model.mqh)."""
    from winner_anatomy import utc_to_srv
    b = (C.EXE / "CMlGate_model.mqh").read_text(); b = b[b.index("MLG_NEWS_UTC[]"):]; v = np.array([int(z) for z in b[b.index("{") + 1:b.index("}")].split(",")], np.int64)
    ev = np.sort(C.secs(utc_to_srv(pd.DatetimeIndex(v.astype("datetime64[s]"))))); t = C.secs(ti); k = np.searchsorted(ev, t, "right")
    since = np.where(k > 0, (t - ev[np.maximum(k - 1, 0)]) / 3600, 720); until = np.where(k < len(ev), (ev[np.minimum(k, len(ev) - 1)] - t) / 3600, 720); return np.minimum(since, 720), np.minimum(until, 720)


def own(t, end, r):
    """What the bot's own closed trades say at each entry: losses in the last 3, this setup's last result, averages of 20."""
    e = end.astype("datetime64[ns]"); o = np.argsort(e, kind="stable"); es, rs, ns = e[o], r[o], t.name.values[o]; ti = t.t_in.values.astype("datetime64[ns]"); out = np.zeros((len(t), 4))
    by = {n: np.flatnonzero(ns == n) for n in np.unique(ns)}
    for j in range(len(t)):
        a = np.searchsorted(es, ti[j], "left"); w = by[t.name.values[j]]; b = np.searchsorted(es[w], ti[j], "left")
        z, q = rs[max(0, a - 20):a], rs[w[max(0, b - 20):b]]
        out[j] = ((z[-3:] < 0).sum(), np.clip(q[-1], -1, 3) if len(q) else 0, q.mean() if len(q) else 0, z.mean() if len(z) else 0)
    return out


def make_inputs(out, price_file, fx_dir, macro_csv):
    out = Path(out); m = prices(price_file); say("PRICES", [m.index[0], m.index[-1], len(m)]); t = pd.read_parquet(out / "trades.parquet"); L = [t]
    for n, f in EXTRA.items():
        d = pd.read_csv(V / f"{f}-trades-2009-2026.csv", parse_dates=["t_in", "t_out"]); d["side"] = np.where(d.side == "buy", 1, -1); d["name"] = n; d["w"] = W_EXTRA; d["risk_px"] = (d.entry - d.stop).abs(); L.append(d)
    t = pd.concat(L)[["t_in", "t_out", "name", "side", "entry", "stop", "w", "risk_px"]]; t = t[(t.risk_px > 0) & (t.t_in >= "2010-01-01") & (t.t_out <= m.index[-1])].sort_values("t_in", kind="mergesort").reset_index(drop=True)
    o, h, l = (m[c].values for c in ("open", "high", "low")); sl = Q.slip_array(m.index); fr = np.zeros(len(m), bool); a = np.searchsorted(m.index.values, t.t_in.values); x = np.minimum(np.searchsorted(m.index.values, t.t_out.values), len(m) - 1); sims = {}
    a = np.minimum(a, len(m) - 1); s = t.side.values.astype(np.int64); ns = m.index.values.astype("datetime64[ns]")
    for k, p in (("A", Q.EXITS["A"]), ("W", WIDE)):
        r, e, pk, _, sf = Q.manage_all(o, h, l, sl, fr, a, x, s, t.entry.values, t.stop.values, np.array(p), Q.SPREAD, Q.BUF, False); sims[k] = dict(r=r, end=ns[e], peak=pk, safe=ns[sf])
    ti = pd.DatetimeIndex(t.t_in); ctx = np.full((len(t), C.CTX), np.nan); code = {n: i for i, n in enumerate(SETUPS)}; ctx[:, 0] = t.name.map(code)
    eu, jp, ag = (fx(fx_dir, n) for n in ("EURUSD", "USDJPY", "XAGUSD")); ctx[:, 1], ctx[:, 2], ctx[:, 3] = moves(eu, ti, 4), moves(eu, ti, 24), moves(jp, ti, 24); ctx[:, 4], ctx[:, 5] = moves(ag, ti, 4), moves(ag, ti, 24)
    mac, cot, nw = G.ffill_at(G.macro_frame(macro_csv), ti), G.ffill_at(G.cot_frame(V / "cot-gold-managed-money-2006-2026.csv"), ti), G.ffill_at(G.news_frame(V / "gold-news-tone-gdelt-2017-2026.csv"), ti)
    for i, v in ((6, mac.mac_vix_lvl), (7, mac.mac_vix_chg5), (8, mac.mac_us10_chg5), (9, mac.mac_ry_lvl), (10, mac.mac_ry_chg5), (11, cot.cot_net), (12, cot.cot_chg4), (13, nw.fn_tone)):
        ctx[:, i] = v.values
    ctx[:, 14], ctx[:, 15] = news_hours(ti); ctx[:, 16:20] = own(t, sims["A"]["end"], sims["A"]["r"])
    h1 = C.hourly(m); F = C.inputs(m, h1, ti, s, t.risk_px.values, ctx); ok = F.side.notna().values; say("TRADES", dict(all=len(t), with_inputs=int(ok.sum()), by_setup=t.name.value_counts().to_dict()))
    rng = np.random.default_rng(5); bad = 0                                                       # look-ahead test: prices from the entry minute on replaced by rubbish
    for j in rng.choice(np.flatnonzero(ok), 80, replace=False):
        z = m[(m.index >= ti[j] - pd.Timedelta(days=140)) & (m.index < ti[j] + pd.Timedelta(days=2))].copy(); q = z.index >= ti[j].floor("min"); z.loc[q] = z.loc[q].values * rng.uniform(.8, 1.2, (int(q.sum()), 5))
        y = C.inputs(z, C.hourly(z), ti[[j]], s[[j]], t.risk_px.values[[j]], ctx[[j]]); d = np.abs(np.nan_to_num(y.values[0], nan=-9) - np.nan_to_num(F.values[j], nan=-9)); bad += int((d > 1e-6 * (1 + np.abs(np.nan_to_num(F.values[j])))).sum())
    say("LOOKAHEAD_TEST 80 trades, inputs changed by later prices", bad); assert bad == 0
    say("FILLED", {c: round(float(F[c][ok].notna().mean()), 2) for c in F}); Y = np.column_stack([Q.net_r(sims[k]["r"], t.risk_px.values, s, t.t_in.values, sims[k]["end"]) for k in "AW"]); end = np.maximum(sims["A"]["end"], sims["W"]["end"])
    t.to_parquet(out / "fb_trades.parquet"); F.to_parquet(out / "fb_inputs.parquet"); np.savez_compressed(out / "fb_arrays.npz", Y=Y, end=end, ok=ok, **{f"{k}_{q}": sims[k][q] for k in "AW" for q in ("r", "end", "peak", "safe")})


def load(out):
    out = Path(out); z = np.load(out / "fb_arrays.npz"); return pd.read_parquet(out / "fb_trades.parquet"), pd.read_parquet(out / "fb_inputs.parquet"), z


def fit(F, y):
    import lightgbm as lgb
    return lgb.LGBMRegressor(random_state=SEED, **GB).fit(F, np.clip(y, *MD.CLIP))


def tier(best, ref, big):
    """Lot size from where the score sits among past out-of-sample scores. big: the best 5% get 2x, the best 1% get 3x."""
    cut = np.quantile(ref, [q for q, _ in TIERS[:-1]]); z = np.array([s for _, s in TIERS])[np.searchsorted(cut, best, "right")]; return (z if big else np.minimum(z, 1.5)), cut


def test(out):
    t, F, z = load(out); ok, Y, end = z["ok"], z["Y"], z["end"]; yr = pd.DatetimeIndex(t.t_in).year.values; n = len(t); P = np.full((n, 2), np.nan); Xv = F.values
    for y, tr, te in MD.folds(t.t_in.values, end, range(2015, 2027)):
        tr, te = tr[ok[tr]], te[ok[te]]
        for j in (0, 1):
            P[te, j] = fit(Xv[tr], Y[tr, j]).predict(Xv[te])
    best = P.max(axis=1); pick = np.where(P[:, 1] > P[:, 0], 1, 0); have = np.isfinite(best); size = {}; cuts = None
    for big in (False, True):
        s = np.ones(n)
        for y in range(2017, 2027):
            ref, te = best[have & (yr >= y - 2) & (yr < y)], have & (yr == y); s[te], cuts = tier(best[te], ref, big)
        size[big] = s
    core = ~t.name.isin(EXTRA).values; every = np.ones(n, bool); E = np.zeros((n, len(G.E10)))
    say("RANK_CORRELATION score vs result, his steps / wider", {f"{a}-{b}": [round(float(pd.Series(P[k, j]).corr(pd.Series(Y[k, j]), method="spearman")), 4) for j in (0, 1)] for a, b in ((2017, 2024), (2025, 2026)) for k in [have & (yr >= a) & (yr <= b)]})
    names = ["setup", "side", "hour", "wday", "vol", "stopw", "mom60", "mom240", "mom1440", "rngpos"]; E = F[names].values; _, ds = MD.demo_copy(E, np.column_stack([Y[:, 0]] * 4), t.t_in.values, end); one, zero = np.ones(n), np.zeros(n, int)
    books = {"Demo setup (v2.6b: his rule + lot sizer)": (core, zero, ds, False), "His rule alone, normal lots": (core, zero, one, True), "Final brain, lots 0.5x to 1.5x": (core, pick, size[False], True),
             "Final brain, lots up to 3x": (core, pick, size[True], True), "Final brain up to 3x + 3 extra setups": (every, pick, size[True], True), "Final brain 1.5x + 3 extra setups": (every, pick, size[False], True),
             "v2.7 as installed: up to 3x + 3 extra setups, his steps on every trade": (every, zero, size[True], True),
             "v2.8 weights, 10 a day, his steps on every trade": (every, zero, size[True], True),
             "v2.7 weights, 15 a day, his steps on every trade": (every, zero, size[True], True),
             "v2.8 weights, 15 a day (v2.9 on the demo), his steps on every trade": (every, zero, size[True], True)}   # A596
    res = {}; t28 = t.assign(w=t.name.map(W28).fillna(t.w))

    def run(q, pk, sz, km, double=True, v28=False, day15=False):
        Q.PER_SETUP, Q.SETUP_LOSSES = (4, 3) if v28 else (2, 2)
        Q.MAX_DAY = 15 if day15 else 10                                                 # A596: at most 15 a day
        ix = np.flatnonzero(q & (yr >= 2017)); g = lambda c: np.where(pk[ix] == 1, z[f"W_{c}"][ix], z[f"A_{c}"][ix])  # noqa: E731
        return Q.account((t28 if v28 else t).iloc[ix].reset_index(drop=True), g("r"), g("end"), g("safe"), sz[ix], km, double), g("peak")
    for nm, b in books.items():
        v28, d15 = nm.startswith("v2.8"), "15 a day" in nm; acc, pk = run(*b, v28=v28, day15=d15); one_cost, pk1 = run(*b, double=False, v28=v28, day15=d15); res[nm] = {k: J.row(*v, *s) for k, v, s in (("2017-2024 double costs", (acc, pk), J.SEL), ("2025-2026 double costs", (acc, pk), J.WEAK), ("2017-2024 normal costs", (one_cost, pk1), J.SEL), ("2025-2026 normal costs", (one_cost, pk1), J.WEAK))}
        d = acc[acc.why == ""]; res[nm]["busiest_day"] = int(d.groupby(d.t_in.dt.normalize()).size().max())
        for k, v in res[nm].items():
            say(f"ROW {nm} | {k}", v)
    grp = np.array([f"{a}{b}" for a, b in zip(t.name, yr)]); F3 = "Final brain, lots 0.5x to 1.5x"; beat = 0
    for sd in range(100):
        o = np.arange(n); rng = np.random.default_rng(sd)
        for g in np.unique(grp):
            w = np.flatnonzero((grp == g) & have); o[w] = rng.permutation(w)
        beat += res[F3]["2017-2024 double costs"]["profit"] > J.row(*run(core, pick[o], size[False][o], True), *J.SEL)["profit"]
    say("BEATS shuffled copies of itself, of 100", beat); last = best[have & (yr >= 2025)]; c = np.quantile(last, [q for q, _ in TIERS[:-1]])
    say("EXTRA_SETUPS average R after double costs, his steps", {k: [int((t.name == k).sum()), round(float(Y[(t.name == k).values & (yr >= 2017), 0].mean()), 3)] for k in EXTRA})
    (Path(out) / "fb_result.json").write_text(json.dumps(dict(rows=res, beats=beat, cuts=list(c), trees=GB, prices_to=str(t.t_in.max())), default=str, indent=1))


def export(out):
    t, F, z = load(out); ok, Y = z["ok"], z["Y"]; Xv = F.values; info = json.loads((Path(out) / "fb_result.json").read_text()); win = ok & (Y[:, 0] > 0)
    M = [fit(Xv[ok], Y[ok, 0]), fit(Xv[ok], Y[ok, 1]), fit(Xv[win], Y[win, 0])]; b = [q.booster_ for q in M]
    cuts = dict(zip(("FB_CUT1", "FB_CUT2", "FB_CUT3", "FB_CUT4"), info["cuts"])); X.MODEL.write_text("\n".join(X.lines(b, list(F.columns), SETUPS, cuts, f"trained on {int(ok.sum())} simulated trades, {t.t_in.min():%Y-%m-%d} to {t.t_in.max():%Y-%m-%d}")) + "\n")
    k = np.flatnonzero(ok)[-3000:]; gap = np.abs(X.score(Xv[k]) - np.column_stack([q.predict(Xv[k]) for q in M])).max(); say("EA READER vs LightGBM, largest gap on 3000 trades", float(gap)); assert gap < 1e-9
    say("TOP INPUTS his steps", [F.columns[i] for i in np.argsort(-b[0].feature_importance("gain"))[:25]]); np.savez_compressed(V / "fb-parity-rows.npz", X=Xv[k[-300:]], S=X.score(Xv[k[-300:]]))
    assert re.search(r"FB_NTREES 250", X.MODEL.read_text())


if __name__ == "__main__":
    {"inputs": make_inputs, "test": test, "export": export}[sys.argv[1]](*sys.argv[2:])
