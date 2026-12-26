"""A593: the final brain's inputs, worked out by the EA's OWN file (ea/.../CFinalBrainInputs.mqh) compiled here with g++.
There is no second copy of the formulas: training, look-ahead test and bot run the same lines.

inputs(m1, h1, trades, ctx) -> DataFrame. m1 / h1: arrays of closed bars on the research clock (New York + 7 h). For each
trade the compiled code is handed only bars that had closed by its entry minute, so it cannot see a later price.
Research only, not investment advice."""
from __future__ import annotations

import ctypes
import hashlib
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

EXE = Path(__file__).resolve().parents[1] / "ea" / "phase5" / "EA_XAUUSD" / "Execution"
FILES = ["CFinalBrainCore.mqh", "CFinalBrainInputs.mqh"]
SHIM = """#include <cmath>
#include <vector>
#include <string>
#include <cstring>
#include <algorithm>
typedef std::string string;
template <class T> struct Arr { std::vector<T> z; T &operator[](int i) { return z.at(i); } const T &operator[](int i) const { return z.at(i); } };
template <class T> int ArrayResize(Arr<T> &a, int n) { a.z.resize(n); return n; }
template <class A, class B> double MathMax(A a, B b) { return a > b ? a : b; }
template <class A, class B> double MathMin(A a, B b) { return a < b ? a : b; }
static int MathMax(int a, int b) { return a > b ? a : b; }
static int MathMin(int a, int b) { return a < b ? a : b; }
#define MathAbs std::fabs
#define MathLog std::log
#define MathSqrt std::sqrt
#define MathFloor std::floor
"""
MAIN = """
static void Fill(SFbBars &b, const long *t, const double *w, int n, int stride) { CFbCore::Size(b, n); for (int i = 0; i < n; i++) { b.t[i] = t[i];
  b.o[i] = w[i]; b.h[i] = w[stride + i]; b.l[i] = w[2 * stride + i]; b.c[i] = w[3 * stride + i]; b.v[i] = w[4 * stride + i]; b.a[i] = 0; } }
extern "C" int fb_run(const long *t1, const double *w1, long n1, const long *t2, const double *w2, long n2, const long *e1, const long *e2,
  const long *ti, const int *side, const double *dist, const double *ctx, int rows, int width, double *out, char *names, int cap) {
  int got = 0; std::string head;
  for (int r = 0; r < rows; r++) {
    int a = std::min((long)FB_M1, e1[r]), b = std::min((long)FB_H1, e2[r]); SFbBars m, h; Fill(m, t1 + e1[r] - a, w1 + e1[r] - a, a, n1); Fill(h, t2 + e2[r] - b, w2 + e2[r] - b, b, n2);
    Arr<double> c; ArrayResize(c, FB_CTX); for (int i = 0; i < FB_CTX; i++) c[i] = ctx[(long)r * FB_CTX + i];
    CFbInputs f; if (!f.Build(m, h, c, side[r], dist[r], ti[r])) continue;
    if (f.k > width) return -1;
    if (head.empty()) { for (int i = 0; i < f.k; i++) head += f.nm[i] + "|"; if ((int)head.size() >= cap) return -2; strcpy(names, head.c_str()); }
    for (int i = 0; i < f.k; i++) out[(long)r * width + i] = f.x[i] <= -1e299 ? NAN : f.x[i];
    got++; }
  return got; }
"""


def to_cpp(src: str) -> str:
    """The few MQL5 spellings g++ does not take: dynamic arrays and the class keyword's default access are the only ones used."""
    src = re.sub(r"(const\s+)?\b(double|long|int|string|bool)\s*&(\w+)\[\]", r"\1Arr<\2> &\3", src)
    src = re.sub(r"\b(double|long|int|string|bool)\s+(\w+)\[\];", r"Arr<\1> \2;", src)
    return src


def build() -> ctypes.CDLL:
    src = "\n".join(to_cpp(re.sub(r'#include "CFinalBrain\w+\.mqh"', "", (EXE / f).read_text())) for f in FILES); code = SHIM + src + MAIN
    so = Path(tempfile.gettempdir()) / f"fbcore_{hashlib.sha1(code.encode()).hexdigest()[:12]}.so"
    if not so.exists():
        cpp = so.with_suffix(".cpp"); cpp.write_text(code); tmp = so.with_suffix(".tmp"); subprocess.run(["g++", "-O2", "-shared", "-fPIC", "-std=c++17", "-o", str(tmp), str(cpp)], check=True); tmp.rename(so)
    return ctypes.CDLL(str(so))


def secs(t) -> np.ndarray:
    return pd.DatetimeIndex(t).values.astype("datetime64[s]").astype(np.int64)


def pack(m: pd.DataFrame):
    """DataFrame (index = bar start; open high low close vol) -> times and one flat price block for the C code."""
    return secs(m.index), np.ascontiguousarray(np.concatenate([m[c].values.astype(float) for c in ("open", "high", "low", "close", "vol")]))


def hourly(m: pd.DataFrame) -> pd.DataFrame:
    g = m.groupby(m.index.floor("h")); return pd.DataFrame(dict(open=g.open.first(), high=g.high.max(), low=g.low.min(), close=g.close.last(), vol=g.vol.sum()))


CTX = 20


def inputs(m1: pd.DataFrame, h1: pd.DataFrame, t_in, side, dist, ctx: np.ndarray) -> pd.DataFrame:
    lib = build(); t1, w1 = pack(m1); t2, w2 = pack(h1); ti = secs(t_in); ti = ti - ti % 60; n = len(ti); width = 160
    e1 = np.searchsorted(t1, ti, "left").astype(np.int64)                    # minutes that started before the entry minute = closed
    e2 = np.searchsorted(t2, ti - 3600, "right").astype(np.int64)            # hours that ended by the entry minute
    x = np.where(np.isfinite(ctx), ctx, -1e300).astype(float); out = np.full((n, width), np.nan); names = ctypes.create_string_buffer(8000)
    p = lambda a, ty: np.ascontiguousarray(a).ctypes.data_as(ctypes.POINTER(ty)); s = np.asarray(side, np.int32); d = np.asarray(dist, float)  # noqa: E731
    r = lib.fb_run(p(t1, ctypes.c_long), p(w1, ctypes.c_double), ctypes.c_long(len(t1)), p(t2, ctypes.c_long), p(w2, ctypes.c_double), ctypes.c_long(len(t2)), p(e1, ctypes.c_long),
                   p(e2, ctypes.c_long), p(ti, ctypes.c_long), p(s, ctypes.c_int), p(d, ctypes.c_double), p(x, ctypes.c_double), n, width, p(out, ctypes.c_double), names, 8000)
    if r < 0:
        raise RuntimeError(f"fb_run {r}")
    cols = names.value.decode().rstrip("|").split("|"); return pd.DataFrame(out[:, :len(cols)], columns=cols)
