"""How good does the best of N worthless rules look? The False Strategy theorem (Bailey and Lopez de Prado, "The Deflated Sharpe
Ratio", 2014): E[max] = sd * ((1 - g) * z(1 - 1/N) + g * z(1 - 1/(N * e))), g = 0.5772. The picture of 31 Dec 2026 shows its simple upper
limit, sqrt(2 ln N / T). A number to read beside a result. The pass marks in judge.py stay as they are and are stricter."""
from __future__ import annotations

from math import e, log, sqrt
from statistics import NormalDist


def luck_bar(tries: int, years: float) -> dict:
    n = max(int(tries), 2); z = NormalDist().inv_cdf; g = 0.5772156649; t = (1 - g) * z(1 - 1 / n) + g * z(1 - 1 / (n * e))
    return dict(tries=n, best_t_by_luck=round(t, 2), best_sharpe_by_luck=round(t / sqrt(years), 2), upper_limit_sharpe=round(sqrt(2 * log(n) / years), 2))
