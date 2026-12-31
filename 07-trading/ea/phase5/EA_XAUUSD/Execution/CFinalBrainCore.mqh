//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - final brain, inputs (A593, v2.7)       |
//| File: Execution/CFinalBrainCore.mqh                              |
//| Akhil, 25 Dec 2026: "use orderflow and fvp order block and       |
//| everything a quant can think of", "add everything in this final  |
//| brain". Every input is worked out here from CLOSED bars only.    |
//| ONE SOURCE: the training (research/fb_core.py) compiles this     |
//| very file with g++ and calls it, so test and bot use the same    |
//| code. Keep it plain: no pointers, no terminal calls, no files.   |
//| Order flow is a STAND-IN (minute volume x where the minute       |
//| closed): spot gold has no public trade tape.                     |
//| Times are research-clock seconds (New York + 7 h).               |
//+------------------------------------------------------------------+
#ifndef KALPA_FBCORE_MQH
#define KALPA_FBCORE_MQH

#define FB_NA  -1e300      // "not known": the model sends it the way it learned for missing values
#define FB_CTX 20          // values the caller passes in (setup, dollar, silver, yields, positions, news, own trades)

struct SFbBars { int n; long t[]; double o[]; double h[]; double l[]; double c[]; double v[]; double a[]; };

class CFbCore
{
public:
   string nm[]; double x[]; int k;                      // names and values, in the order they are added
   int side; double p; long ti;                         // trade side, last closed minute's close, entry time

   void Put(const string name, double val) { ArrayResize(nm, k + 1); ArrayResize(x, k + 1); nm[k] = name; x[k] = val; k++; }
   double Div(double a, double b) { return (b > 1e-12) ? a / b : FB_NA; }
   double S(double a, double b) { return (b > 1e-12) ? side * a / b : FB_NA; }
   double Pos(double lo, double hi) { if(hi - lo <= 1e-9) return FB_NA; double q = (p - lo) / (hi - lo); return (side > 0) ? q : 1.0 - q; }

   static void Size(SFbBars &b, int n)
   { b.n = n; ArrayResize(b.t, n); ArrayResize(b.o, n); ArrayResize(b.h, n); ArrayResize(b.l, n); ArrayResize(b.c, n); ArrayResize(b.v, n); ArrayResize(b.a, n); }

   //--- average true range of 14 bars, at every bar (0 until there are 15)
   static void Atr(SFbBars &b)
   {
      double sum = 0.0; double tr[]; ArrayResize(tr, b.n);
      for(int i = 0; i < b.n; i++)
      {
         tr[i] = (i == 0) ? b.h[i] - b.l[i] : MathMax(b.h[i] - b.l[i], MathMax(MathAbs(b.h[i] - b.c[i - 1]), MathAbs(b.l[i] - b.c[i - 1])));
         sum += tr[i]; if(i >= 14) sum -= tr[i - 14];
         b.a[i] = (i >= 14) ? sum / 14.0 : 0.0;
      }
   }

   //--- bars of `sec` seconds from smaller closed bars; the bar still open at `until` is left out
   static void Resample(const SFbBars &s, long sec, long until, SFbBars &b)
   {
      Size(b, s.n); int m = -1; long cur = -1;
      for(int i = 0; i < s.n; i++)
      {
         long q = s.t[i] - s.t[i] % sec;
         if(q + sec > until) break;
         if(q != cur) { m++; cur = q; b.t[m] = q; b.o[m] = s.o[i]; b.h[m] = s.h[i]; b.l[m] = s.l[i]; b.c[m] = s.c[i]; b.v[m] = s.v[i]; }
         else { b.h[m] = MathMax(b.h[m], s.h[i]); b.l[m] = MathMin(b.l[m], s.l[i]); b.c[m] = s.c[i]; b.v[m] += s.v[i]; }
      }
      Size(b, m + 1); Atr(b);
   }

   static int From(const SFbBars &b, long t0) { int i = b.n; while(i > 0 && b.t[i - 1] >= t0) i--; return i; }   // first bar at or after t0
   static double Ema(const SFbBars &b, int len) { double e = b.c[0], a = 2.0 / (len + 1.0); for(int i = 1; i < b.n; i++) e += a * (b.c[i] - e); return e; }
   static double Hi(const SFbBars &b, int from, int to) { double m = b.h[from]; for(int i = from + 1; i < to; i++) m = MathMax(m, b.h[i]); return m; }
   static double Lo(const SFbBars &b, int from, int to) { double m = b.l[from]; for(int i = from + 1; i < to; i++) m = MathMin(m, b.l[i]); return m; }

   //--- buying minus selling pressure of the minutes from..n-1, -1 to +1 (volume x close position in the minute's range)
   static double Flow(const SFbBars &m, int from)
   {
      double d = 0.0, v = 0.0;
      for(int i = MathMax(0, from); i < m.n; i++)
      { double r = m.h[i] - m.l[i]; if(r > 1e-9) d += m.v[i] * (2.0 * m.c[i] - m.h[i] - m.l[i]) / r; v += m.v[i]; }
      return (v > 0.0) ? d / v : 0.0;
   }

   void OrderFlow(const SFbBars &m, long day0, double a15)
   {
      int n = m.n; double f60 = Flow(m, n - 60), v15 = 0.0, v240 = 0.0, top = 0.0;
      Put("of_5", side * Flow(m, n - 5)); Put("of_15", side * Flow(m, n - 15)); Put("of_60", side * f60); Put("of_240", side * Flow(m, n - 240));
      int d0 = From(m, day0); Put("of_day", (n - d0 >= 30) ? side * Flow(m, d0) : FB_NA);
      for(int i = n - 240; i < n; i++) { v240 += m.v[i]; if(i >= n - 15) { v15 += m.v[i]; top = MathMax(top, m.v[i]); } }
      double same = 0.0; int days = 0;                       // volume of the same 15 minutes of the clock on the last 5 days
      for(int d = 1; d <= 7 && days < 5; d++)
      {
         int a = From(m, ti - d * 86400 - 900), b = From(m, ti - d * 86400); if(b - a < 5) continue;
         double q = 0.0; for(int i = a; i < b; i++) q += m.v[i];
         same += q; days++;
      }
      Put("of_rvol", (days >= 2 && same > 0.0 && v15 > 0.0) ? MathLog(v15 / (same / days)) : FB_NA);
      double rng = Hi(m, n - 15, n) - Lo(m, n - 15, n);       // much volume, little movement = absorption
      Put("of_absorb", (v15 > 0.0 && v240 > 0.0 && rng > 1e-9 && a15 > 0.0) ? MathLog((v15 * 16.0 / v240) / (rng / a15)) : FB_NA);
      Put("of_climax", (v240 > 0.0) ? top * 240.0 / v240 : FB_NA);
      Put("of_div", (a15 > 0.0) ? side * (f60 - MathMax(-1.0, MathMin(1.0, (p - m.c[n - 61]) / (3.0 * a15)))) : FB_NA);
   }

   //--- fixed range volume profile of the last `bars` minutes: busiest price, 70% value area, volume at the current price
   void Profile(const SFbBars &m, int bars, const string tag, double ah)
   {
      int from = m.n - bars;
      if(from < 0 || ah <= 0.0) { Put(tag + "_poc", FB_NA); Put(tag + "_va", FB_NA); Put(tag + "_width", FB_NA); Put(tag + "_node", FB_NA); return; }
      double lo = Lo(m, from, m.n), hi = Hi(m, from, m.n), w = MathMax((hi - lo) / 60.0, 1e-6), z[60], tot = 0.0; int best = 0;
      for(int i = 0; i < 60; i++) z[i] = 0.0;
      for(int i = from; i < m.n; i++) { int q = (int)(((m.h[i] + m.l[i] + m.c[i]) / 3.0 - lo) / w); q = MathMax(0, MathMin(59, q)); z[q] += m.v[i]; tot += m.v[i]; }
      for(int i = 1; i < 60; i++) if(z[i] > z[best]) best = i;
      int a = best, b = best; double in = z[best];
      while(in < 0.7 * tot && (a > 0 || b < 59))
      {
         double dn = (a > 0) ? z[a - 1] : -1.0, up = (b < 59) ? z[b + 1] : -1.0;
         if(up >= dn) { b++; in += z[b]; } else { a--; in += z[a]; }
      }
      double poc = lo + (best + 0.5) * w, val = lo + a * w, vah = lo + (b + 1) * w; int here = MathMax(0, MathMin(59, (int)((p - lo) / w)));
      Put(tag + "_poc", S(p - poc, ah)); Put(tag + "_va", S(p - 0.5 * (val + vah), vah - val)); Put(tag + "_width", Div(vah - val, ah)); Put(tag + "_node", Div(z[here] * 60.0, tot));
   }

   static double Vwap(const SFbBars &m, int from, int to, double &sd)
   {
      double v = 0.0, a = 0.0, b = 0.0;
      for(int i = from; i < to; i++) { double q = (m.h[i] + m.l[i] + m.c[i]) / 3.0; v += m.v[i]; a += m.v[i] * q; }
      if(v <= 0.0) { sd = 0.0; return 0.0; }
      a /= v; for(int i = from; i < to; i++) { double q = (m.h[i] + m.l[i] + m.c[i]) / 3.0 - a; b += m.v[i] * q * q; }
      sd = MathSqrt(b / v); return a;
   }

   void VwapInputs(const SFbBars &m, long day0, double a15, double ah)
   {
      int d0 = From(m, day0), n = m.n; double sd = 0.0, s2 = 0.0; bool ok = (n - d0 >= 30); double w = ok ? Vwap(m, d0, n, sd) : 0.0; ok = ok && w > 0.0;
      Put("vw_dist", ok ? S(p - w, a15) : FB_NA); Put("vw_z", ok ? S(p - w, sd) : FB_NA);
      Put("vw_slope", (ok && n - d0 >= 90) ? S(w - Vwap(m, d0, n - 60, s2), a15) : FB_NA);
      double w5 = (n >= 6900) ? Vwap(m, n - 6900, n, s2) : 0.0; Put("vw_5day", (w5 > 0.0) ? S(p - w5, ah) : FB_NA);
   }

   //--- order blocks: the last opposite candle before a close beyond the last 10 bars; known once that bar has closed.
   //    A block ends when a bar closes through it, or after 240 bars.
   void OrderBlocks(const SFbBars &b)
   {
      int n = b.n; double A = b.a[n - 1], same = 1e9, opp = 1e9, str = FB_NA, touch = FB_NA, bos = 0.0, age = FB_NA;
      for(int j = MathMax(20, n - 480); j < n; j++)
      {
         if(b.a[j] <= 0.0) continue;
         int d = 0; double body = b.c[j] - b.o[j];
         if(body > 0.6 * b.a[j] && b.c[j] > Hi(b, j - 10, j)) d = 1; else if(body < -0.6 * b.a[j] && b.c[j] < Lo(b, j - 10, j)) d = -1;
         if(d == 0) continue;
         bos = d; age = n - 1 - j;
         if(n - 1 - j > 240) continue;
         int q = j - 1; while(q >= j - 6 && (b.c[q] - b.o[q]) * d >= 0.0) q--;
         if(q < j - 6) continue;
         bool alive = true; int tc = 0;
         for(int i = j + 1; i < n && alive; i++)
         { if((d > 0 && b.c[i] < b.l[q]) || (d < 0 && b.c[i] > b.h[q])) alive = false; else if((d > 0 && b.l[i] <= b.h[q]) || (d < 0 && b.h[i] >= b.l[q])) tc++; }
         if(!alive) continue;
         double dist = (d > 0) ? p - b.h[q] : b.l[q] - p; if((d > 0 && p < b.l[q]) || (d < 0 && p > b.h[q])) continue;
         dist = MathMax(0.0, dist);
         if(d == side && dist < same) { same = dist; str = MathAbs(b.c[j] - ((d > 0) ? b.l[q] : b.h[q])) / b.a[j]; touch = tc; }
         if(d != side && dist < opp) opp = dist;
      }
      Put("ob_same", (same < 1e8) ? Div(same, A) : FB_NA); Put("ob_strength", str); Put("ob_touches", touch); Put("ob_ahead", (opp < 1e8) ? Div(opp, A) : FB_NA);
      Put("bos_side", side * bos); Put("bos_age", age);
   }

   //--- fair value gaps still open: nearest one behind the trade, nearest one in its way, and how many point each way
   void Gaps(const SFbBars &b, int look, const string tag)
   {
      int n = b.n; double A = b.a[n - 1], same = 1e9, opp = 1e9, net = 0.0;
      for(int i = MathMax(16, n - look); i < n; i++)
      {
         int d = 0; if(b.l[i] - b.h[i - 2] > 0.15 * b.a[i]) d = 1; else if(b.l[i - 2] - b.h[i] > 0.15 * b.a[i]) d = -1;
         if(d == 0) continue;
         double lo = (d > 0) ? b.h[i - 2] : b.h[i], hi = (d > 0) ? b.l[i] : b.l[i - 2]; bool open = true;
         for(int q = i + 1; q < n && open; q++) if((d > 0 && b.l[q] <= lo) || (d < 0 && b.h[q] >= hi)) open = false;
         if(!open) continue;
         net += d; double dist = MathMax(0.0, (d > 0) ? p - hi : lo - p);
         if(d == side) same = MathMin(same, dist); else opp = MathMin(opp, dist);
      }
      Put(tag + "_same", (same < 1e8) ? Div(same, A) : FB_NA); Put(tag + "_ahead", (opp < 1e8) ? Div(opp, A) : FB_NA); Put(tag + "_net", side * net);
   }

   //--- room to the next swing high/low, and a sweep of one in the last 6 bars (went through it, closed back)
   void Liquidity(const SFbBars &b)
   {
      int n = b.n; double A = b.a[n - 1], up = 1e9, dn = 1e9; int sw = 0;
      for(int i = MathMax(3, n - 120); i < n - 3; i++)
      {
         bool H = true, L = true; for(int q = i - 3; q <= i + 3; q++) { if(q == i) continue; if(b.h[q] >= b.h[i]) H = false; if(b.l[q] <= b.l[i]) L = false; }
         if(H && b.h[i] > p) up = MathMin(up, b.h[i] - p);
         if(L && b.l[i] < p) dn = MathMin(dn, p - b.l[i]);
         for(int j = MathMax(i + 4, n - 6); j < n; j++) { if(L && b.l[j] < b.l[i] && b.c[j] > b.l[i]) sw++; if(H && b.h[j] > b.h[i] && b.c[j] < b.h[i]) sw--; }
      }
      double go = (side > 0) ? up : dn, back = (side > 0) ? dn : up;
      Put("lq_room", (go < 1e8) ? Div(go, A) : FB_NA); Put("lq_back", (back < 1e8) ? Div(back, A) : FB_NA); Put("lq_sweep", side * MathMax(-2, MathMin(2, sw)));
   }

   void Candle(const SFbBars &b, const string tag)
   {
      int i = b.n - 1; double r = b.h[i] - b.l[i], up = MathMax(b.o[i], b.c[i]), dn = MathMin(b.o[i], b.c[i]), e = 0.0;
      Put(tag + "_body", S(b.c[i] - b.o[i], r)); Put(tag + "_wick", S((dn - b.l[i]) - (b.h[i] - up), r));
      if(b.c[i] > b.o[i] && b.c[i - 1] < b.o[i - 1] && b.c[i] >= b.o[i - 1] && b.o[i] <= b.c[i - 1]) e = 1.0;
      if(b.c[i] < b.o[i] && b.c[i - 1] > b.o[i - 1] && b.c[i] <= b.o[i - 1] && b.o[i] >= b.c[i - 1]) e = -1.0;
      Put(tag + "_engulf", side * e);
   }

   void Trend(const SFbBars &b, const string tag)
   {
      double e9 = Ema(b, 9), e21 = Ema(b, 21), e50 = Ema(b, 50); Put(tag + "_dist", S(p - e21, b.a[b.n - 1]));
      Put(tag + "_stack", side * (((e9 > e21) ? 1.0 : -1.0) + ((e21 > e50) ? 1.0 : -1.0)));
   }

   double Rsi(const SFbBars &b)
   {
      double u = 0.0, d = 0.0; for(int i = b.n - 14; i < b.n; i++) { double q = b.c[i] - b.c[i - 1]; if(q > 0.0) u += q; else d -= q; }
      return S(u - d, u + d);
   }
   double Zscore(const SFbBars &b, int len)
   {
      double s = 0.0, q = 0.0; for(int i = b.n - len; i < b.n; i++) s += b.c[i];
      s /= len; for(int i = b.n - len; i < b.n; i++) q += (b.c[i] - s) * (b.c[i] - s);
      return S(p - s, MathSqrt(q / len));
   }
   static double Effic(const SFbBars &b, int len)
   { double s = 0.0; for(int i = b.n - len; i < b.n; i++) s += MathAbs(b.c[i] - b.c[i - 1]); return (s > 1e-9) ? MathAbs(b.c[b.n - 1] - b.c[b.n - 1 - len]) / s : FB_NA; }
};

#endif // KALPA_FBCORE_MQH
