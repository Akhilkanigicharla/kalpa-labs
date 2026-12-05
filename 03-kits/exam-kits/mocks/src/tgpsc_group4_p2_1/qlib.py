import itertools, math, datetime
QS = []
def Q(sec, en, te, opts, ee, et, check=None, passage=None):
    """opts[0] is the right answer. An option is a str (same in both languages) or (en, te)."""
    o = [x if isinstance(x, tuple) else (str(x), str(x)) for x in opts]
    assert len(o) == 4 and len({x[0] for x in o}) == 4 and len({x[1] for x in o}) == 4, en
    if check is not None:
        assert str(check) == o[0][0], (en, check, o[0][0])
    QS.append({"s": sec, "q": {"en": en, "te": te}, "o": o, "e": {"en": ee, "te": et}, "p": passage})

# ---- syllogism checker: all models of up to 3 named non-empty sets over the 7 Venn regions ----
def models(names):
    regs = [r for r in itertools.product([0, 1], repeat=len(names)) if any(r)]
    for occ in itertools.product([0, 1], repeat=len(regs)):
        cells = [r for r, o in zip(regs, occ) if o]
        if all(any(c[i] for c in cells) for i in range(len(names))):
            yield cells
def holds(st, cells, names):
    kind, a, b = st; i, j = names.index(a), names.index(b)
    if kind == "all":  return all(c[j] for c in cells if c[i])
    if kind == "no":   return not any(c[i] and c[j] for c in cells)
    if kind == "some": return any(c[i] and c[j] for c in cells)
    if kind == "somenot": return any(c[i] and not c[j] for c in cells)
def syl(prem, c1, c2):
    names = sorted({x for s in prem + [c1, c2] for x in s[1:]})
    ok = [m for m in models(names) if all(holds(p, m, names) for p in prem)]
    f1 = all(holds(c1, m, names) for m in ok); f2 = all(holds(c2, m, names) for m in ok)
    either = (not f1 and not f2) and all(holds(c1, m, names) != holds(c2, m, names) for m in ok)
    return "both" if f1 and f2 else "one" if f1 else "two" if f2 else "either" if either else "neither"
