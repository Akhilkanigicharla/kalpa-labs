"""A600 (v2.10): Akhil, 1 Jan 2027: "Deploy grid trading now today" (demo). Grid M15 inside his rules: every order has its
own stop and target at the broker, dynamic lot (A602, Sir: "I said dynamic lot"), his steps (it is a mix slot, so CProfitLock and CNoLossClose apply),
at most 2 open (no averaging down), each order through the daily maximum, the 2% open-risk cap and OrderAllowed."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EA = ROOT / "07-trading" / "ea" / "phase5"
MIX = (EA / "EA_XAUUSD" / "Execution" / "CMixEngine.mqh").read_text()
DEF = (EA / "EA_XAUUSD" / "Include" / "Defines.mqh").read_text()


def _sets(n):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (EA / "presets" / n).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_slot_magic_and_off_by_default():
    assert "#define MIX_N 34" in MIX and "#define MIX_GRID 12" in MIX
    assert re.search(r"#define MIX_MAGIC_SPAN\s+34", DEF)
    assert 'Def(33, "Grid M15",               PERIOD_M15, MIX_GRID,   0,  4, 96,    inp_W_Grid);' in MIX
    assert re.search(r"input double\s+inp_W_Grid\s*=\s*0\.0;", MIX)
    assert "if(m_s[i].kind == MIX_GRID) { ActGrid(i, bar); return; }" in MIX


def test_every_grid_order_keeps_the_rules():
    g = MIX[MIX.index("void ActGrid(int i, datetime bar)"):MIX.index("void Act(int i, datetime bar)")]
    assert "if(Pendings(i) > 0 || Positions(i) >= MathMax(1, MathMin(5, inp_GridMaxOpen))) return;" in g   # no second copy, no averaging down
    assert "GateOk(why)" in g and "CMinTrades::AtMax(" in g and "!RoomFor(r_usd)" in g and "OrderAllowed(s, lt, en, why)" in g
    assert "sl = en - s * dist" in g and "SendLimit(s > 0, lt, en, sl, tp, cm)" in g                    # stop and target at the broker
    assert 'StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar)' in g                                      # risk in the comment: his steps read it
    assert "(inp_GridDynLot && (!FcPass(i, s) || (lt = Lot(i, dist, r_usd)) <= 0.0))" in g and "0.5 * gap" in g
    for bad in ("PositionClose", "PositionModify", "OrderDelete"):
        assert bad not in g
    assert "|| (Positions(i) > 0 && m_s[i].kind != MIX_GRID))" in MIX                                     # a fill keeps the other levels


def test_preset_is_v29_plus_grid():
    v29, v30 = _sets("Demo_v29_min5_10K.set"), _sets("Demo_v30_grid_10K.set")
    diff = {k: v for k, v in v30.items() if v29.get(k) != v}
    assert diff == {"inp_W_Grid": "1.0", "inp_GridLevels": "2", "inp_GridStepAtr": "1.0", "inp_GridStopSteps": "1.5",
                    "inp_GridTpSteps": "1.0", "inp_GridMaxOpen": "2", "inp_GridLot": "0.01"}
    assert v30["inp_NoLossClose"] == "1" and v30["inp_FbWiderSteps"] == "false" and v30["inp_MinDailyTrades"] == "5"
    assert "Demo_v30_grid_10K.set" in (ROOT / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()


def test_grid_orders_are_not_counted_as_trades_for_the_minimum():
    m = (EA / "EA_XAUUSD" / "Execution" / "CMinTrades.mqh").read_text()
    assert "Count(); int n = s_open, due = Due();" in m and "s_open = n;" in m
