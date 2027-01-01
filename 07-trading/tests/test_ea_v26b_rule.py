"""A592 (v2.6b): Akhil, 25 Dec 2026: "trailing sl and trade need to close in profit".
v2.6 with the exit brain's pick off, so every trade uses his rule: stop to entry + costs at +0.5R, then steps
(0.5R at +1.5R, 1.5R at +2.5R, 60% of the best open profit from +4R). Checks: the preset is v2.6 plus only that
switch; the inputs equal his rule (rule A in CProfitLock); every mix trade goes through the lock with no setup
exempt; and a mirror of CProfitLock::Manage keeps stepping up, never moves the stop back."""
import re
from pathlib import Path

EA = Path(__file__).resolve().parents[1] / "ea" / "phase5"
SRC = EA / "EA_XAUUSD"
LOCK = (SRC / "Execution" / "CProfitLock.mqh").read_text()
MIX = (SRC / "Execution" / "CMixEngine.mqh").read_text()
P = EA / "presets"
RULE = {"inp_MixLockAtR": 0.5, "inp_MixLockR": 0.05, "inp_MixTrailR": 0.0, "inp_MixStep2AtR": 1.5, "inp_MixStep2R": 0.5,
        "inp_MixStep3AtR": 2.5, "inp_MixStep3R": 1.5, "inp_MixKeepFromR": 4.0, "inp_MixKeepShare": 0.6}


def _sets(name):
    return {l.split("=", 1)[0]: l.split("=", 1)[1].strip() for l in (P / name).read_text().splitlines() if "=" in l and not l.startswith(";")}


def test_preset_is_v26_plus_rule_on_every_trade():
    v26, v26b = _sets("Demo_v26_nofloor_10K.set"), _sets("Demo_v26b_rule_10K.set")
    assert {k: v for k, v in v26b.items() if v26.get(k) != v} == {"inp_MixExitBrain": "0"}
    assert set(v26) == set(v26b)
    assert v26b["inp_FloorOff"] == "1" and v26b["inp_NoLossClose"] == "1" and v26b["inp_MixSizeBrain"] == "1"
    assert {k: float(v26b[k]) for k in RULE} == RULE
    wf = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "gold-bot-deploy.yml").read_text()
    assert "Demo_v26b_rule_10K.set" in wf


def test_inputs_equal_rule_a_in_the_code():
    a = re.search(r"if\(which == 1\) \{(.*?)return; \}", LOCK).group(1)
    got = {k: float(v) for k, v in re.findall(r"p\.(\w+) = ([\d.]+);", a)}
    assert got == {"at": 0.5, "r": 0.05, "trail": 0.0, "s2at": 1.5, "s2r": 0.5, "s3at": 2.5, "s3r": 1.5,
                   "keep_from": 4.0, "keep_share": 0.6, "atr_from": 0.0, "atr_k": 0.0}
    # with the brain off, Manage reads the inputs (-1), not a pick
    assert "inp_MixExitBrain == 1 ? CExitBrain::Pick(" in LOCK and ": -1);" in LOCK


def test_every_mix_trade_goes_through_the_lock():
    end = MIX.index("A566 profit lock")
    loop = MIX[MIX.rindex("for(int p = PositionsTotal() - 1; p >= 0; p--)", 0, end):end]
    assert loop[:loop.index("CProfitLock::Manage")].count("continue;") == 2   # only: other symbol, not a mix magic number
    assert "CProfitLock::Manage(m_trade, tk, Magic(i), m_s[i].name)" in loop
    manage = LOCK[LOCK.index("static void Manage("):]
    assert "name ==" not in manage and "kind" not in manage   # no setup is exempt
    # every order the mix engine sends carries its risk in the comment, which Manage needs
    assert len(re.findall(r'StringFormat\("m%d\|%\.2f\|%I64d"', MIX)) == 7   # A600: + grid


def _manage(sl, px, best, open_, r, spr=0.20, s=1):
    """Mirror of CProfitLock::Manage + Best for one tick, inputs = his rule; returns the new stop."""
    gain = s * (px - open_) / r
    best = max(best, px) if s > 0 else min(best, px)
    if gain < RULE["inp_MixLockAtR"]:
        return sl, best
    want = open_ + s * max(RULE["inp_MixLockR"] * r, 2 * spr + 0.10)
    peak, lock = s * (best - open_) / r, -1e9
    if peak >= 1.5: lock = max(lock, 0.5)
    if peak >= 2.5: lock = max(lock, 1.5)
    if peak >= 4.0: lock = max(lock, 0.6 * peak)
    if lock > -1e9:
        want = max(want, open_ + s * lock * r) if s > 0 else min(want, open_ + s * lock * r)
    want = min(want, px - 0.01) if s > 0 else max(want, px + 0.01)
    step = max(0.05 * r, 0.10)
    if (s > 0 and want < sl + step) or (s < 0 and want > sl - step):
        return sl, best
    return round(want, 2), best


def test_stop_keeps_stepping_and_never_goes_back():
    for s in (1, -1):
        open_, r = 4000.0, 10.0
        sl, best, seen = open_ - s * r, open_, []
        path = [round(k * 0.1, 2) for k in range(0, 70)] + [round(6.9 - k * 0.1, 2) for k in range(0, 40)]   # up to +6.9R, back to +3R
        for g in path:
            px = open_ + s * g * r
            new, best = _manage(sl, px, best, open_, r, s=s)
            assert s * (new - sl) >= 0       # never back
            sl = new
            seen.append(round(s * (sl - open_) / r, 2))
        assert seen[path.index(0.5)] == 0.05             # entry + costs at +0.5R (0.05R = $0.50 > 2x spread + $0.10)
        assert seen[path.index(1.5)] == 0.5 and seen[path.index(2.5)] == 1.5
        assert seen[69] >= round(0.6 * 6.9, 2) - 0.05    # 60% of best open profit at +6.9R
        assert seen[-1] == seen[69]                      # price fell back: stop stayed
        assert min(seen[path.index(0.5):]) > 0           # once at +0.5R, the stop is in profit for good


def test_below_half_r_the_stop_stays_put():
    sl, _ = _manage(3990.0, 4004.9, 4004.9, 4000.0, 10.0)
    assert sl == 3990.0


def test_v27_keeps_his_steps_and_safety():
    """A594: the final brain (v2.7) sets the lot only; every trade trails with his steps, the bot never closes a
    loser, no floor, the 2% open-risk cap counts the brain's real (2x/3x) risk, the 1% day stop stays."""
    fb = (SRC / "Execution" / "CFinalBrain.mqh").read_text()
    assert "input bool   inp_FbWiderSteps = false;" in fb
    assert "pick = (inp_FbWiderSteps && sc[1] > sc[0]) ? 2 : 1;" in fb
    assert "PositionClose" not in fb and "OrderSend" not in fb
    v26b, v27 = _sets("Demo_v26b_rule_10K.set"), _sets("Demo_v27_final_10K.set")
    assert v27["inp_FbWiderSteps"] == "false" and v27["inp_FinalBrain"] == "1"
    for k in ("inp_NoLossClose", "inp_FloorOff", "inp_MixExitBrain", "inp_PropDailyStopPct", "inp_MixRiskPct", *RULE):
        assert v27[k] == v26b[k], k
    assert "inp_MixMaxOpenRiskPct" not in v27 or float(v27["inp_MixMaxOpenRiskPct"]) <= 2.0
    lot = MIX[MIX.index("double Lot(int i, double dist, double &risk_usd)"):]
    lot = lot[:lot.index("return NormalizeDouble(lot, 2);")]
    assert lot.index("CSizeBrain::Mult(") < lot.index("risk_usd = lot * eff * vpp;")   # cap and stops see the real risk
