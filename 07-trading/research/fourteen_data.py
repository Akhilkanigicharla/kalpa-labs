"""A646, the data side of the 14 rows: real gold trades from a public exchange, Kronos' daily forecasts, one real parity check, and the language model's reading.
Plan first: research/fourteen-2027-01-01.md. Usage: fourteen_data.py flow OUT | kronos M1_VOL.parquet OUT | parity OUT | model PREP_DIR OUT
Free public data only. Research only: no server, no orders."""
from __future__ import annotations

import concurrent.futures as cf
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE), str(HERE / "validation")]
ROOT = "https://data.binance.vision/data/"; say = lambda k, v: print("RESULT", k, json.dumps(v, default=str), flush=True)  # noqa: E731
KL = ["t", "open", "high", "low", "close", "vol", "t_end", "usd", "n", "buy", "buy_usd", "x"]


def fetch(u, tries=4):
    for i in range(tries):
        try: return urllib.request.urlopen(u, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(4 * (i + 1))
        except Exception: time.sleep(4 * (i + 1))
    return None


def table(raw, names=None):
    z = zipfile.ZipFile(io.BytesIO(raw)); d = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str); d = d[pd.to_numeric(d[1], errors="coerce").notna()] if names else d
    if names: d = d.iloc[:, :len(names)]; d.columns = names; return d.astype(float)
    d.columns = d.iloc[0]; return d.iloc[1:]


def flow(out):
    """Minute bars of tokenised gold with the volume bought by the aggressor, and the waiting orders where they are published."""
    from winner_anatomy import utc_to_srv
    out = Path(out); out.mkdir(parents=True, exist_ok=True); months = [f"{y}-{m:02d}" for y in range(2020, 2027) for m in range(1, 13)] + ["2027-01"]
    for name, base in (("paxg", "spot/monthly/klines/PAXGUSDT/1m/PAXGUSDT-1m-"), ("paxg_perp", "futures/um/monthly/klines/PAXGUSDT/1m/PAXGUSDT-1m-"), ("xau_perp", "futures/um/monthly/klines/XAUUSDT/1m/XAUUSDT-1m-")):
        ms = list(months)
        with cf.ThreadPoolExecutor(8) as p: raw = list(p.map(lambda s: fetch(ROOT + base + s + ".zip"), ms))
        days = [f"2026-12-{d:02d}" for d in range(1, 32)]; L = [table(r, KL) for r in raw if r]
        if raw[ms.index("2026-12")] is None:
            with cf.ThreadPoolExecutor(8) as p: L += [table(r, KL) for r in p.map(lambda s: fetch(ROOT + base.replace("monthly", "daily") + s + ".zip"), days) if r]
        if not L: say(f"FLOW {name}", "nothing published"); continue
        d = pd.concat(L); t = d.t.values; t = np.where(t > 1e14, t / 1000, t); d.index = utc_to_srv(pd.DatetimeIndex(pd.to_datetime(t, unit="ms"))); d = d[["close", "vol", "buy", "n"]][~d.index.duplicated()].sort_index(); d.to_parquet(out / f"{name}.parquet")
        y = d.groupby(d.index.year).agg(ounces=("vol", "sum"), trades=("n", "sum"), minutes=("vol", lambda v: int((v > 0).sum()))); say(f"FLOW {name}", dict(first=d.index[0], last=d.index[-1], bars=len(d), by_year={int(k): [round(r.ounces), int(r.trades), int(r.minutes)] for k, r in y.iterrows()}))
    dd = [x.strftime("%Y-%m-%d") for x in pd.date_range("2025-03-01", "2026-12-31")]
    for name in ("XAUUSDT", "PAXGUSDT"):
        with cf.ThreadPoolExecutor(12) as p: raw = [r for r in p.map(lambda s: fetch(f"{ROOT}futures/um/daily/bookDepth/{name}/{name}-bookDepth-{s}.zip", 2), dd) if r]
        if not raw: say(f"BOOK {name}", "nothing published"); continue
        L = []
        for r in raw:
            d = table(r); d["p"] = pd.to_numeric(d.percentage); d["v"] = pd.to_numeric(d.notional); d = d[d.p.abs() <= 1.0]; d["t"] = pd.to_datetime(d.timestamp); g = d.assign(b=np.where(d.p < 0, d.v, 0.0), a=np.where(d.p > 0, d.v, 0.0)).groupby("t")[["b", "a"]].max(); L.append(g.resample("15min").last().dropna())
        d = pd.concat(L).sort_index(); d.index = utc_to_srv(pd.DatetimeIndex(d.index)); d = d[~d.index.duplicated()]; d.to_parquet(out / f"book_{name}.parquet"); say(f"BOOK {name}", dict(first=d.index[0], last=d.index[-1], rows=len(d)))


def kronos(price, out, k=8, batch=64):
    """For each trading day: the share of 8 sampled next closes above the last close, from 400 daily bars that ended the day before."""
    import fb_run as B
    from research.kronos_brier import LOOKBACK, sampler
    from src import kronos_score as ks
    from src.kronos_paper import prepare
    m = B.prices(price); d = m.resample("1D").agg(dict(open="first", high="max", low="min", close="last", vol="sum")).dropna(); d = d[d.index.weekday < 5].rename(columns=dict(vol="volume")); df = prepare(d); pred = sampler(0); days = [i for i in range(LOOKBACK, len(df)) if df.index[i] >= pd.Timestamp("2011-01-01")]
    jobs = [i for i in days for _ in range(k)]; got = {i: [] for i in days}; t0 = time.time()
    for s in range(0, len(jobs), batch):
        if time.time() - t0 > 5.2 * 3600: say("KRONOS stopped for time at", str(df.index[jobs[s]])); break
        c = jobs[s:s + batch]; r = pred.predict_batch([df.iloc[i - LOOKBACK:i].reset_index(drop=True) for i in c], [pd.Series(df.index[i - LOOKBACK:i]) for i in c], [pd.Series([df.index[i]]) for i in c], pred_len=1, T=1.0, top_p=0.9, sample_count=1, verbose=False)
        for i, o in zip(c, r): got[i].append(float(o["close"].iloc[0]))
        if s % (batch * 40) == 0: print("kronos", s, "of", len(jobs), round(time.time() - t0), "s", flush=True)
    c = df.close.values; rows = [dict(date=df.index[i], p=ks.prob_up(np.array(v), c[i - 1]), move=float(np.log(np.mean(v) / c[i - 1])), up=float(c[i] > c[i - 1])) for i, v in got.items() if len(v) == k]; z = pd.DataFrame(rows); Path(out).mkdir(parents=True, exist_ok=True); z.to_csv(Path(out) / "kronos.csv", index=False)
    say("KRONOS", {n: dict(days=int(q.sum()), right=round(float(((z.p[q] > .5) == (z.up[q] > 0)).mean()), 3), gold_rose=round(float(z.up[q].mean()), 3)) for n, q in (("before its release", z.date < "2025-09-09"), ("after its release", z.date >= "2025-09-09"))})


def parity(out):
    """One real look: call minus put against share price minus strike, on the public option prices of the gold fund GLD; then the forward price that the options imply."""
    import yfinance as yf
    t = yf.Ticker("GLD"); s = float(t.history(period="5d").Close.iloc[-1]); rate = float(yf.Ticker("^IRX").history(period="5d").Close.iloc[-1]) / 100; rows = []; now = pd.Timestamp.now("UTC").tz_localize(None)
    for e in t.options:
        T = (pd.Timestamp(e) - now).days / 365
        if not .04 < T < .6: continue
        o = t.option_chain(e); q = o.calls.merge(o.puts, on="strike", suffixes=("_c", "_p")); q = q[(q.strike / s - 1).abs() < .05]; q = q[(q.bid_c > 0) & (q.ask_c > 0) & (q.bid_p > 0) & (q.ask_p > 0)]
        for r in q.itertuples():
            f = lambda c, p: (c - p) * np.exp(rate * T) + r.strike  # noqa: E731,B023
            rows.append((e, r.strike, f((r.bid_c + r.ask_c) / 2, (r.bid_p + r.ask_p) / 2) / s - np.exp(rate * T), (f(r.ask_c, r.bid_p) - f(r.bid_c, r.ask_p)) / 2 / s))
    z = pd.DataFrame(rows, columns=["expiry", "strike", "gap", "half_spread"]); Path(out).mkdir(parents=True, exist_ok=True); z.to_csv(Path(out) / "parity.csv", index=False)
    say("PARITY on GLD today", dict(price=s, rate=round(rate, 4), pairs=len(z), median_gap_pct=round(float(z.gap.median() * 100), 3) if len(z) else None, biggest_gap_pct=round(float(z.gap.abs().max() * 100), 3) if len(z) else None, gap_bigger_than_the_spread=int((z.gap.abs() > z.half_spread).sum()) if len(z) else None))


ASK = """You are a careful gold trader's second pair of eyes. Each line is one trade a rule wants to open now. Every number is seen from the trade's side: plus supports the trade, minus is against it. No date and no price is given.
Say how big each trade should be: 0.5 (doubtful), 1 (normal) or 1.5 (strong). Judge each line by itself and use all three sizes. Answer only with a JSON object such as {"1": 1, "2": 0.5}.
Columns: """


def model(prep, out):
    """A free open language model as the second pair of eyes. It gets numbers without date, price or result, 20 trades at a time."""
    q = pd.read_parquet(Path(prep) / "base.parquet"); F = pd.read_parquet(Path(prep) / "inputs.parquet"); cols = [c for c in ("ema_h4_dist", "ema_h1_dist", "ema_h4_stack", "mom_5day", "mom_20day", "z_h1", "er_10day", "vol_wild", "of_60", "of_240", "vp1_poc", "fvg_h1_net", "vw_5day", "lq_room", "usd_eur24", "xag_24", "real_chg", "cot_chg", "yesterday", "london_hour") if c in F]; out = Path(out); out.mkdir(parents=True, exist_ok=True)
    use = np.flatnonzero((q.w0 > 0).values & (pd.DatetimeIndex(q.t_in).year >= 2013)); use = np.random.default_rng(7).permutation(use); keys = [(k, u, m) for k, u, m in (("GEMINI_API_KEY", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-3.5-flash-lite"), ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"), ("GROQ_API_KEY", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-20b")) if os.environ.get(k)]; ans = {}; t0 = time.time(); dead = {}; who = {}
    for s in range(0, len(use), 20):
        if time.time() - t0 > 2.5 * 3600: break
        ix = use[s:s + 20]; text = ASK + ", ".join(["part", *cols]) + "\n" + "\n".join(f"{n + 1}: {q.name[j]}, " + ", ".join("?" if not np.isfinite(F[c][j]) else f"{F[c][j]:.2f}" for c in cols) for n, j in enumerate(ix))
        for k, u, m in keys:
            if dead.get(m, 0) >= 6: continue
            try:
                r = urllib.request.Request(u, data=json.dumps(dict(model=m, messages=[dict(role="user", content=text)], temperature=0, max_tokens=4000)).encode(), headers={"Authorization": f"Bearer {os.environ[k]}", "Content-Type": "application/json", "User-Agent": "research/1.0"}); a = json.loads(urllib.request.urlopen(r, timeout=120).read())["choices"][0]["message"]["content"]; z = json.loads(re.findall(r"\{[^{}]*\}", a, re.S)[-1]); ok = {int(ix[int(i) - 1]): float(v) for i, v in z.items() if str(i).isdigit() and 1 <= int(i) <= len(ix) and float(v) in (.5, 1.0, 1.5)}
                if len(ok) >= len(ix) // 2: ans |= ok; who[m] = who.get(m, 0) + len(ok); dead[m] = 0; break
            except Exception as x: dead[m] = dead.get(m, 0) + 1; print(m, type(x).__name__, getattr(x, "code", ""), flush=True); time.sleep(8)
        time.sleep(4)
    pd.DataFrame(dict(j=list(ans), size=list(ans.values()))).to_csv(out / "model.csv", index=False); say("MODEL", dict(asked=len(use), answered=len(ans), by=who, sizes=pd.Series(list(ans.values())).value_counts().to_dict() if ans else {}))


if __name__ == "__main__":
    dict(flow=flow, kronos=kronos, parity=parity, model=model)[sys.argv[1]](*sys.argv[2:])
