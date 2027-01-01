"""A651: turns an .mq5 file, unchanged, into C++ for shim.hpp: joins its own include files, writes the functions' names first, and rewrites the three things C++ spells differently.
Usage: to_cpp.py BOT.mq5 OUT.cpp MODEL.mqh [Input=value ...]"""
import re
import sys
from pathlib import Path


def joined(p, model=None):
    """The file with its own includes written out; the brain's trees may come from another file (one model a year, each from earlier trades)."""
    return re.sub(r'^#include "([^"]+)"[^\n]*$', lambda m: Path(model).read_text(encoding="utf-8") if model and m[1] == "Gold4Model.mqh" else joined(p.parent / m[1], model), p.read_text(encoding="utf-8"), flags=re.M)


def convert(text, inputs, years=True):
    s = re.sub(r"^(#(include <|property)|input group).*$", "", text, flags=re.M)
    if "InpEuropeClock" in s: inputs = {"InpEuropeClock": "false", **inputs}      # the test's prices stand on New York's clock
    if "InpBrainRests" in s: inputs = {"InpBrainRests": "false", **inputs}      # A666: no weekend file in these tests; damage and rest have their own
    for k, v in inputs.items():
        s, n = re.subn(rf"^(input\s+\w+\s+{k}\s*=\s*)[^;]+;", rf"\g<1>{v};", s, flags=re.M); assert n == 1, k
    if years:                                     # one brain, its limits and each part's share for every year, from earlier trades; without them the bot runs as it is compiled
        s = s.replace("CFbTrees::Score(0, q.x)", "CFbTrees::Score(year_model(), q.x)").replace("FB_CUT1 ?", "year_value(5) ?").replace("FB_CUT2 ?", "year_value(6) ?")
        s, a = re.subn(r"input double InpW_ASIA[^;]*;", "\n".join(f"#define InpW_{n} year_value({i})" for i, n in enumerate(("ASIA", "H4", "MS", "FIVE"))), s)
        s, b = re.subn(r"input double InpMedianAtrPct[^;]*;", "#define InpMedianAtrPct year_value(4)", s)
        assert a == b and (a or "InpW_ASIA" not in s), (a, b)
    s = re.sub(r"^input\s+", "static ", s, flags=re.M); s = re.sub(r"(const\s+)?\b(double|ulong|long|int|string|bool|MqlRates)\s*&(\w+)\[\]", r"\1Arr<\2> &\3", s); s = re.sub(r"\b(double|ulong|long|int|string|bool|MqlRates) (\w+)\[\];", r"Arr<\1> \2;", s); s = s.replace("SEEK_END", "SEEK_END_"); body = r"^((?:bool|int|double|void|string|datetime)\s+\w+\(([^;{}()\n]*)\))((?:[ \t]*//[^\n]*)?\s*\{)"; heads = [m[1] for m in re.finditer(body, s, re.M)]
    s = re.sub(body, lambda m: re.sub(r"\s*=\s*[^,()]+(?=[,)])", "", m[1]) + m[3], s, flags=re.M)                 # a default value may stand in the first mention only
    s = re.sub(r"^bool OwnExit\([^;{]*\);.*$", "", s, flags=re.M); k = re.search(r"^(?:bool|int|double|void)\s+\w+\(", s, re.M).start(); return '#include "shim.hpp"\n' + s[:k] + "".join(f"{a} {c};\n" for a, c in re.findall(r"^(class|struct) (\w+)", s[k:], re.M)) + "\n".join(h + ";" for h in heads) + "\n" + s[k:] + '\n#include "main.inc"\n'


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(convert(joined(Path(sys.argv[1]), sys.argv[3]), dict(a.split("=", 1) for a in sys.argv[4:]), bool(sys.argv[3])), encoding="utf-8")
