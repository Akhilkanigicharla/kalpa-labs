#!/usr/bin/env python3
"""Kalpa crypto PRACTICE bot (Akhil, 24 Dec 2026: "Start practice run").

PRACTICE ONLY. Pretend money. No exchange account, no API key, no order: this file has no trading code at all.
Once a day it reads free public Bitcoin and Ether daily prices, applies two published trend rules and keeps a
pretend ledger for each, with the same costs as the backtest (research/crypto/crypto_bt_core.py):
  breakout  = Donchian ensemble, 25% volatility target, long or cash (Zarattini, Pagani, Barbon 2025)
  momentum  = 28-day return positive, held 5 days, staggered (Han, Kang, Ryu)
Standard library only, so it needs about 20 MB for a few seconds. Run: practice_bot.py --dir /var/lib/kalpa-crypto

ONE CLOCK (Akhil, 25 Dec 2026: "Fix the time in all the brains"): everything here is UTC, the same as the backtest.
A crypto day is the exchange's daily candle, 00:00 to 24:00 UTC; the rules were tested on those candles, the bot reads
the same candles, the timer fires at 00:10 UTC and the files store UTC. India time (IST) appears only in the line a
person reads, worked out from UTC with a fixed +5:30 (India has no daylight saving), never from the machine's own zone.
"""
import argparse, csv, json, math, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

SYMBOLS = ("BTCUSDT", "ETHUSDT")
LOOKBACKS = (5, 10, 20, 30, 60, 90, 150, 250, 360)
COST, BAND, START_CASH, ANN = 0.0011, 0.20, 1000.0, 365
HOSTS = ("https://api.binance.com", "https://data-api.binance.vision")   # public market data, no key
RULES = {"breakout": "Breakout rule", "momentum": "Momentum rule"}
IST = timezone(timedelta(hours=5, minutes=30))


def ist(moment):
    """A UTC moment as India time for a person to read: '25 Dec, 5:40 AM IST'."""
    t = moment.astimezone(IST)
    return f"{t.day} {t:%b}, {t.hour % 12 or 12}:{t:%M} {'AM' if t.hour < 12 else 'PM'} IST"


def day_close(day):
    """The moment the UTC day `day` (YYYY-MM-DD) closes: the next midnight UTC, which is 5:30 AM in India."""
    return datetime.fromisoformat(day).replace(tzinfo=timezone.utc) + timedelta(days=1)


def donchian_fraction(closes):
    """Share of the nine breakout models that are long after the last close (same loop as the backtest)."""
    total = 0
    for n in LOOKBACKS:
        pos, stop = False, 0.0
        for t in range(n - 1, len(closes)):
            win = closes[t - n + 1:t + 1]
            hi, lo = max(win), min(win)
            mid = (hi + lo) / 2
            if not pos:
                if closes[t] >= hi:
                    pos, stop = True, mid
            else:
                stop = max(stop, mid)
                if closes[t] <= stop:
                    pos = False
        total += pos
    return total / len(LOOKBACKS)


def vol_weight(closes, target=0.25, window=90, cap=1.0):
    rets = [closes[i] / closes[i - 1] - 1 for i in range(len(closes) - window, len(closes))]
    mean = sum(rets) / window
    sd = math.sqrt(sum((r - mean) ** 2 for r in rets) / (window - 1))
    vol = sd * math.sqrt(ANN)
    return min(target / vol, cap) if vol > 0 else 0.0


def tsmom_fraction(closes, lookback=28, hold=5):
    last = len(closes) - 1
    return sum(closes[last - j] > closes[last - j - lookback] for j in range(hold)) / hold


def targets(closes_by_symbol):
    """rule -> symbol -> (signal, target weight). Half the money per coin, never borrowed."""
    out = {"breakout": {}, "momentum": {}}
    for s, c in closes_by_symbol.items():
        frac = donchian_fraction(c)
        out["breakout"][s] = (frac, 0.5 * frac * vol_weight(c))
        mom = tsmom_fraction(c)
        out["momentum"][s] = (mom, 0.5 * mom)
    return out


def new_ledger():
    return {"cash": START_CASH, "units": {s: 0.0 for s in SYMBOLS}, "last_sig": {s: 0.0 for s in SYMBOLS}, "fees": 0.0}


def equity(led, px):
    return led["cash"] + sum(led["units"][s] * px[s] for s in SYMBOLS)


def rebalance(led, tgt, px):
    """Same fill rules as the backtest: a signal change trades at once, a size-only drift trades past the 20% band.
    Returns the pretend fills as (symbol, side, quantity, price, value)."""
    fills, eq = [], equity(led, px)
    cur = {s: led["units"][s] * px[s] / eq for s in SYMBOLS}
    for s in sorted(SYMBOLS, key=lambda k: tgt[k][1] - cur[k]):          # sells first, then buys
        sig, w = tgt[s]
        changed = abs(sig - led["last_sig"][s]) > 1e-9
        off = abs(w - cur[s]) > BAND * max(w, 1e-9)
        if not (changed or (off and w > 0)) and not (w == 0 and led["units"][s] > 0):
            continue
        dv = w * eq - led["units"][s] * px[s]
        if abs(dv) >= 1.0:
            if dv > 0:
                dv = min(dv, max(led["cash"] / (1 + COST), 0.0))
                if dv < 1.0:
                    continue
                q = dv / px[s]
                led["units"][s] += q
                led["cash"] -= dv * (1 + COST)
                fills.append((s, "buy", q, px[s], dv))
            else:
                q = min(-dv / px[s], led["units"][s])
                led["units"][s] -= q
                led["cash"] += q * px[s] * (1 - COST)
                fills.append((s, "sell", q, px[s], q * px[s]))
            led["fees"] += abs(fills[-1][4]) * COST
        led["last_sig"][s] = sig
    return fills


def fetch_daily(symbol, now_ms=None, opener=urllib.request.urlopen):
    """(closed days as [(date, close)], latest price). Tries each public host in turn."""
    now_ms = now_ms or int(time.time() * 1000)
    err = None
    for host in HOSTS:
        url = f"{host}/api/v3/klines?" + urllib.parse.urlencode({"symbol": symbol, "interval": "1d", "limit": 1000})
        for wait in (0, 5, 20):
            time.sleep(wait)
            try:
                with opener(urllib.request.Request(url, headers={"User-Agent": "kalpa-practice"}), timeout=30) as r:
                    rows = json.load(r)
                closed = [(datetime.fromtimestamp(k[0] / 1000, timezone.utc).date().isoformat(), float(k[4]))
                          for k in rows if int(k[6]) < now_ms]
                if len(closed) < 400:
                    raise ValueError(f"only {len(closed)} closed days")
                return closed, float(rows[-1][4])
            except Exception as e:  # noqa: BLE001 - try the next wait or host
                err = e
    raise RuntimeError(f"no public price source answered for {symbol}: {err}")


def summary_line(day, state, px, recorded):
    parts = [f"Crypto practice (pretend money), recorded {ist(recorded)}. Prices up to {ist(day_close(day))}, when the crypto day closed."]
    for rule, label in RULES.items():
        led = state["ledgers"][rule]
        eq = equity(led, px)
        held = ", ".join(f"{s[:3]} {100 * led['units'][s] * px[s] / eq:.0f}%" for s in SYMBOLS)
        parts.append(f"{label}: ${eq:,.2f} ({100 * (eq / START_CASH - 1):+.1f}%), holds {held}.")
    parts.append(f"BTC ${px['BTCUSDT']:,.0f}, ETH ${px['ETHUSDT']:,.0f}. No real money, no orders.")
    return " ".join(parts)


def send_telegram(text, opener=urllib.request.urlopen):
    token, chat = os.environ.get("TG_TOKEN", ""), os.environ.get("TG_CHAT", "")
    if not (token and chat):
        return False
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    try:
        with opener(urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=data), timeout=20):
            return True
    except Exception:  # noqa: BLE001 - a missed message must never stop the ledger
        return False


def rewrite_status(folder):
    """Write status.txt again from what is already recorded. Reads no prices and changes no ledger."""
    state = json.load(open(os.path.join(folder, "state.json")))
    last = state.get("last")
    if not last:                                    # a state file written before "last" was kept: use the equity file
        row = list(csv.DictReader(open(os.path.join(folder, "equity.csv"))))[-1]
        last = {"time_utc": row["time_utc"], "day": row["signal_day"], "px": {"BTCUSDT": float(row["btc_price"]), "ETHUSDT": float(row["eth_price"])}}
    recorded = datetime.strptime(last["time_utc"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc)
    line = summary_line(last["day"], state, last["px"], recorded)
    open(os.path.join(folder, "status.txt"), "w").write(line + "\n")
    return line


def run(folder, fetch=fetch_daily, notify=send_telegram, force=False, now=None):
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "state.json")
    state = json.load(open(path)) if os.path.exists(path) else {"started": None, "last_day": None, "ledgers": {r: new_ledger() for r in RULES}}
    data = {s: fetch(s) for s in SYMBOLS}
    day = min(d[0][-1][0] for d in data.values())                       # last fully closed day both coins have
    if state["last_day"] == day and not force:
        print(f"already recorded {day}; nothing to do")
        return state
    px = {s: data[s][1] for s in SYMBOLS}
    tg = targets({s: [c for d, c in data[s][0] if d <= day] for s in SYMBOLS})
    now = now or datetime.now(timezone.utc)
    stamp = now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    new_file = not os.path.exists(os.path.join(folder, "trades.csv"))
    with open(os.path.join(folder, "trades.csv"), "a", newline="") as tf, open(os.path.join(folder, "equity.csv"), "a", newline="") as ef:
        tw, ew = csv.writer(tf), csv.writer(ef)
        if new_file:
            tw.writerow(["time_utc", "signal_day", "rule", "symbol", "side", "quantity", "price", "value_usd", "pretend"])
            ew.writerow(["time_utc", "signal_day", "rule", "equity_usd", "cash_usd", "btc_weight", "eth_weight", "btc_price", "eth_price"])
        for rule in RULES:
            led = state["ledgers"][rule]
            for s, side, q, p, v in rebalance(led, tg[rule], px):
                tw.writerow([stamp, day, rule, s, side, f"{q:.8f}", f"{p:.2f}", f"{v:.2f}", "yes"])
            eq = equity(led, px)
            ew.writerow([stamp, day, rule, f"{eq:.2f}", f"{led['cash']:.2f}"] + [f"{led['units'][s] * px[s] / eq:.4f}" for s in SYMBOLS] + [f"{px[s]:.2f}" for s in SYMBOLS])
    state["started"], state["last_day"] = state["started"] or stamp, day
    state["last"] = {"time_utc": stamp, "day": day, "px": px}
    tmp = path + ".tmp"
    json.dump(state, open(tmp, "w"), indent=1)
    os.replace(tmp, path)
    line = summary_line(day, state, px, datetime.strptime(stamp, "%Y-%m-%dT%H:%MZ").replace(tzinfo=timezone.utc))
    open(os.path.join(folder, "status.txt"), "w").write(line + "\n")
    print(line)
    print("telegram sent" if notify(line) else "telegram not sent (no token on this machine or the send failed)")
    return state


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Kalpa crypto practice bot: pretend money only")
    ap.add_argument("--dir", default="/var/lib/kalpa-crypto")
    ap.add_argument("--force", action="store_true", help="record again even if this day is already recorded")
    ap.add_argument("--status-only", action="store_true", help="rewrite status.txt from what is recorded; no prices, no ledger change")
    a = ap.parse_args()
    try:
        if a.status_only:
            print(rewrite_status(a.dir))
        else:
            run(a.dir, force=a.force)
    except Exception as e:  # noqa: BLE001
        print(f"practice bot stopped: {e}", file=sys.stderr)
        sys.exit(1)
