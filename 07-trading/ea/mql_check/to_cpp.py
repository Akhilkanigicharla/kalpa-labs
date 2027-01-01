"""A651: turns an .mq5 file, unchanged, into C++ for shim.hpp: joins its own include files, writes the functions' names first, and rewrites the three things C++ spells differently.
Usage: to_cpp.py BOT.mq5 OUT.cpp [Input=value ...]"""
import re
import sys
from pathlib import Path


def joined(p):
    return re.sub(r'^#include "([^"]+)"[^\n]*$', lambda m: joined(p.parent / m[1]), p.read_text(encoding="utf-8"), flags=re.M)


def convert(text, inputs):
    s = re.sub(r"^#(include <|property).*$", "", text, flags=re.M)
    for k, v in inputs.items():
        s, n = re.subn(rf"^(input\s+\w+\s+{k}\s*=\s*)[^;]+;", rf"\g<1>{v};", s, flags=re.M); assert n == 1, k
    s = re.sub(r"^input\s+", "static ", s, flags=re.M); s = re.sub(r"\bstring (\w+)\[\];", r"std::vector<string> \1;", s); s = s.replace("SEEK_END", "SEEK_END_"); body = r"^((?:bool|int|double|void|string|datetime)\s+\w+\(([^;{}()\n]*)\))((?:[ \t]*//[^\n]*)?\s*\{)"; heads = [m[1] for m in re.finditer(body, s, re.M)]
    s = re.sub(body, lambda m: re.sub(r"\s*=\s*[^,()]+(?=[,)])", "", m[1]) + m[3], s, flags=re.M)                 # a default value may stand in the first mention only
    s = re.sub(r"^bool OwnExit\([^;{]*\);.*$", "", s, flags=re.M); k = re.search(r"^(?:bool|int|double|void)\s+\w+\(", s, re.M).start(); return '#include "shim.hpp"\n' + s[:k] + "\n".join(h + ";" for h in heads) + "\n" + s[k:] + '\n#include "main.inc"\n'


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(convert(joined(Path(sys.argv[1])), dict(a.split("=", 1) for a in sys.argv[3:])), encoding="utf-8")
