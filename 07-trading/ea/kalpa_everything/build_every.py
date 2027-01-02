"""A650 (1 Jan 2027, Akhil: "Add everything too", demo only): builds KalpaEvery, a second copy of the running bot's own code with all 33 of its setups on, so nothing of the running bot is touched.
Changed against the running bot: its own magic numbers and file names, demo accounts only, the 2% limit counts every gold trade and order of the account, and the day's count covers KalpaExtra's trades too. No AI filter skips a trade. The lot is dynamic: the final brain picks it (0.5x to 3x of 0.25% risk, at most 0.10), and a trade whose 0.01 lot is over that budget is still taken while it fits the 2% limit.
Usage: build_every.py <EA_XAUUSD folder of v2.9> <preset of v2.9> <folder to write>"""
import re
import shutil
import sys
from pathlib import Path

MAGIC = 770600                                                    # setup i trades under 770700 + i; KalpaExtra uses 770800 to 770863
SET = {"inp_MagicNumber": MAGIC, "inp_MixMaxLot": 0.10, "inp_MixRiskPct": 0.25, "inp_MixMinLotRiskX": 1000.0, "inp_MaxDailyTrades": 15, "inp_MinDailyTrades": 0, "inp_MixMLGate": "false", "inp_MixMLNews": "false", "inp_MixBrainAll": "false", "inp_BrainMin": 0.0, "inp_FcGate": "false",
       "inp_MixSizeBrain": 1, "inp_FinalBrain": 1, "inp_FbSizeMax": 3.0, "inp_FbWiderSteps": "false", "inp_MixExitBrain": 0, "inp_MixStreakSizing": "false", "inp_MixLowerOneAtATime": "false", "inp_NoLossClose": 1, "inp_MixMaxOpenRiskPct": 2.0}


def once(s, a, b, n=1):
    assert s.count(a) == n, (s.count(a), a[:80]); return s.replace(a, b)


def source(src, out):
    """Copies the code and changes only what the head of this file names; stops when a line it has to change is not there."""
    shutil.rmtree(out, ignore_errors=True); shutil.copytree(src, out); seen = 0
    for p in sorted(out.rglob("*.mq*")):
        t = p.read_text(encoding="utf-8"); u = t.replace('"EA_XAUUSD_', '"EA_EVERY_').replace('"kalpa_alerts.log"', '"kalpa_every_alerts.log"').replace('"kalpa_brain_log.csv"', '"kalpa_every_brain_log.csv"'); seen += t != u
        if p.name == "CMixEngine.mqh":
            i = u.index("double OpenRisk()"); j = u.index("return risk;", i); body = u[i:j]; lim = " || mg >= Config.MagicNumber + MIX_MAGIC_OFFSET + MIX_N) continue;"
            body = once(body, "if(mg < Config.MagicNumber + MIX_MAGIC_OFFSET" + lim, "if(mg < 0) continue;   // A650: every gold trade of the account counts", 2); u = u[:i] + body + u[j:]; u = u.replace("MathMin(3.0, inp_MixMinLotRiskX)", "MathMin(1000.0, inp_MixMinLotRiskX)"); assert u.count("MathMin(1000.0, inp_MixMinLotRiskX)") == 2
        if p.name == "CMinTrades.mqh": u = once(u, "mg < b + 64;", "mg < b + 164;   // A650: KalpaExtra's trades count too")
        if p.name == "EA_XAUUSD.mq5":
            u = once(u, "   Logger.Info(\"INIT\", \"=== EA INITIALIZATION STARTING ===\",", "   if(AccountInfoInteger(ACCOUNT_LOGIN) > 0 && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO) { Alert(\"KalpaEvery is for demo accounts only\"); return INIT_FAILED; }   // A650\n\n   Logger.Info(\"INIT\", \"=== EA INITIALIZATION STARTING ===\",")
        if u != t: p.write_text(u, encoding="utf-8")
    assert seen >= 8, f"only {seen} files had names to change"; (out / "EA_XAUUSD.mq5").rename(out / "KalpaEvery.mq5")


def preset(text, names):
    """Every setup on at the same size before the brain; every rule of his kept as the running bot has it."""
    keep = [ln for ln in text.splitlines() if ln.startswith("inp_")]; v = dict(ln.split("=", 1) for ln in keep); v.update({n: 1.0 for n in names}); v.update(SET)
    return "; KalpaEvery (A650): all the running bot's setups on, the brain picks every lot, demo only, Akhil's stop steps on every trade, 2% open risk over every bot of the account\n" + "".join(f"{k}={x}\n" for k, x in v.items())


def main(src, pre, out):
    src, out = Path(src), Path(out); source(src, out); names = sorted({n for p in src.rglob("*.mqh") for n in re.findall(r"^input\s+double\s+(inp_W_\w+)", p.read_text(encoding="utf-8"), re.M)})
    t = preset(Path(pre).read_text(encoding="utf-8"), names); Path(__file__).with_name("Every_demo.set").write_text(t, encoding="utf-8"); print(len(names), "setup weights on"); return names


if __name__ == "__main__":
    main(*sys.argv[1:4])
