"""Crypto practice bot: same answers as the backtest engine, pretend ledger rules, and no trading code."""
import json, os, re, sys
import numpy as np
import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "crypto"))
sys.path.insert(0, os.path.join(HERE, "..", "research", "crypto"))
import practice_bot as pb  # noqa: E402


def walk(seed, n=1100, start=100.0):
    rng = np.random.default_rng(seed)
    return (start * np.exp(np.cumsum(rng.normal(0.0005, 0.03, n)))).tolist()


def fake_fetch(seed_by_symbol, days=1100, last="2026-12-23"):
    import datetime as dt
    end = dt.date.fromisoformat(last)
    dates = [(end - dt.timedelta(days=days - 1 - i)).isoformat() for i in range(days)]
    def fetch(symbol):
        closes = walk(seed_by_symbol[symbol], days)
        return list(zip(dates, closes)), closes[-1] * 1.001
    return fetch


def test_signals_match_backtest_engine():
    pd = pytest.importorskip("pandas")
    core = pytest.importorskip("crypto_bt_core")
    for seed in range(4):
        c = walk(seed)
        s = pd.Series(c, index=pd.date_range("2022-01-01", periods=len(c)))
        frac, vw, mom = core.donchian_fraction(s), core.vol_weight(s), core.tsmom_fraction(s)
        for cut in (400, 700, 1000, 1100):
            part = c[:cut]
            assert pb.donchian_fraction(part) == pytest.approx(frac.iloc[cut - 1], abs=1e-12)
            assert pb.vol_weight(part) == pytest.approx(vw.iloc[cut - 1], rel=1e-9)
            assert pb.tsmom_fraction(part) == pytest.approx(mom.iloc[cut - 1], abs=1e-12)


def test_rising_prices_are_long_and_falling_are_cash():
    up, down = [float(i) for i in range(1, 500)], [float(i) for i in range(500, 1, -1)]
    assert pb.donchian_fraction(up) == 1.0 and pb.tsmom_fraction(up) == 1.0
    assert pb.donchian_fraction(down) == 0.0 and pb.tsmom_fraction(down) == 0.0


def test_ledger_never_borrows_and_charges_costs():
    led, px = pb.new_ledger(), {"BTCUSDT": 50000.0, "ETHUSDT": 2500.0}
    fills = pb.rebalance(led, {"BTCUSDT": (1.0, 0.5), "ETHUSDT": (1.0, 0.5)}, px)
    assert len(fills) == 2 and led["cash"] >= -1e-9
    assert pb.equity(led, px) == pytest.approx(pb.START_CASH - led["fees"], abs=1e-6)
    assert led["fees"] == pytest.approx(sum(f[4] for f in fills) * pb.COST)
    # no signal change and inside the 20% band: nothing trades
    assert pb.rebalance(led, {"BTCUSDT": (1.0, 0.5), "ETHUSDT": (1.0, 0.5)}, {"BTCUSDT": 52000.0, "ETHUSDT": 2500.0}) == []
    # signal off: everything is sold back to cash
    pb.rebalance(led, {"BTCUSDT": (0.0, 0.0), "ETHUSDT": (0.0, 0.0)}, px)
    assert led["units"] == {"BTCUSDT": 0.0, "ETHUSDT": 0.0}


def test_run_records_once_per_day_and_writes_files(tmp_path):
    sent = []
    fetch = fake_fetch({"BTCUSDT": 1, "ETHUSDT": 2})
    st = pb.run(str(tmp_path), fetch=fetch, notify=lambda t: sent.append(t) or True)
    assert st["last_day"] == "2026-12-23" and len(sent) == 1 and "pretend money" in sent[0]
    before = (tmp_path / "equity.csv").read_text()
    pb.run(str(tmp_path), fetch=fetch, notify=lambda t: sent.append(t) or True)        # same day again
    assert (tmp_path / "equity.csv").read_text() == before and len(sent) == 1
    saved = json.loads((tmp_path / "state.json").read_text())
    assert set(saved["ledgers"]) == set(pb.RULES)
    for name in ("trades.csv", "status.txt"):
        assert (tmp_path / name).exists()
    for led in saved["ledgers"].values():
        assert led["cash"] >= -1e-9


def klines(days, last_open_ms):
    """Daily candles as the exchange sends them: open time, o, h, l, close, volume, close time, ..."""
    day = 86_400_000
    return [[last_open_ms - (days - 1 - i) * day, "1", "1", "1", str(100 + i), "0", last_open_ms - (days - 1 - i) * day + day - 1]
            for i in range(days)]


class Resp(__import__("io").BytesIO):
    pass


def test_one_clock_a_day_is_the_utc_day_whatever_the_machine_zone(monkeypatch):
    import datetime as dt, time
    last_open = int(dt.datetime(2026, 12, 25, tzinfo=dt.timezone.utc).timestamp() * 1000)     # 25 Dec 00:00 UTC
    body = json.dumps(klines(500, last_open)).encode()
    opener = lambda req, timeout=0: Resp(body)
    for zone in ("Asia/Kolkata", "America/New_York", "Europe/Athens", "UTC"):
        monkeypatch.setenv("TZ", zone); time.tzset()
        # ten minutes into 25 Dec UTC (5:40 AM in India): the 24 Dec candle is closed, the 25 Dec one is not
        closed, price = pb.fetch_daily("BTCUSDT", now_ms=last_open + 600_000, opener=opener)
        assert closed[-1] == ("2026-12-24", 598.0) and len(closed) == 499 and price == 599.0
        # one millisecond before midnight UTC the 24 Dec candle is still open, so the last closed day is 23 Dec
        closed, _ = pb.fetch_daily("BTCUSDT", now_ms=last_open - 1, opener=lambda req, timeout=0: Resp(json.dumps(klines(500, last_open - 86_400_000)).encode()))
        assert closed[-1][0] == "2026-12-23"
    monkeypatch.delenv("TZ"); time.tzset()


def test_daily_line_shows_india_time_and_files_keep_utc(tmp_path, monkeypatch):
    import datetime as dt, time
    monkeypatch.setenv("TZ", "America/New_York"); time.tzset()                  # the machine's zone must not matter
    now = dt.datetime(2026, 12, 25, 0, 10, tzinfo=dt.timezone.utc)
    sent = []
    pb.run(str(tmp_path), fetch=fake_fetch({"BTCUSDT": 1, "ETHUSDT": 2}, last="2026-12-24"), notify=lambda t: sent.append(t) or True, now=now)
    line = sent[0]
    assert "recorded 25 Dec, 5:40 AM IST" in line and "Prices up to 25 Dec, 5:30 AM IST" in line and "UTC" not in line
    rows = (tmp_path / "equity.csv").read_text().splitlines()
    assert rows[0].startswith("time_utc,signal_day") and rows[1].startswith("2026-12-25T00:10Z,2026-12-24,")
    assert pb.ist(dt.datetime(2026, 12, 24, 20, 50, tzinfo=dt.timezone.utc)) == "25 Dec, 2:20 AM IST"
    assert pb.ist(dt.datetime(2026, 12, 25, 6, 30, tzinfo=dt.timezone.utc)) == "25 Dec, 12:00 PM IST"
    monkeypatch.delenv("TZ"); time.tzset()


def test_status_only_rewrites_the_line_and_changes_nothing_else(tmp_path):
    import datetime as dt
    now = dt.datetime(2026, 12, 25, 0, 10, tzinfo=dt.timezone.utc)
    pb.run(str(tmp_path), fetch=fake_fetch({"BTCUSDT": 1, "ETHUSDT": 2}, last="2026-12-24"), notify=lambda t: True, now=now)
    first = (tmp_path / "status.txt").read_text()
    before = {n: (tmp_path / n).read_text() for n in ("state.json", "equity.csv", "trades.csv")}
    (tmp_path / "status.txt").write_text("old wording\n")
    assert pb.rewrite_status(str(tmp_path)) + "\n" == first == (tmp_path / "status.txt").read_text()
    assert before == {n: (tmp_path / n).read_text() for n in before}
    # a state file from before "last" was kept (the first install): the line is rebuilt from the equity file
    old = json.loads(before["state.json"]); del old["last"]
    (tmp_path / "state.json").write_text(json.dumps(old))
    assert "recorded 25 Dec, 5:40 AM IST" in pb.rewrite_status(str(tmp_path))


def test_timer_and_backtest_share_the_utc_clock():
    timer = open(os.path.join(HERE, "..", "crypto", "cloud", "kalpa-crypto.timer")).read()
    assert "OnCalendar=*-*-* 00:10:00 UTC" in timer                               # explicit UTC, not the server's zone
    fetcher = open(os.path.join(HERE, "..", "research", "crypto", "fetch_binance_public.py")).read()
    assert "datetime.fromtimestamp(ts, timezone.utc)" in fetcher                  # the backtest's days are UTC days too


def test_a_failed_message_never_stops_the_ledger(tmp_path):
    def boom(*a, **k):
        raise OSError("network down")
    os.environ["TG_TOKEN"], os.environ["TG_CHAT"] = "x", "y"
    try:
        assert pb.send_telegram("hi", opener=boom) is False
    finally:
        del os.environ["TG_TOKEN"], os.environ["TG_CHAT"]
    assert pb.send_telegram("hi") is False                                          # no token: silent


def test_file_has_no_trading_or_key_code():
    src = open(os.path.join(HERE, "..", "crypto", "practice_bot.py")).read()
    for banned in ("/api/v3/order", "/fapi/", "apiKey", "X-MBX-APIKEY", "signature=", "secret", "hmac", "withdraw"):
        assert banned.lower() not in src.lower(), banned
    hosts = set(re.findall(r"https://[a-z0-9.\-]+", src))
    assert hosts == {"https://api.binance.com", "https://data-api.binance.vision", "https://api.telegram.org"}
