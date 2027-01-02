"""A480: the daily demo check reads the EA's own log lines and compares with the replay."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research"))
import demo_vs_replay as D  # noqa: E402

LOG = """[INFO]     2026.12.10 22:00:00 [MIX         ] Williams breakout closed pnl=-30.00 R=-1.00
[INFO]     2026.12.11 09:05:00 [MIX         ] X 5min entry, H4 exit ML p=0.410 base=0.380 -> take
[INFO]     2026.12.11 09:05:01 [MIX         ] X 5min entry, H4 exit BUY market lot=0.01 sl=4170.50 tp=4180.00 ok=1 rc=10009
[INFO]     2026.12.11 10:15:00 [MIX         ] Donchian M30 (H4 trend, Asia/London) ML p=0.300 base=0.350 -> skip
[INFO]     2026.12.11 11:00:00 [MIX         ] Volume profile breakout SELL limit 4190.20 lot=0.02 sl=4199.00 tp=4172.60 until 2026.12.11 15:00 ok=1 rc=10009
[INFO]     2026.12.11 11:00:05 [MIX         ] skip: day room (balance 9800.00, open risk 180.00, new 30.00, day start 9822.56)
[INFO]     2026.12.11 13:40:00 [MIX         ] X 5min entry, H4 exit closed pnl=58.20 R=1.94
[INFO]     2026.12.11 14:00:00 [TIMER       ] Heartbeat OK  {equity=9880.76}
2026.12.11 14:01:00 XAUUSD_INST_EA kill switch 0 -> 1
"""


def test_parse_counts_only_after_v14_start():
    ev = D.parse(LOG)
    assert len(ev["close"]) == 1 and ev["close"][0]["s"] == "X 5min entry, H4 exit"          # the 22:00 close is the old bot's
    assert len(ev["open"]) == 2 and {o["side"] for o in ev["open"]} == {"BUY", "SELL"}
    assert [m["d"] for m in ev["ml"]] == ["take", "skip"] and len(ev["room"]) == 1 and len(ev["alert"]) == 1


def test_report_says_the_numbers_plainly(tmp_path):
    log = tmp_path / "log.txt"; log.write_text(LOG); out = tmp_path / "r.md"
    rp = pd.DataFrame({"r": [1.0, -1.0, 2.0, -1.0]})
    rp.to_csv(tmp_path / "rp.csv", index=False)
    assert D.main(str(log), str(out), str(tmp_path / "rp.csv")) == 0
    md = out.read_text()
    assert "2 trades opened, 1 closed, 1 won, +1.94R, $+58.20" in md and "1 taken, 1 skipped" in md
    assert "Safety skips (day or floor room):** 1" in md and "kill switch 0 -> 1" in md and "not investment advice" in md


def test_no_trades_yet_is_reported_as_normal(tmp_path):
    log = tmp_path / "log.txt"; log.write_text("[INFO]     2026.12.11 01:00:00 [TIMER       ] Heartbeat OK\n")
    out = tmp_path / "r.md"; D.main(str(log), str(out))
    assert "no closed trade yet" in out.read_text()


def test_10k_replay_drops_trades_too_small_for_min_lot():
    rp = pd.DataFrame({"strategy": ["Donchian M30 (H4 trend)", "EMT M5"], "entry": [3911.57, 4000.0],
                       "stop": [3935.45, 3990.0], "r": [-0.9, 1.0]})
    f = D.fits_10k(rp)
    assert list(f.strategy) == ["EMT M5"]                 # $24 stop x 0.01 lot = $24 > 1.5 x $10.3 budget
    ev = D.parse("2026.12.11 08:45:01 [MIX         ] Pullback M5 skipped: min lot 0.01 risks 6.10 > 1.5 x budget 3.68 (stop 5.85)\n")
    assert len(ev["minlot"]) == 1


def test_scorecard_per_strategy_with_learning_trades():
    log = ("2026.12.11 11:36:14 [MIX         ] EMT M5 closed pnl=14.80 R=0.55\n"
           "2026.12.11 15:40:14 [MIX         ] EMT M5 closed pnl=2.49 R=0.11\n"
           "2026.12.12 10:00:00 [MIX         ] Pullback M5 closed pnl=-11.00 R=-1.00 learn=1\n")
    ev = D.parse(log)
    rows = D.scorecard(ev["close"])
    assert any(r.startswith("| EMT M5 | 2 (0) | 2 | 100% | +17.29") for r in rows)
    assert any(r.startswith("| Pullback M5 | 1 (1) | 0 | 0% | -11.00") and r.endswith("| -11.00 |") for r in rows)


def test_diagnose_counts_by_day_and_masks_numbers():
    import importlib, sys as _s
    _s.path.insert(0, str(Path(__file__).resolve().parents[1] / "research")); D = importlib.import_module("demo_vs_replay")
    log = "\n".join(["2026.12.11 10:00:00 [MIX   ] 5min ML p=0.412 base=0.091 -> take", "2026.12.11 10:00:01 [MIX   ] 5min skipped: min lot (budget 3.75 < 0.01 lot risk 6.20)",
                      "2026.12.12 09:00:00 [MIX   ] 15min ML p=0.050 base=0.123 -> skip", "2026.12.12 09:05:00 [INFO  ] account 50123456 connected ticket 99887766",
                      "2026.12.09 09:05:00 [MIX   ] before the start, ignored", "garbage line"])
    out = "\n".join(D.diagnose(log, D.parse(log)))
    assert "| 11 Dec | 1 | 1 | 0 | 0 | 0 |" in out and "| 12 Dec | 1 | 0 | 0 | 0 | 0 |" in out
    assert "50123456" not in out and "99887766" not in out and "[INFO] account # connected ticket #" in out and "before the start" not in out
    assert "1x [MIX] #min skipped: min lot (budget # < # lot risk #)" in out


def test_silence_line_shouts_after_three_hours():
    import importlib; D = importlib.import_module("demo_vs_replay"); T = pd.Timestamp
    assert D.silence_line(T("2026-12-17 23:53"), T("2026-12-17 23:58")).startswith("Bot alive: last log line 17 Dec 23:53")
    s = D.silence_line(T("2026-12-11 23:59"), T("2026-12-15 18:00")); assert s.startswith("**BOT SILENT") and "90 hours ago" in s


def test_v17_yardstick_counts_only_v17_trades(tmp_path):
    """A506: the daily check compares the demo with the version that runs; v1.4 lines before 18 Dec are left out."""
    log = tmp_path / "log.txt"
    log.write_text("2026.12.15 10:00:00 [MIX         ] Williams breakout closed pnl=-30.00 R=-1.00\n"
                   "2026.12.18 12:00:00 [MIX         ] Donchian H1 BUY market lot=0.02 sl=1 ok=1\n"
                   "2026.12.18 15:00:00 [MIX         ] Donchian H1 closed pnl=45.00 R=1.50\n")
    rp = tmp_path / "v17.csv"
    pd.DataFrame(dict(t_in=["2026-09-01 10:00", "2026-12-17 10:00"], t_out=["2026-09-01 12:00", "2026-12-17 12:00"], strategy=["Donchian H1", "Williams"],
                      entry=[100.0, 100.0], stop=[99.0, 99.0], r=[1.0, -1.0], lot=[0.01, 0.01], usd=[1.0, -1.0])).to_csv(rp, index=False)
    out = tmp_path / "r.md"
    assert D.main(str(log), str(out), str(rp), "v1.7") == 0
    md = out.read_text()
    assert "# Gold bot v1.7 demo vs replay" in md and "1 opened, 1 closed, 1 won, +1.50R, $+45.00" in md.replace("trades ", "")
    assert "2 of 2 replay trades" in md                                   # $1 stops fit 0.01 lot at the v1.7 weights
    big = pd.DataFrame(dict(strategy=["Pullback M5", "Pullback M5"], entry=[100.0, 100.0], stop=[94.0, 91.0], r=[1.0, 1.0]))
    assert len(D.fits_10k(big, equity=10_000, weights=D.V17_WEIGHTS, max_x=2.0)) == 1   # $3.75 budget: $6.25 at 0.01 lot fits 2x, $9.25 does not


def test_v18_yardstick_leaves_emt_out(tmp_path):
    """A500: v1.8 runs v1.7 without EMT M5, so its daily yardstick drops the EMT M5 replay trades."""
    import importlib; D = importlib.import_module("demo_vs_replay")
    assert D.VERSIONS["v1.8"]["exclude"] == ("EMT M5",) and D.VERSIONS["v1.8"]["weights"] == D.V17_WEIGHTS and D.VERSIONS["v1.8"]["max_x"] == 2.0
    assert "exclude" not in D.VERSIONS["v1.7"]
    rp = pd.DataFrame(dict(t_in=["2026-09-01 10:00", "2026-09-02 10:00"], t_out=["2026-09-01 12:00", "2026-09-02 12:00"], strategy=["Donchian H1", "EMT M5"],
                           entry=[100.0, 100.0], stop=[99.0, 99.0], r=[1.0, -1.0], lot=[0.01, 0.01], usd=[1.0, -1.0]))
    ev = D.parse("", D.VERSIONS["v1.8"]["start"])
    assert "1 of 1 replay trades" in D.report(ev, rp, pd.Timestamp("2026-12-21 10:00"), "v1.8")
    assert "2 of 2 replay trades" in D.report(ev, rp, pd.Timestamp("2026-12-21 10:00"), "v1.7")


def test_daily_check_runs_v19_since_22_dec():
    """A500/A519: v1.8 went on the demo on 22 Dec 10:20 server, v1.9 at 11:52; the 10 PM check uses v1.9 from then, without EMT M5."""
    import importlib; D = importlib.import_module("demo_vs_replay")
    assert D.VERSIONS["v1.8"]["start"] == pd.Timestamp("2026-12-22 10:20:00")
    assert D.VERSIONS["v1.9"]["start"] == pd.Timestamp("2026-12-22 11:52:00") and D.VERSIONS["v1.9"]["exclude"] == ("EMT M5",)
    wf = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "gold-demo-daily.yml").read_text()
    assert "v17-replay-trades-2026-09-01.csv v2.0" in wf                            # A562: v2.0 on the demo since 23 Dec 13:38 server
    assert D.VERSIONS["v2.0"]["start"] == pd.Timestamp("2026-12-23 13:38:00") and D.VERSIONS["v2.0"]["exclude"] == ("EMT M5",)
