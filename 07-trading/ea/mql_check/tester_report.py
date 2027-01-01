"""Reads the trades out of a MetaTrader tester report (.htm): entry, exit, lot, stop and dollars of each. Used for real-grid-2027-01-02.md."""

import html
import re

import pandas as pd

D = ""  # folder of the reports


def rows(f):
    b = open(D + f, "rb").read()
    s = b.decode("utf-16") if b[:2] in (b"\xff\xfe", b"\xfe\xff") else b.decode("utf-8", "ignore")
    o = s.rfind(">Orders<")
    d = s.rfind(">Deals<")
    g = lambda x: [
        [html.unescape(re.sub("<.*?>", "", c)).strip() for c in re.findall(r"<td.*?>(.*?)</td>", r, re.DOTALL)] for r in re.findall(r"<tr.*?>(.*?)</tr>", x, re.DOTALL)
    ]
    return g(s[o:d]), g(s[d:])


n = lambda x: float(x.replace(" ", "").replace("\xa0", "") or 0)


def trades(f):
    O, DD = rows(f)
    od = {r[1]: r for r in O if len(r) >= 11 and r[1].isdigit()}
    op = {}
    T = []
    for r in DD:
        if len(r) < 13 or r[4] not in ("in", "out"):
            continue
        if r[4] == "in":
            op.setdefault(None, []).append(r)
        else:
            # match: opposite side, same lot; comment of the exit holds 'sl price'; take the open one whose stop fits, else first
            c = [x for x in op[None] if x[3] != r[3] and x[5] == r[5]]
            profit = n(r[10])
            pr = n(r[6])
            best = min(c, key=lambda x: abs((pr - n(x[6])) * (1 if x[3] == "buy" else -1) * 100 * n(x[5]) - profit))
            op[None].remove(best)
            q = od.get(best[7], [""] * 12)
            T.append(
                dict(
                    t_in=pd.Timestamp(best[0].replace(".", "-", 2)),
                    t_out=pd.Timestamp(r[0].replace(".", "-", 2)),
                    side=best[3],
                    lot=n(best[5]),
                    entry=n(best[6]),
                    exit=pr,
                    usd=profit + n(r[9]) + n(r[8]) + n(best[8]),
                    c=best[12],
                    x=r[12],
                    order=q,
                )
            )
    return pd.DataFrame(T)
