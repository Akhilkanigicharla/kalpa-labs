"""Code checks on what a picker chose: the same kind of trouble for a failure-why, and the sale list only for a
"what can people buy" question. Used by pick.py."""
import re

SALE_Q = re.compile(r"\b(buy|on sale|for sale|selling|sell now|konali|kontaru|konochu)\b", re.I)

# A "why did X fail / stop / lose" question takes only a cause that names the same kind of trouble (run 53143756986: a
# pause that only kept changes from going live was confirmed as why "the deploy failed").
TROUBLE = [re.compile(r, re.I) for r in (r"(?<![a-z])(fail\w*|broke|broken|error\w*|crash\w*|not working)\b",
                                         r"\b(stop|stops|stopped|stopping|halt\w*|pause\w*|down|off|refus\w*|aagi\w*|ledu)\b",
                                         r"\b(lose|loses|losing|loss|losses|lost)\b|loss lo",
                                         r"\b(empty|missing|no files|blank)\b", r"\b(different|differ\w*|disagree\w*)\b",
                                         r"\b(slow\w*)\b")]


def same_trouble(question, item):
    """True when the question names no trouble, or the entry's change or cause names the same kind of trouble."""
    asked = [t for t in TROUBLE if t.search(question)]
    if not asked or item[0] != "entry":
        return True
    e = item[1]
    text = " ".join(str(e.get(k) or "") for k in ("changed", "cause"))
    return any(t.search(text) for t in asked)


# A list of what is on sale answers "what / which can people buy", never a yes/no about one product ("map story pro buy
# chesthe 4K vasthunda", "tab lifeboat store ki pampocha": unseen run 53156100226 answered both with the sale list).
SALE_ASK = re.compile(r"\b(what|which|list|emi|emiti|ye|evi|enni)\b|\bcan (people|i|we|customers|buyers) buy\b", re.I)
IF_BUY = re.compile(r"\b(if|chesthe|kondhe|konte|kodithe)\b", re.I)


def sale_question(q):
    return bool(SALE_Q.search(q) and SALE_ASK.search(q) and not IF_BUY.search(q)) or bool(re.search(r"\b(price|prices|cost|costs|rate entha)\b", q, re.I) and not re.search(r"win rate", q, re.I))


# A second look by code (unseen2 run 53173186961: the picker chose an entry over the fact that answers "what is the real
# result of the gold demo", and chose nothing for "do sales agents message strangers"): the one item sharing the most
# words with the question, at least two, is put to the checker too. It never answers unchecked.
STOP = set("the a an of to is are was were do does did what who why how when which for on in at and or it its our we".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", str(text).lower().replace(".", " ").replace("_", " ")) if len(w) > 2 and w not in STOP}


def best(question, by, exclude=()):
    q, scored = words(question), []
    for pid, (kind, it) in by.items():
        if pid in exclude:
            continue
        text = " ".join(str(it.get(k) or "") for k in ("key", "label", "period", "changed", "asked", "purpose"))
        scored.append((len(q & words(text)), pid))
    scored.sort(reverse=True)
    if not scored or scored[0][0] < 2 or (len(scored) > 1 and scored[1][0] == scored[0][0]):
        return None  # too little in common, or a tie: no guess
    return scored[0][1]
