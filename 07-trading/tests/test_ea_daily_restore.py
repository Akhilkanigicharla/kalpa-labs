"""A485: after a restart the day's base must come from MT5's deal history, not today's balance.

A small Python mirror of CDailyStats::Init + RecheckDayFromHistory, replayed on a mid-day restart:
midnight balance $10,000, a -$118 close at 10:00, restart at 11:00 with no daily file and an empty deal
history at first; the history arrives 40 s later. E8's daily line is the day's start balance - $250.
"""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parents[1] / "ea" / "phase5" / "EA_XAUUSD" / "Core" / "CDailyStats.mqh").read_text()
LINE = 250.0


def init(balance, equity, deals, file=None):
    """CDailyStats::Init: deals = today's closed P&L list visible to MT5 at start (may be empty)."""
    acct = sum(deals); bal0 = balance - acct
    if file:
        s = dict(file); s["open_equity"] = max(file["open_equity"], bal0); s["start_balance"] = s["start_balance"] or bal0
    else:
        s = dict(open_equity=max(bal0, equity), start_balance=bal0, closed_pnl=0.0)
    if deals:
        s["closed_pnl"] = acct
    s["settled"] = bool(deals)
    return s


def recheck(s, balance, deals, waited_s):
    """CDailyStats::RecheckDayFromHistory (every 10 s for 10 minutes until today's deals are seen)."""
    if s["settled"] or waited_s > 600 or not deals:
        return s
    bal0 = balance - sum(deals)
    s = dict(s, settled=True, closed_pnl=sum(deals))
    s["start_balance"] = max(s["start_balance"], bal0); s["open_equity"] = max(s["open_equity"], bal0)
    return s


def test_midday_restart_with_empty_history_is_corrected():
    bal = 10_000.0 - 118.0
    s = init(bal, bal, deals=[])                                  # history not loaded yet at start
    assert s["start_balance"] - LINE == bal - LINE                 # before: the E8 line sits $118 too low
    s = recheck(s, bal, deals=[-118.0], waited_s=40)
    assert s["start_balance"] == 10_000.0 and s["start_balance"] - LINE == 9_750.0 and s["closed_pnl"] == -118.0


def test_restart_with_history_or_file_is_already_right_and_never_lowered():
    bal = 10_000.0 - 118.0
    assert init(bal, bal, deals=[-118.0])["start_balance"] == 10_000.0
    f = dict(open_equity=10_000.0, start_balance=10_000.0, closed_pnl=-118.0)
    s = recheck(init(bal, bal, deals=[], file=f), bal, deals=[-118.0], waited_s=20)
    assert s["start_balance"] == 10_000.0 and s["open_equity"] == 10_000.0
    s = recheck(dict(f, settled=False), bal + 50, deals=[-118.0, 50.0], waited_s=30)   # a new close after start
    assert s["start_balance"] == 10_000.0                         # balance - today's deals is still midnight


def test_ea_source_rebuilds_from_history_after_start():
    body = SRC[SRC.index("void RecheckDayFromHistory()"):SRC.index("void OnTradeOpen()")]
    assert "RebuildToday(m_stats.reset_date" in body and "now - m_init_time > 600" in body and "now - m_last_hist_check < 10" in body
    assert "if(bal0 > m_stats.start_balance + 0.005)" in body and "if(bal0 > m_stats.open_equity + 0.005)" in body   # only raised
    assert "m_daily_limit_hit = true" in body
    roll = SRC[SRC.index("void CheckDayRollover()"):SRC.index("void RecheckDayFromHistory()")]
    assert "RecheckDayFromHistory();" in roll                      # runs every tick and every second
    assert re.search(r"m_hist_settled = hist_ok && !\(acct_closed == 0\.0 && our_opens == 0 && our_closed == 0\.0\);", SRC)
