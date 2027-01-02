"""A657: writes the half-hour bot's limits for 2027, then runs its own code over the last prices and sets every answer of its brain beside Python's: stop distance, chance and expected result of both sides, and the decision.
Usage: half_check.py LOG_OF_TEN_A_DAY ASKED FX_DIR M1_VOL.parquet MACRO.csv WORK_DIR. The brain has learned from these days, so nothing here is a result: it only shows that the bot and the test do the same. Research only: no server, no orders."""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE.parents[1] / "research"
sys.path[:0] = [str(R.parent), str(R), str(R / "validation")]
import all_asks as A  # noqa: E402
import fb_core as C  # noqa: E402
import fb_run as B  # noqa: E402
import gq_inputs as GI  # noqa: E402
import high_win as H  # noqa: E402
import high_win_papers as P  # noqa: E402
import ten_a_day as T  # noqa: E402

say, BOT = A.say, HERE.parent / "kalpa_half"; LAST, DAYS = 2400, 620


def cuts(m, log):
    """The limits the test printed for 2027 (ten_a_day.py), and the slow average's own history since 2009."""
    L = np.log(m.close.groupby(m.index.normalize()).last()); e = L.ewm(alpha=.06, adjust=False).mean().diff().dropna(); z = {int(a): [float(q) for q in b.split(",")] for a, b in re.findall(r"CUTS FOR 2027 \| (\d+) asked \|[^\[]*\[([^\]]+)\]", Path(log).read_text())}; row = lambda k: ", ".join(f"{v[k]:.6f}" for v in z.values())  # noqa: E731
    (BOT / "HalfCuts.mqh").write_text(f"""// HalfCuts.mqh - the limits of the half-hour brain for 2027. Written by ea/mql_check/half_check.py from the test's own output. Do not edit by hand.
const int    HF_ASKED[] = {{{", ".join(map(str, z))}}};
const double HF_CUT[]   = {{{row(0)}}};      // least chance to end above zero
const double HF_LOW[]   = {{{row(1)}}};      // expected result from which the lot is 1x
const double HF_HIGH[]  = {{{row(2)}}};      // and 1.5x
#define HF_TREND_MEAN {e.mean():.10g}
#define HF_TREND_SD   {e.std():.10g}
"""); say("LIMITS", [z, e.mean(), e.std()]); return z


def trees(text):
    """The model file read back in Python, tree by tree."""
    tab = {n: np.array([float(v) for v in re.search(rf"HF_{n}\[\] = \{{(.*?)\}};", text, re.S)[1].replace("\n", "").split(",") if v.strip()]) for n in ("NODE0", "LEAF0", "FEAT", "THR", "LEFT", "RIGHT", "MISS", "LEAF")}; n = int(re.search(r"HF_NTREES (\d+)", text)[1]); names = re.findall(r'"([^"]+)"', re.search(r"HF_NAMES\[\] = \{(.*?)\};", text, re.S)[1]); I = {k: v.astype(np.int64) for k, v in tab.items() if k not in ("THR", "LEAF")}

    def score(x):
        out = np.zeros((len(x), 10)); r = np.arange(len(x))
        for t in range(10 * n):
            n0 = I["NODE0"][t]; node = np.full(len(x), -1 if I["NODE0"][t + 1] == n0 else 0)
            while (node >= 0).any():
                k = np.flatnonzero(node >= 0); q = n0 + node[k]; v = x[r[k], I["FEAT"][q]]; na = ~np.isfinite(v); kind, dl = I["MISS"][q] // 2, I["MISS"][q] % 2 == 1; v0 = np.where(na, 0.0, v); left = np.where(na & (kind == 2), dl, np.where((kind == 1) & (np.abs(v0) <= 1e-35), dl, v0 <= tab["THR"][q])); node[k] = np.where(left, I["LEFT"][q], I["RIGHT"][q])
            out[:, t // n] += tab["LEAF"][I["LEAF0"][t] - node - 1]
        return np.column_stack([(1 / (1 + np.exp(-out[:, :5]))).mean(1), out[:, 5:].mean(1)])
    return names, score


def files(m, fx, macro, out):
    """What the bot reads besides gold: the other markets, and the slow numbers by the hour they were public."""
    t = C.secs(m.index).astype(float); sp = np.full(len(m), .20); np.column_stack([t, m.open.values, m.high.values, m.low.values, m.close.values, sp, m.vol.values]).astype("<f8").tofile(out / "m1.bin"); g = pd.date_range(m.index[0].normalize(), m.index[-1], freq="h"); mac, cot, nw = GI.ffill_at(GI.macro_frame(macro), g), GI.ffill_at(GI.cot_frame(A.V / "cot-gold-managed-money-2006-2026.csv"), g), GI.ffill_at(GI.news_frame(A.V / "gold-news-tone-gdelt-2017-2026.csv"), g)
    pd.DataFrame({0: mac.mac_vix_lvl.values, 1: mac.mac_vix_chg5.values, 2: mac.mac_us10_chg5.values, 3: mac.mac_ry_lvl.values, 4: mac.mac_ry_chg5.values, 5: cot.cot_net.values, 6: cot.cot_chg4.values, 7: nw.fn_tone.values}, index=g).to_csv(out / "slow.csv", header=False, date_format="%Y.%m.%d %H:%M", na_rep="nan", float_format="%.10g"); (out / "gate.csv").write_text("")
    for n in ("EURUSD", "USDJPY", "XAGUSD"): s = B.fx(fx, n); np.column_stack([C.secs(s.index).astype(float), s.values]).astype("<f8").tofile(out / f"{n}.bin")


def main(log, asked, fx, price, macro, work):
    out = Path(work); out.mkdir(parents=True, exist_ok=True); m = B.prices(price); cut, lo, hi = cuts(m, log)[int(asked)]; i = H.moments(m, np.zeros(len(m), bool))[-LAST:]; t = m.index[i]; n = len(i); h1 = C.hourly(m); dist = T.stops(h1, t)
    q = pd.DataFrame(dict(t_in=np.r_[t, t], end=np.r_[t, t], side=np.r_[np.ones(n), -np.ones(n)].astype(int), net=0.0)); B.own = lambda *_: np.full((2 * n, 4), np.nan); F = pd.concat([C.inputs(m, h1, q.t_in, q.side.values, np.r_[dist, dist], A.ctx_for(q, fx, macro)).reset_index(drop=True), P.turned(P.features(m, i, macro), n)], axis=1); names, score = trees((BOT / "HalfModel.mqh").read_text()); v = score(F[names].values.astype(float))
    s = m[m.index >= m.index[-1] - pd.Timedelta(days=DAYS)]; files(s, fx, macro, out); subprocess.run([sys.executable, str(HERE / "to_cpp.py"), str(BOT / "KalpaHalf.mq5"), str(out / "half.cpp"), "", f"InpAsked={asked}", "InpLogInputs=true"], check=True); subprocess.run(["g++", "-O2", "-std=c++17", "-w", f"-I{HERE}", "-o", str(out / "half"), str(out / "half.cpp")], check=True)
    r = subprocess.run([str(out / "half"), str(out / "m1.bin"), str(out / "gate.csv"), str(out / "half.csv"), "9777", str(out)], capture_output=True, text=True, env={**os.environ, "KALPA_LOG": str(out / "half.log"), "KALPA_FROM": str(int(t[0].timestamp()))}); say("BOT", r.stdout.replace("\n", " | ") + f"exit {r.returncode}"); g = {}
    for ln in (out / "half.log").read_text().splitlines():
        z = re.search(r"SEEN;half hour [\d:]+;(\d+);stop ([\d.]+);buy ([\d.-]+) ([\d.-]+);sell ([\d.-]+) ([\d.-]+);(.+)$", ln)
        if z: g[int(z[1])] = [*map(float, z.groups()[1:6]), z[7]]
    at = {int(u): j for j, u in enumerate(C.secs(t))}; rows = [(at[int(z[1])] + (n if z[2] == "-1" else 0), np.array([float(v) for v in z[3].rstrip(",").split(",")])) for z in (re.match(r".*INPUTS;(\d+);(-?1);(.+)$", ln) for ln in (out / "half.log").read_text().splitlines()) if z and int(z[1]) in at]; a, c = F[names].values.astype(float)[[j for j, _ in rows]], np.array([v for _, v in rows]); w = np.abs(a - c) / np.maximum(1e-3, np.nanstd(a, 0)); w = np.where(np.isfinite(a) & np.isfinite(c), w, np.where(np.isfinite(a) == np.isfinite(c), 0, 9.0)); say("INPUTS THAT DIFFER by more than a hundredth of their usual spread: share of the rows, largest gap in spreads", {names[j]: [round(float((w[:, j] > .01).mean()), 4), round(float(w[:, j].max()), 3)] for j in range(len(names)) if (w[:, j] > .01).any()})
    k = [j for j, u in enumerate(C.secs(t)) if int(u) in g]; G = [g[int(C.secs(t)[j])] for j in k]; b = np.array([z[:5] for z in G]); p = np.column_stack([dist[k], v[k], v[np.array(k) + n]]); gap = np.abs(b - p); say("HALF HOURS SEEN BY BOTH", f"{len(k)} of {n}"); say("LARGEST AND MIDDLE GAP: stop in dollars, chance and result of a buy, chance and result of a sell", [gap.max(0).round(6).tolist(), np.median(gap, 0).round(7).tolist()])
    up = np.where(v[:n, 1] > 0, v[:n, 0], -1.0), np.where(v[n:, 1] > 0, v[n:, 0], -1.0); best = np.maximum(*up); e = np.where(up[0] >= up[1], v[:n, 1], v[n:, 1]); want = [("BUY" if up[0][j] >= up[1][j] else "SELL") + (" 0.5x" if e[j] < lo else " 1.0x" if e[j] < hi else " 1.5x") if best[j] >= cut and best[j] > -1 else "no trade" for j in k]; say("SAME DECISION", f"{sum(a == z[5] for a, z in zip(want, G))} of {len(k)}, trades wanted by Python {sum(a != 'no trade' for a in want)}, by the bot {sum(z[5] != 'no trade' for z in G)}")
    x = pd.read_csv(out / "half.csv", names=["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "usd", "how", "note", "lot"]); d = pd.to_datetime(x.t_in, unit="s").dt.normalize(); say("THE BOT'S TRADES (a check, not a result)", dict(closed=len(x), losers_not_closed_by_the_stop=int(((x.usd <= 0) & (x.how != "stop")).sum()), most_in_a_day=int(d.value_counts().max()) if len(x) else 0, lots={str(a): int(c) for a, c in x.lot.round(2).value_counts().sort_index().items()}))


if __name__ == "__main__":
    main(*sys.argv[1:])
