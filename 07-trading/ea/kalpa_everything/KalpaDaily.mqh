// KalpaDaily.mqh - Kalpa Labs b7, A650: the 13 daily course rules (a249_playlist.py, Critical Trading; buys only, in at 02:00), and each rule's own exit.
#define D1 PERIOD_D1
double MaxC(const int n, const int from) { double a = 0; for(int i = from; i < from + n; i++) a = MathMax(a, C(D1, i)); return a; }
double MinC(const int n, const int from) { double a = 1e9; for(int i = from; i < from + n; i++) a = MathMin(a, C(D1, i)); return a; }
double Dev(const int n, const int from) { double m = Sma(D1, n, from), v = 0; for(int i = from; i < from + n; i++) v += (C(D1, i) - m) * (C(D1, i) - m); return MathSqrt(v / (n - 1)); }
double Will(const int from) { double h = HH(D1, 5, from), l = LL(D1, 5, from); return h > l ? -100 * (h - C(D1, from)) / (h - l) : -50; }
double Rsi(const int n, const int from) { double u = 0, d = 0; for(int i = from + 30 * n; i >= from; i--) { double x = C(D1, i) - C(D1, i + 1); u += (MathMax(x, 0) - u) / n; d += (MathMax(-x, 0) - d) / n; } return d > 0 ? 100 - 100 / (1 + u / d) : 100; }
double WeekHist(const int from)                                                         // MACD histogram of weekly closes
  {
   int k = from + 120; if(Bars(_Symbol, PERIOD_W1) < k + 2) return 0; double a = C(PERIOD_W1, k), b = a, g = 0; for(int i = k - 1; i >= from; i--) { double c = C(PERIOD_W1, i); a += (c - a) * 2 / 13; b += (c - b) * 2 / 27; g += (a - b - g) * 2 / 10; } return a - b - g;
  }

void Daily()
  {
   double c = C(D1, 1), o = O(D1, 1), h = H(D1, 1), l = L(D1, 1), c2 = C(D1, 2), o2 = O(D1, 2), k = 2 * Wild(D1, 14), m200 = Sma(D1, 200, 1); MqlDateTime x, y; TimeToStruct(TM(D1, 1), x); TimeToStruct(TM(D1, 0), y); bool up = c > m200;
   if(c < MinC(5, 2) && up) Enter(11, 1, 0, k);
   for(int i = 1; i <= 11; i++) { if(H(D1, i) < HH(D1, 63, i)) continue; if(c <= L(D1, i) - Atr(D1, 20, i)) Enter(12, 1, 0, k); break; }
   if(l < LL(D1, 3, 2)) Enter(13, 1, 0, k);
   bool a = up; for(int i = 1; i <= 3; i++) a = a && L(D1, i) > Sma(D1, 10, i, 1); if(a) Enter(14, 1, 0, k);
   if(c > Sma(D1, 100, 1) + 2 * Dev(100, 1) && up) Enter(15, 1, 0, k);
   if(c >= 1.1 * LL(D1, 50, 2) && up) Enter(16, 1, 0, k);
   double b2 = L(D1, 2) - Ema(D1, 13, 2), b3 = L(D1, 3) - Ema(D1, 13, 3); if(b2 < 0 && b2 > b3 && h > H(D1, 2) && WeekHist(2) > 0) Enter(17, 1, 0, k);
   if(c2 > o2 && c < o && o > c2 && c < o2) Enter(18, 1, 0, k);
   if(Rsi(2, 1) < 5) Enter(19, 1, 0, k);
   if(c2 < o2 && c > o && o > c2 && c < o2) Enter(20, 1, 0, k);
   if(Will(1) < -90 && up) Enter(21, 1, 0, k);
   if(x.mon != y.mon && up) Enter(22, 1, 0, k);
   if(Sma(D1, 50, 1) > m200 && Sma(D1, 50, 2) <= Sma(D1, 200, 2) && c > C(D1, 127)) Enter(23, 1, 0, k);
  }

// what ends each rule by itself, looked at on closed bars. The kit closes the trade only once it covers its costs
bool OwnExit(const int rule, const int side, const double entry, const datetime opened)
  {
   if(rule == 6 || rule == 7 || rule == 8 || rule == 59 || rule == 60) { ENUM_TIMEFRAMES t = rule == 6 ? PERIOD_H1 : rule == 7 ? PERIOD_M15 : rule == 8 ? PERIOD_M5 : PERIOD_M30; return side > 0 ? C(t, 1) < LL(t, 10, 2) : C(t, 1) > HH(t, 10, 2); }
   if((rule >= 24 && rule <= 36) || rule == 39)                                           // the break that fails: closed back through the entry price
     { ENUM_TIMEFRAMES t = rule == 39 ? PERIOD_M5 : rule < 31 ? PERIOD_M15 : PERIOD_H1; datetime b = TM(t, 1); return (rule == 39 ? b + 300 > opened : b <= opened && b + PeriodSeconds(t) > opened) && side * (C(t, 1) - entry) < 0; }
   if(rule < 11 || rule > 23 || TM(D1, 1) < opened - 86400 || TM(D1, 0) <= opened) return false; double c = C(D1, 1), pk = entry;
   if(rule == 11) return c > MaxC(5, 2); if(rule == 12) return c > MaxC(2, 2); if(rule == 13) return H(D1, 1) > HH(D1, 3, 2); if(rule == 14) { for(int i = 1; i <= 3; i++) if(H(D1, i) >= Sma(D1, 10, i, -1)) return false; return true; }
   if(rule == 15) return c < Sma(D1, 100, 1) - Dev(100, 1); if(rule == 16) return c <= 0.9 * HH(D1, 50, 2); if(rule == 21) return Will(1) > -20; if(rule != 17 && rule != 23) return c > H(D1, 2);
   for(int i = 1; TM(D1, i) + 86400 > opened && i < 400; i++) pk = MathMax(pk, C(D1, i)); if(c <= 0.9 * pk || (rule == 17 && c >= 1.15 * entry)) return true; return rule == 23 && Sma(D1, 50, 1) < Sma(D1, 200, 1);
  }
