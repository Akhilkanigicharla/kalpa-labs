"""Code checks on what a picker chose: the same kind of trouble for a failure-why, and the sale list only for a
"what can people buy" question. Used by pick.py."""
import re

SALE_Q = re.compile(r"\b(buy|on sale|for sale|selling|sell now|konali|kontaru|konochu)\b", re.I)

# A "why did X fail / stop / lose" question takes only a cause that names the same kind of trouble (run 53143756986: a
# pause that only kept changes from going live was confirmed as why "the deploy failed").
TROUBLE = [re.compile(r, re.I) for r in (r"(?<![a-z])(fail\w*|broke|broken|error\w*|crash\w*|wrong|not working)\b",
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
