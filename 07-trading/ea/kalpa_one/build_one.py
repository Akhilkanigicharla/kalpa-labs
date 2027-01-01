"""A659: writes OneSetups.mqh, the running bot's 33 setups and 9 more MSNR ones as one part of KalpaOne. Takes the folder that kalpa_everything/build_every.py wrote (the code of KalpaEvery), puts every file into one, and changes only:
names that KalpaOne uses too (Ev in front), the settings (fixed to Every_demo.set; lot, risk, spread and day limits come from KalpaOne's own), its events (called by KalpaOne), its file names, and one switch before each setup's entry.
Usage: build_one.py KALPA_EVERY_FOLDER Every_demo.set OneSetups.mqh"""
import re
import sys
from pathlib import Path

TOKEN = re.compile(r'"(?:\\.|[^"\\\n])*"|//[^\n]*|/\*.*?\*/|\'(?:\\.|[^\'\\])\'|[A-Za-z_]\w*', re.S)
EVENTS = {"OnInit": "EvOnInit", "OnTick": "EvOnTick", "OnTimer": "EvOnTimer", "OnDeinit": "EvOnDeinit"}
SAME = {"CFbCore", "CFbInputs", "CFbTrees", "SFbBars"}                                     # classes and structs that the formula's brain brings too
# the MSNR setups that were tested but never ran on the demo (research/fourteen_inputs.py msnr_signals): same engine, same wait and hold as the test
MORE = [(33, "MSNR fresh_v long H6", "H6", "FRESH", 1, 10, 20), (34, "MSNR fresh_v long D1", "D1", "FRESH", 1, 10, 20), (35, "MSNR fresh_v short H1", "H1", "FRESH", -1, 20, 48), (36, "MSNR fresh_v short H6", "H6", "FRESH", -1, 10, 20),
        (37, "MSNR fresh_v short H12", "H12", "FRESH", -1, 10, 20), (38, "MSNR fresh_v short D1", "D1", "FRESH", -1, 10, 20), (39, "MSNR qm long H6", "H6", "QM", 1, 10, 20), (40, "MSNR qm short H2", "H2", "QM", -1, 10, 24), (41, "MSNR qm short H6", "H6", "QM", -1, 10, 20)]
HEAD = '''// OneSetups.mqh - written by build_one.py from the running bot's own code (v2.9, all 33 setups on, as KalpaEvery): do not edit by hand.
#define ONE_WITH_SETUPS true
#include <Trade/Trade.mqh>
bool SetupMay(const int i);      // in KalpaOne.mq5: is setup i on, and may the bot still open a trade today
'''
TAIL = '''
int SetupsInit()
  {
   inp_MagicNumber = InpMagicBase + 200; inp_MixRiskPct = InpRuleRisk; inp_MixMaxLot = InpMaxLot; inp_MixMaxOpenRiskPct = InpOpenRiskCapPct; inp_MaxDailyTrades = InpMaxDay;
   inp_ProfitTarget = 3 * inp_AccountSize;      // the one bot's target is in OneBank.mqh (A666); this one, which would stop the setups for good, is out of the way
   if(InpNoOpposite) Log("SETUPS OFF: they can't promise never to hold a buy and a sell at once, which this firm forbids"); return EvOnInit();
  }
void SetupsTick() { EvOnTick(); }
void SetupsTimer() { static datetime t = 0; if(TimeLocal() - t >= 60) { t = TimeLocal(); EvOnTimer(); } }
void SetupsEnd(const int reason) { EvOnDeinit(reason); }
'''


def once(s, a, b):
    assert s.count(a) == 1, (s.count(a), a[:80]); return s.replace(a, b)


def flat(path, seen):
    """This file with every file it includes put in place, each once."""
    path = path.resolve(); out = []
    if path in seen: return ""
    seen.add(path); text = path.read_text(encoding="utf-8-sig")
    if path.name == "CMixEngine.mqh": text = once(text, "if(m_s[i].weight <= 0) continue;                      // A336: strategy switched off by its weight", "if(m_s[i].weight <= 0 || !SetupMay(i)) continue;      // A336: switched off by its weight; A659: by KalpaOne")
    if path.name == "CMixEngine.mqh":
        text = once(text, "#define MIX_N 33", f"#define MIX_N {33 + len(MORE)}"); last = next(ln for ln in text.splitlines() if ln.strip().startswith("Def(32,")); text = once(text, last, last + "".join(f'\n      Def({i}, "{n}", PERIOD_{tf}, MIX_{k}, {s}, {w}, {h}, 1.0);   // A659' for i, n, tf, k, s, w, h in MORE))
    if path.name == "CMixEngine.mqh":      # two trades of one setup shared one 'looked at this bar' mark, so the second could miss its own exit
        for v in ("xbar", "hbar"): text = once(text, f"if({v} == 0 || {v} == m_s[i].exit_bar) continue;", f"if({v} == 0 || ({v} == m_s[i].exit_bar && TimeCurrent() % 60 > 5)) continue;")
    if path.name == "Defines.mqh": text = re.sub(r"(#define MIX_MAGIC_SPAN\s+)33", rf"\g<1>{33 + len(MORE)}", text)
    # A666: after a restart the setups refused an account more than 15% away from $10,000, so they would sit still from $11,500 on. An account that grew is no wrong one, up to 3 times the size
    text = re.sub(r"MathAbs\((\w+) - inp_AccountSize\) / inp_AccountSize", r"(\1 > inp_AccountSize ? (\1 > 3 * inp_AccountSize ? 1.0 : 0.0) : 1.0 - \1 / inp_AccountSize)", text)
    if path.name == "CMinTrades.mqh": text = once(text, "return mg >= b && mg < b + 164;", "return mg >= b - 300 && mg < b + 100;")
    for ln in text.splitlines():
        m = re.match(r'\s*#include\s+"([^"]+)"', ln)
        if m: out.append(flat(path.parent / m[1], seen))
        elif not re.match(r"\s*#include\s+<|\s*#property|\s*input\s+group", ln): out.append(ln)
    return "\n".join(out) + "\n"


def settings(text, preset):
    """Every input becomes a plain variable with the preset's value."""
    v = dict(x.split("=", 1) for x in preset.splitlines() if x.startswith("inp_")); left = set(v)

    def one(m):
        kind, name, old = m[1], m[2], m[3]; new = v.get(name); left.discard(name)
        if new is None: new = old
        elif kind == "string": new = '"' + new.strip().strip('"') + '"'
        elif kind.startswith("ENUM"): new = f"({kind}){new.strip()}"
        elif kind == "bool": new = new.strip().lower()
        return f"{kind} {name} = {new.strip()};"
    out = re.sub(r"^[ \t]*input[ \t]+(\w+)[ \t]+(\w+)[ \t]*=[ \t]*([^;]+);", one, text, flags=re.M); assert not left, f"the preset names settings that the code hasn't: {sorted(left)}"; assert not re.search(r"^[ \t]*s?input\b", out, re.M); return out


def main(every, preset, out):
    text = settings(flat(Path(every) / "KalpaEvery.mq5", set()), Path(preset).read_text(encoding="utf-8")); ours = {x for x in re.findall(r"^[ \t]*#define[ \t]+(\w+)", text, re.M) if x.startswith("FB_") or x.endswith("_H") or x.endswith("_MQH")} | {x for x in re.findall(r"^(?:static\s+)?const\s+\w+\s+(FB_\w+)", text, re.M)} | SAME
    names = {**{x: "Ev" + x for x in ours}, **EVENTS}; body = TOKEN.sub(lambda m: names.get(m[0], m[0]), text); body = body.replace('"EA_EVERY_', '"EA_ONE_').replace('"kalpa_every_', '"kalpa_one_setups_').replace("Alert(\"KalpaEvery is for demo accounts only\")", "Alert(\"KalpaOne's setups are for demo accounts only\")")
    Path(out).write_text(HEAD + body + TAIL, encoding="utf-8"); print(len(names), "names changed;", len(body.splitlines()), "lines;", len(re.findall(r"\bFB_\w+", body)), "FB_ names left"); print(sorted(set(re.findall(r"\bFB_\w+", body)))[:20])


if __name__ == "__main__":
    main(*sys.argv[1:4])
