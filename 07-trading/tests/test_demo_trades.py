"""The reader of the demo's own trades (research/demo_trades.py) on a made-up journal in the terminal's own format."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import demo_trades as D  # noqa: E402

L = lambda t, s: f"AB\t0\t{t}.100\tTrades\t'(acct)': {s}"  # noqa: E731
DAY = "\n".join(["-- 20270104", L("01:00:00", "market buy 0.02 XAUUSD sl: 3990.00 tp: 4020.00"), L("01:00:01", "deal #1 buy 0.02 XAUUSD at 4000.00 done (based on order #11)"), L("02:00:00", "modify #11 buy 0.02 XAUUSD -> sl: 4000.50, tp: 4020.00 done in 1 ms"),
                 L("02:30:00", "market sell 0.01 XAUUSD sl: 4012.00"), L("02:30:01", "deal #2 sell 0.01 XAUUSD at 4005.00 done (based on order #12)"), L("03:00:00", "deal #3 sell 0.02 XAUUSD at 4000.40 done (based on order #13)"), L("03:10:00", "deal #4 buy 0.01 XAUUSD at 4012.30 done (based on order #14)"),
                 L("04:00:00", "sell limit 0.01 XAUUSD at 4010.00 sl: 4020.00 tp: 3980.00"), L("04:20:00", "deal #5 sell 0.01 XAUUSD at 4010.00 done (based on order #15)"), L("05:00:00", "market buy 0.01 XAUUSD, close #15 sell 0.01 XAUUSD 4010.00"), L("05:00:01", "deal #6 buy 0.01 XAUUSD at 4004.00 done (based on order #16)"),
                 L("05:00:01", "deal #6 buy 0.01 XAUUSD at 4004.00 done (based on order #16)"), L("06:00:00", "market buy 0.01 XAUUSD sl: 3999.00"), L("06:00:01", "deal #7 buy 0.01 XAUUSD at 4004.50 done (based on order #17)"), L("07:00:00", "deal #8 sell 0.05 XAUUSD at 4001.00 done (based on order #18)")])


def test_every_way_a_trade_closes():
    out, lost, live = D.read(DAY)
    assert [(r["reason"], r["usd"], r["entry"], r["stop"], r["side"]) for r in out] == [("trailing stop", 0.8, 4000.0, 3990.0, 1), ("stop loss hit", -7.3, 4005.0, 4012.0, -1), ("closed by the bot", 6.0, 4010.0, 4020.0, -1)]
    assert list(live) == ["17"] and len(lost) == 1 and "#8" in lost[0]      # a close that fits no trade is named, not guessed


def test_only_later_trades_are_written(tmp_path):
    (tmp_path / "j.txt").write_text(DAY); D.main(tmp_path / "j.txt", tmp_path / "o.csv", "2027-01-04 02:00"); t = (tmp_path / "o.csv").read_text().splitlines()
    assert len(t) == 3 and t[0].startswith("t_in,t_out,setup")
