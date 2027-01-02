// KalpaRules2.mqh - Kalpa Labs b7, A650: the rules of KalpaExtra that look at a closed bar. Times are the broker's clock (New York + 7).
#define HM(h, m) ((h) * 3600 + (m) * 60)
#define OUT HM(23, 45)

void Minute(const datetime d, const datetime now)
  {
   double hi, lo; datetime b = TM(PERIOD_M1, 1); int s;
   if(now >= d + HM(16, 46) && now <= d + HM(18, 46) && Range(PERIOD_M1, d + HM(16, 30), d + HM(16, 45), hi, lo, 9)) { s = FirstOut(PERIOD_M1, hi, lo, d + HM(16, 45), d + HM(18, 45)); if(s != 0) Enter(5, s, s > 0 ? lo : hi, 0, d + OUT); }      // reels_dec31.py, opening_range: Samir Varma
   for(int q = 0; q < 2; q++)                                                          // tradefather.py
     {
      datetime t0 = d + (q == 0 ? HM(10, 0) : HM(15, 20)); if(b < t0 + 900 || b >= t0 + 4500 || !Range(PERIOD_M1, t0, t0 + 900, hi, lo, 10)) continue; double c = C(PERIOD_M1, 1); if(c <= hi && c >= lo) continue;
      s = c > hi ? 1 : -1; bool was = false; for(int i = 2; TM(PERIOD_M1, i) >= t0 + 900 && !was; i++) { double z = C(PERIOD_M1, i); if(z > hi || z < lo) { double g = Ema(PERIOD_M1, 8, i) - Ema(PERIOD_M1, 21, i); was = (z > hi && g > 0) || (z < lo && g < 0); } }
      if(!was && s * (Ema(PERIOD_M1, 8, 1) - Ema(PERIOD_M1, 21, 1)) > 0) Enter(50, s, s > 0 ? lo : hi, 0, now + 7200);
     }
   if(now > d + HM(0, 1) && now < d + OUT)                                              // world_cup.py, unger: first touch of yesterday's high or low
     { double ph = H(PERIOD_D1, 1), pl = L(PERIOD_D1, 1); bool u = H(PERIOD_M1, 1) > ph, v = L(PERIOD_M1, 1) < pl; if(u != v && b >= d && (b == d || (Range(PERIOD_M1, d, b, hi, lo, 1) && hi <= ph && lo >= pl))) Enter(47, u ? 1 : -1, 0, 0.5 * (ph - pl), d + OUT); }
   int k = iBarShift(_Symbol, PERIOD_M15, b, false); datetime x = TM(PERIOD_M15, k);       // reel_methods.py, crt: candle 2 sweeps candle 1 and closes back inside; in on the turn inside candle 3
   if(x - TM(PERIOD_M15, k + 1) == 900 && TM(PERIOD_M15, k + 1) - TM(PERIOD_M15, k + 2) == 900 && now < d + OUT)
     {
      double h1 = H(PERIOD_M15, k + 2), l1 = L(PERIOD_M15, k + 2), h2 = H(PERIOD_M15, k + 1), l2 = L(PERIOD_M15, k + 1), c2 = C(PERIOD_M15, k + 1); bool in = c2 >= l1 && c2 <= h1, bull = in && l2 < l1 && h2 <= h1, bear = in && h2 > h1 && l2 >= l1;
      if(bull || bear)
        {
         int e = iBarShift(_Symbol, PERIOD_M1, TM(PERIOD_M15, k + 1), false), z = iBarShift(_Symbol, PERIOD_M1, x, false), ext = e; if(TM(PERIOD_M1, e) < TM(PERIOD_M15, k + 1)) e--; if(TM(PERIOD_M1, z) < x) z--; ext = e;
         for(int i = e; i > z; i--) if(bull ? L(PERIOD_M1, i) < L(PERIOD_M1, ext) : H(PERIOD_M1, i) > H(PERIOD_M1, ext)) ext = i;
         double ref = bull ? 0 : 1e9; for(int i = ext; i > z; i--) ref = bull ? MathMax(ref, H(PERIOD_M1, i)) : MathMin(ref, L(PERIOD_M1, i));
         int hit = 0; for(int i = z; i >= 1 && hit == 0; i--) { double c = C(PERIOD_M1, i); if(bull ? c > ref : c < ref) hit = i; else ref = bull ? MathMax(ref, H(PERIOD_M1, i)) : MathMin(ref, L(PERIOD_M1, i)); }
         if(hit == 1) Enter(48, bull ? 1 : -1, bull ? l2 - 0.2 : h2 + 0.2, 0, d + OUT);
        }
     }
   if(lineArm != 0)                                                                    // reels_evening.py, pullback: back to the far line of the channel
     {
      double ln = Ema(PERIOD_M15, 20, 1, lineArm > 0 ? -1 : 1); if(lineArm > 0 ? L(PERIOD_M1, 1) <= ln : H(PERIOD_M1, 1) >= ln) { s = lineArm; lineArm = 0; Enter(10, s, ln - s * Wild(PERIOD_M15, 14)); }
     }
   for(int i = 0; i < NFIB; i++)                                                       // fib_ote.py: back to 70.5% of the move, stop past 78.6%
     {
      if(fibS[i] == 0) continue; if(now > fibT[i] + 48 * 3600) { fibS[i] = 0; continue; } s = fibS[i]; double lv = fibB[i] - 0.705 * (fibB[i] - fibA[i]);
      if(b >= fibT[i] && (s > 0 ? L(PERIOD_M1, 1) <= lv : H(PERIOD_M1, 1) >= lv)) { fibS[i] = 0; Enter(52, s, fibB[i] - 0.786 * (fibB[i] - fibA[i]) - s * 0.1, 0, now + 48 * 3600); }
      else if(b >= fibT[i]) fibB[i] = s > 0 ? MathMax(fibB[i], H(PERIOD_M1, 1)) : MathMin(fibB[i], L(PERIOD_M1, 1));
     }
   if(gvz > 0 && now < d + OUT)                                                        // reels_dec31b.py, wall_turn: in at the wall against the move
     {
      double o = O(PERIOD_D1, 0), em = o * gvz / 100 * MathSqrt(1.0 / 252);
      for(s = -1; s <= 1; s += 2) { double w = o - s * em; if((s > 0 ? L(PERIOD_M1, 1) <= w : H(PERIOD_M1, 1) >= w) && (b == d || (Range(PERIOD_M1, d, b, hi, lo, 1) && (s > 0 ? lo > w : hi < w)))) Enter(58, s, w - s * 0.2 * em, 0, d + OUT); }
     }
   if(threeState == 3) { if(now > threeTill) threeState = 9; else if(threeSide > 0 ? L(PERIOD_M1, 1) <= threeEdge : H(PERIOD_M1, 1) >= threeEdge) { threeState = 9; Enter(55, threeSide, threeStop, 0, d + OUT); } }      // three_candle.py, last step
   if(now >= d + HM(1, 5) && now < d + HM(1, 10) && daySeen == false) { daySeen = true; Enter(37, 1, 0, 0.5 * Atr(PERIOD_D1, 14), d + HM(9, 0)); } if(now >= d + HM(1, 10)) daySeen = false;      // best_bots_ideas.py, asia_drift
   if(now >= d + HM(19, 30) && now < d + HM(19, 32)) { int i = iBarShift(_Symbol, PERIOD_M1, d + HM(15, 50), false), j = iBarShift(_Symbol, PERIOD_M1, TM(PERIOD_D1, 1) - KSkew(TM(PERIOD_D1, 1)) + HM(20, 30), false); double m = O(PERIOD_M1, i) - O(PERIOD_M1, j); if(m != 0) Enter(43, m > 0 ? 1 : -1, 0, 0.25 * Atr(PERIOD_D1, 14), d + HM(20, 30)); }      // intraday_momentum
  }

void Five(const datetime d, const datetime now)
  {
   double hi, lo, ph = H(PERIOD_D1, 1), pl = L(PERIOD_D1, 1), a14 = Atr(PERIOD_D1, 14), c = C(PERIOD_M5, 1); datetime b = TM(PERIOD_M5, 1); int s;
   if(now > d + HM(10, 0) && now <= d + HM(20, 1))                                       // reels_dec31.py, range_break: EA Forex LAB
     {
      double k = 1.5 * Wild(PERIOD_H1, 14); if(Range(PERIOD_M5, d + HM(2, 0), d + HM(9, 0), hi, lo, 40)) { s = FirstOut(PERIOD_M5, hi, lo, d + HM(10, 0), d + HM(20, 0)); if(s != 0) Enter(0, s, 0, k, d + OUT); }
      s = FirstOut(PERIOD_M5, ph, pl, d + HM(10, 0), d + HM(20, 0)); if(s != 0) Enter(1, s, 0, k, d + OUT); int i = iBarShift(_Symbol, PERIOD_H1, d + HM(10, 0) - 1, false); s = FirstOut(PERIOD_M5, HH(PERIOD_H1, 24, i), LL(PERIOD_H1, 24, i), d + HM(10, 0), d + HM(20, 0)); if(s != 0) Enter(2, s, 0, k, d + OUT);
     }
   if(now > d + HM(17, 0) && now <= d + HM(21, 1))                                       // opening_range and sweeps: PropLens
     {
      if(Range(PERIOD_M5, d + HM(16, 30), d + HM(17, 0), hi, lo, 4) && C(PERIOD_D1, 1) > Ema(PERIOD_D1, 50, 1)) { s = FirstOut(PERIOD_M5, hi, lo, d + HM(17, 0), d + HM(21, 0), true, false); if(s != 0) Enter(3, 1, lo, 0, d + OUT); }
      for(s = -1; s <= 1; s += 2)
        {
         bool was = false; for(int i = 1; TM(PERIOD_M5, i) >= d + HM(17, 0); i++) { bool z = s > 0 ? L(PERIOD_M5, i) < pl && C(PERIOD_M5, i) > pl : H(PERIOD_M5, i) > ph && C(PERIOD_M5, i) < ph; if(i == 1 && !z) { was = true; break; } if(i > 1 && z) { was = true; break; } }
         if(!was && b >= d + HM(17, 0) && Range(PERIOD_M5, d, now, hi, lo, 1)) Enter(4, s, s > 0 ? lo - 0.5 : hi + 0.5, 0, d + OUT);
        }
     }
   Break(8, PERIOD_M5);
   if(now > d + HM(10, 0) && now <= d + HM(13, 1) && Range(PERIOD_M5, d + HM(1, 0), d + HM(10, 0), hi, lo, 12) && hi - lo >= 0.3 * a14 && hi - lo <= 1.2 * a14)      // range_breakout, Asian range
     { s = FirstOut(PERIOD_M5, hi, lo, d + HM(10, 0), d + HM(13, 0)); if(s != 0) { Enter(38, s, s > 0 ? lo : hi, 0, d + HM(22, 0)); Enter(39, s, s > 0 ? lo : hi, 0, d + HM(22, 0)); Enter(40, s, (hi + lo) / 2, 0, d + HM(22, 0)); } }
   if(now > d + HM(13, 0) && now <= d + HM(16, 1) && Range(PERIOD_M5, d + HM(10, 0), d + HM(13, 0), hi, lo, 12) && hi - lo >= 0.15 * a14 && hi - lo <= 0.8 * a14)      // London range, with the daily trend
     { s = FirstOut(PERIOD_M5, hi, lo, d + HM(13, 0), d + HM(16, 0)); if(s != 0 && (C(PERIOD_D1, 1) > Ema(PERIOD_D1, 50, 1)) == (s > 0)) Enter(41, s, s > 0 ? lo : hi, 0, d + HM(22, 0)); }
   if(now > d + HM(17, 30) && now <= d + HM(22, 1) && Range(PERIOD_M5, d + HM(16, 30), d + HM(17, 30), hi, lo, 10))                       // initial_balance.py
     {
      int first = 0, touch = 0; for(int i = 1; TM(PERIOD_M5, i) >= d + HM(17, 30); i++) { double q = C(PERIOD_M5, i); if(q > hi || q < lo) first = i; if(H(PERIOD_M5, i) >= hi || L(PERIOD_M5, i) <= lo) touch = i; }
      if(first == 2 && ((C(PERIOD_M5, 2) > hi && c > hi) || (C(PERIOD_M5, 2) < lo && c < lo))) Enter(44, c > hi ? 1 : -1, (hi + lo) / 2, 0, d + OUT);
      if(touch == 1) { bool t = H(PERIOD_M5, 1) >= hi, v = L(PERIOD_M5, 1) <= lo; if(t && !v && c < hi && c < O(PERIOD_M5, 1)) Enter(45, -1, H(PERIOD_M5, 1) + 0.1, 0, d + OUT); if(v && !t && c > lo && c > O(PERIOD_M5, 1)) Enter(45, 1, L(PERIOD_M5, 1) - 0.1, 0, d + OUT); }
     }
   if(poc > 0 && now < d + OUT) { s = FirstOut(PERIOD_M5, vaHi, vaLo, d, d + OUT); if(s != 0) Enter(49, s, poc, 0, d + OUT); }              // d_shape
   Vwap(d, now); AsiaEq(d, now); Three(d, now);
  }

// vwap_wave.py: a balanced day's 5-minute bar reaches 2 deviations from the day's average price and closes back inside
void Vwap(const datetime d, const datetime now)
  {
   if(now < d + 3600 || now > d + HM(22, 1) || vwapTrades >= 3) return; double w = 0, p = 0, pp = 0, v = 0, sd = 0; int run = 0; double h = H(PERIOD_M5, 1), l = L(PERIOD_M5, 1), c = C(PERIOD_M5, 1), o = O(PERIOD_M5, 1);
   for(int i = iBarShift(_Symbol, PERIOD_M1, d, false); i >= 1; i--) { if(TM(PERIOD_M1, i) < d) continue; double t = (H(PERIOD_M1, i) + L(PERIOD_M1, i) + C(PERIOD_M1, i)) / 3, q = C(PERIOD_M1, i); w++; p += t; pp += t * t; v = p / w; sd = MathSqrt(MathMax(pp / w - v * v, 0)); run = q > v + 2 * sd || q < v - 2 * sd ? run + 1 : 0; if(run >= 75) return; }
   int s = h >= v + 2 * sd && c < v + 2 * sd && c < o ? -1 : l <= v - 2 * sd && c > v - 2 * sd && c > o ? 1 : 0; if(s == 0 || s * (v - c) <= 0) return; vwapTrades++; Enter(46, s, s > 0 ? l - 0.1 : h + 0.1, 0, d + OUT);
  }

// asia_eq.py: between 03:00 and 07:00 a sweep of the 24 bars to the left that fails, back toward yesterday's middle
void AsiaEq(const datetime d, const datetime now)
  {
   if(now <= d + HM(3, 0) || now > d + HM(7, 1)) return; int z = iBarShift(_Symbol, PERIOD_M5, d + HM(3, 0), false); if(TM(PERIOD_M5, z) < d + HM(3, 0)) z--; if(z < 1) return; double eq = (H(PERIOD_D1, 1) + L(PERIOD_D1, 1)) / 2; int s = O(PERIOD_M5, z) > eq ? -1 : 1, k0 = 0;
   double ref = s < 0 ? HH(PERIOD_M5, 24, z + 1) : -LL(PERIOD_M5, 24, z + 1), hs = 0, lw = 1e9, prev = 0; bool retr = false;
   for(int i = z; i >= 1; i--)
     {
      double h = s < 0 ? H(PERIOD_M5, i) : -L(PERIOD_M5, i), l = s < 0 ? L(PERIOD_M5, i) : -H(PERIOD_M5, i), c = s < 0 ? C(PERIOD_M5, i) : -C(PERIOD_M5, i);
      if(k0 == 0) { if(h > ref && c < ref) { k0 = i; hs = h; } prev = h; continue; }
      if(h > hs) return; if(retr && c < lw) { if(i == 1 && s * (eq - C(PERIOD_M5, 1)) > 0) Enter(54, s, s < 0 ? hs + 0.1 : -hs - 0.1, 0, d + OUT); return; }
      if(i < k0 - 1 && h > prev) retr = true; lw = MathMin(lw, l); prev = h;
     }
  }

// three_candle.py: yesterday's low swept and reclaimed, an hour that sweeps the hour before and closes back, a 5-minute break, in at the last opposite candle
void Three(const datetime d, const datetime now)
  {
   double pl = L(PERIOD_D1, 1), ph = H(PERIOD_D1, 1), c = C(PERIOD_M5, 1), hi, lo; if(TM(PERIOD_M5, 1) < d || threeState > 2) return;
   if(threeState == 0 && Range(PERIOD_M5, d, TM(PERIOD_M5, 0), hi, lo, 1)) { bool u = lo < pl && c > pl, v = hi > ph && c < ph; if(u && v) threeState = 9; else if(u || v) { threeState = 1; threeSide = u ? 1 : -1; threeTill = now; } return; }
   if(threeState == 1 && TM(PERIOD_M5, 0) % 3600 == 0 && TM(PERIOD_H1, 2) >= d && TM(PERIOD_H1, 1) >= threeTill - 60) { bool k = threeSide > 0 ? L(PERIOD_H1, 1) < L(PERIOD_H1, 2) && C(PERIOD_H1, 1) > L(PERIOD_H1, 2) : H(PERIOD_H1, 1) > H(PERIOD_H1, 2) && C(PERIOD_H1, 1) < H(PERIOD_H1, 2); if(k) threeState = 2; return; }
   if(threeState == 2 && (threeSide > 0 ? c > HH(PERIOD_M5, 6, 2) : c < LL(PERIOD_M5, 6, 2)))
      for(int i = 2; i <= 8; i++) { if(i == 8) { threeState = 9; break; } if(threeSide * (C(PERIOD_M5, i) - O(PERIOD_M5, i)) < 0) { threeEdge = threeSide > 0 ? H(PERIOD_M5, i) : L(PERIOD_M5, i); threeStop = threeSide > 0 ? L(PERIOD_M5, i) - 0.1 : H(PERIOD_M5, i) + 0.1; threeTill = now + 7200; threeState = 3; break; } }
  }

void Quarter(const datetime d, const datetime now)
  {
   Break(7, PERIOD_M15); double u1 = Ema(PERIOD_M15, 20, 1, 1), d1 = Ema(PERIOD_M15, 20, 1, -1), u2 = Ema(PERIOD_M15, 20, 2, 1), d2 = Ema(PERIOD_M15, 20, 2, -1), c1 = C(PERIOD_M15, 1), c2 = C(PERIOD_M15, 2);      // reels_evening.py, breakout
   if(c1 > u1 && c2 <= u2) Enter(9, 1, LL(PERIOD_M15, 10, 1)); if(c1 < d1 && c2 >= d2) Enter(9, -1, HH(PERIOD_M15, 10, 1)); if(c1 > u1) lineArm = 1; if(c1 < d1) lineArm = -1;
   if(gvz <= 0 || TM(PERIOD_M15, 1) < d || now >= d + OUT) return; double o = O(PERIOD_D1, 0), em = o * gvz / 100 * MathSqrt(1.0 / 252), hi = o + em, lo = o - em; int f1 = 0, f2 = 0, g1 = 0, g2 = 0;      // reels_dec31.py, walls
   for(int i = 1; TM(PERIOD_M15, i) >= d; i++) { double c = C(PERIOD_M15, i); if(L(PERIOD_M15, i) <= lo && c > lo) f1 = i; if(H(PERIOD_M15, i) >= hi && c < hi) f2 = i; if(c > hi) g1 = i; if(c < lo) g2 = i; }
   double k = 1.5 * Wild(PERIOD_H1, 14); if(f1 == 1) Enter(56, 1, 0, k, d + OUT); if(f2 == 1) Enter(56, -1, 0, k, d + OUT); if(g1 == 1) Enter(57, 1, 0, k, d + OUT); if(g2 == 1) Enter(57, -1, 0, k, d + OUT);
  }

void Half() { Break(59, PERIOD_M30, 2.2); Break(60, PERIOD_M30, 3.2); }                      // all_asks.py, quick +$2 and +$3 on the 30-minute breakout

// fourteen_inputs.py, cross() and arb_trades(): gold in dollars against gold in euros, pounds and yen. Back to the fair price when the gap is over 3 of its usual swings and over $0.60
double Gap(const datetime bar, const double gold)
  {
   static string g[3] = {"XAUEUR", "XAUGBP", "XAUJPY"}, f[3] = {"EURUSD", "GBPUSD", "USDJPY"}; double v[3]; int n = 0;
   for(int i = 0; i < 3; i++)
     {
      if(!SymbolSelect(g[i], true) || !SymbolSelect(f[i], true)) continue; int p = iBarShift(g[i], PERIOD_H1, bar, true), q = iBarShift(f[i], PERIOD_H1, bar, true); if(p < 0 || q < 0) continue;
      double x = iClose(g[i], PERIOD_H1, p), y = iClose(f[i], PERIOD_H1, q); if(x <= 0 || y <= 0) continue; double w = MathLog(gold / (i < 2 ? x * y : x / y)); if(MathAbs(w) < 0.01) v[n++] = w;
     }
   if(n == 0) return EMPTY_VALUE; if(n == 1) return v[0]; if(n == 2) return (v[0] + v[1]) / 2; return MathMax(MathMin(v[0], v[1]), MathMin(MathMax(v[0], v[1]), v[2]));
  }

void Arb(const datetime now)
  {
   double g[242], z[2]; for(int i = 1; i <= 242; i++) g[i - 1] = Gap(TM(PERIOD_H1, i), C(PERIOD_H1, i)); if(g[0] == EMPTY_VALUE || g[1] == EMPTY_VALUE) return;
   for(int k = 0; k < 2; k++)
     {
      double a[240]; int n = 0; double m = 0, s = 0; for(int i = k + 1; i <= k + 240; i++) if(g[i] != EMPTY_VALUE) { a[n++] = g[i]; m += g[i]; } if(n < 60) return; m /= n; for(int i = 0; i < n; i++) s += (a[i] - m) * (a[i] - m); s = MathSqrt(s / (n - 1));
      for(int i = 1; i < n; i++) { double x = a[i]; int j = i - 1; while(j >= 0 && a[j] > x) { a[j + 1] = a[j]; j--; } a[j + 1] = x; } double md = n % 2 == 1 ? a[n / 2] : (a[n / 2] + a[n / 2 - 1]) / 2; if(s <= 0) return; z[k] = (g[k] - md) / s;
     }
   if(MathAbs(z[0]) > 3 && MathAbs(z[1]) <= 3 && MathAbs(g[0]) * C(PERIOD_H1, 1) > 0.6) Enter(61, z[0] > 0 ? -1 : 1, 0, MathMax(1.5, 1.5 * Atr(PERIOD_H1, 14)), now + 4 * 3600);
  }

void Hour(const datetime now)
  {
   Arb(now);
   ENUM_TIMEFRAMES t = PERIOD_H1; Break(6, t); double o = O(t, 2), h = H(t, 2), l = L(t, 2), c = C(t, 2), body = MathAbs(c - o), rg = h - l, up = h - MathMax(o, c), lw = MathMin(o, c) - l; bool k = rg > 0 && body >= 0.05 * rg;      // candle_group.py
   if(k && lw >= 2 * body && up <= body && C(t, 5) < C(t, 6) && C(t, 4) < C(t, 5) && C(t, 3) < C(t, 4) && C(t, 1) > h) Enter(51, 1, l - 0.1, 0, now + 86400);
   if(k && up >= 2 * body && lw <= body && C(t, 5) > C(t, 6) && C(t, 4) > C(t, 5) && C(t, 3) > C(t, 4) && C(t, 1) < l) Enter(51, -1, h + 0.1, 0, now + 86400);
   int s = C(t, 1) > HH(t, 20, 2) && C(t, 2) <= HH(t, 20, 3) ? 1 : C(t, 1) < LL(t, 20, 2) && C(t, 2) >= LL(t, 20, 3) ? -1 : 0;                                                                                             // fib_ote.py
   if(s != 0) for(int i = 0; i < NFIB; i++) if(fibS[i] == 0) { fibS[i] = s; fibA[i] = s > 0 ? LL(t, 21, 1) : HH(t, 21, 1); fibB[i] = s > 0 ? H(t, 1) : L(t, 1); fibT[i] = TM(t, 0); break; }
   for(s = -1; s <= 1; s += 2)                                                            // valid_fvg.py: first touch of a gap that broke 20 bars, in the cheap half of the move
     {
      for(int g = 2; g <= 49; g++)
        {
         double top = s > 0 ? L(t, g) : -H(t, g), bot = s > 0 ? H(t, g + 2) : -L(t, g + 2), q = s > 0 ? L(t, 1) : -H(t, 1), cl = s * C(t, 1); if(bot >= top || q > top) continue;
         double pr = s > 0 ? HH(t, 20, g + 3) : -LL(t, 20, g + 3); if(MathMax(s * C(t, g), s * C(t, g + 1)) <= pr) continue; bool was = false; double A = 1e9, B = s > 0 ? H(t, g) : -L(t, g);
         for(int i = g - 1; i >= 2 && !was; i--) { was = (s > 0 ? L(t, i) : -H(t, i)) <= top; B = MathMax(B, s > 0 ? H(t, i) : -L(t, i)); } if(was || cl < bot) continue; for(int i = g; i <= g + 22; i++) A = MathMin(A, s > 0 ? L(t, i) : -H(t, i));
         if(top > A + 0.5 * (B - A) || B <= cl) continue; Enter(53, s, s > 0 ? L(t, g + 1) - 0.1 : H(t, g + 1) + 0.1, 0, now + 48 * 3600); break;
        }
     }
  }
#include "KalpaDaily.mqh"
