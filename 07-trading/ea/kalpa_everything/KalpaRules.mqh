// KalpaRules.mqh - Kalpa Labs b7, A650: the rules of KalpaExtra. Each line names the Python test it was written from (07-trading/research).
ENUM_TIMEFRAMES TFs[7] = {PERIOD_M1, PERIOD_M5, PERIOD_M15, PERIOD_H1, PERIOD_H4, PERIOD_D1, PERIOD_M30};
datetime last[7];
bool     dailyDone = false, daySeen = false;
double   gvz = 0, poc = 0, vaLo = 0, vaHi = 0;
int      vwapTrades = 0, lineArm = 0, priorDone = 0, threeState = 0, threeSide = 0;
datetime lineBar = 0, threeTill = 0; double threeEdge = 0, threeStop = 0;
double   grUp[13], grDn[13]; bool grU[13], grD[13];                                  // 24 to 30: GR2 levels, 31 to 36: GR swing levels
ENUM_TIMEFRAMES grTf[13] = {PERIOD_H1, PERIOD_H1, PERIOD_H4, PERIOD_D1, PERIOD_D1, PERIOD_D1, PERIOD_D1, PERIOD_H1, PERIOD_H1, PERIOD_H4, PERIOD_H4, PERIOD_D1, PERIOD_D1};
int      grN[13] = {48, 96, 30, 2, 5, 10, 20, 3, 6, 3, 6, 2, 4};
datetime grBar[13];
#define NFIB 24
double   fibA[NFIB], fibB[NFIB]; int fibS[NFIB]; datetime fibT[NFIB];

void Names()
  {
   string s = "LAB Asian break|LAB yesterday break|LAB 24h break|PropLens range|PropLens sweep|Samir first bar|H4 break on H1|H4 break on M15|H4 break on M5|EMA channel break|EMA channel pullback|CT 7-day low|CT breakout pullback|CT five-bar low|CT MA channel|CT Bollinger|CT twenty pct|CT Elder|CT engulfing|CT RSI2|CT harami|CT Williams R|CT month end|CT MA cross|";
   s += "GR2 1h 48|GR2 1h 96|GR2 4h 30|GR2 1D 2|GR2 1D 5|GR2 1D 10|GR2 1D 20|GR 1h n3|GR 1h n6|GR 4h n3|GR 4h n6|GR 1D n2|GR 1D n4|Asia drift|Asian range|Asian range FB|Asian range TR|London range|Prior-day break|Intraday momentum|IB breakout|IB Madonna|VWAP wave|Unger|CRT|Market profile|Trade Father|Candle group|Fib OTE|Valid FVG|Asia EQ|Three candles|Vol wall fade|Vol wall follow|ATrain walls|Quick 2|Quick 3|No-arbitrage";
   string f[]; int n = StringSplit(s, '|', f); for(int i = 0; i < NRULE; i++) RName[i] = i < n ? f[i] : "none"; for(int i = 0; i < 13; i++) { grU[i] = false; grD[i] = false; grBar[i] = 0; } for(int i = 0; i < NFIB; i++) fibS[i] = 0;
  }

double O(const ENUM_TIMEFRAMES t, const int i) { return iOpen(_Symbol, t, i); }
double H(const ENUM_TIMEFRAMES t, const int i) { return iHigh(_Symbol, t, i); }
double L(const ENUM_TIMEFRAMES t, const int i) { return iLow(_Symbol, t, i); }
double C(const ENUM_TIMEFRAMES t, const int i) { return iClose(_Symbol, t, i); }
datetime TM(const ENUM_TIMEFRAMES t, const int i) { return iTime(_Symbol, t, i); }
double HH(const ENUM_TIMEFRAMES t, const int n, const int from) { return iHigh(_Symbol, t, iHighest(_Symbol, t, MODE_HIGH, n, from)); }
double LL(const ENUM_TIMEFRAMES t, const int n, const int from) { return iLow(_Symbol, t, iLowest(_Symbol, t, MODE_LOW, n, from)); }
double TR(const ENUM_TIMEFRAMES t, const int i) { double c = C(t, i + 1); return MathMax(H(t, i), c) - MathMin(L(t, i), c); }
double Atr(const ENUM_TIMEFRAMES t, const int n, const int from = 1) { double a = 0; for(int i = from; i < from + n; i++) a += TR(t, i) / n; return a; }
double Wild(const ENUM_TIMEFRAMES t, const int n) { double a = Atr(t, n, 1 + 8 * n); for(int i = 8 * n; i >= 1; i--) a += (TR(t, i) - a) / n; return a; }
double Sma(const ENUM_TIMEFRAMES t, const int n, const int from, const int what = 0) { double a = 0; for(int i = from; i < from + n; i++) a += (what == 0 ? C(t, i) : what > 0 ? H(t, i) : L(t, i)) / n; return a; }
double Ema(const ENUM_TIMEFRAMES t, const int n, const int from, const int what = 0) { int k = from + 6 * n; double a = what == 0 ? C(t, k) : what > 0 ? H(t, k) : L(t, k), q = 2.0 / (n + 1); for(int i = k - 1; i >= from; i--) a += q * ((what == 0 ? C(t, i) : what > 0 ? H(t, i) : L(t, i)) - a); return a; }

// high and low of the bars that start in [a, b); false when fewer than least
bool Range(const ENUM_TIMEFRAMES t, const datetime a, const datetime b, double &hi, double &lo, const int least)
  {
   hi = 0; lo = 1e9; int n = 0; for(int i = iBarShift(_Symbol, t, b - 1, false); i >= 0 && TM(t, i) >= a; i++) { if(TM(t, i) >= b) continue; hi = MathMax(hi, H(t, i)); lo = MathMin(lo, L(t, i)); n++; if(n > 3000) break; } return n >= least;
  }

// +1 or -1 when the bar that just closed is the first one, among the bars ending in (from, to], to close outside
int FirstOut(const ENUM_TIMEFRAMES t, const double hi, const double lo, const datetime from, const datetime to, const bool up = true, const bool dn = true)
  {
   datetime e = TM(t, 1) + PeriodSeconds(t); if(e <= from || e > to) return 0; double c = C(t, 1); int s = up && c > hi ? 1 : dn && c < lo ? -1 : 0; if(s == 0) return 0;
   for(int i = 2; TM(t, i) >= from; i++) { double q = C(t, i); if((up && q > hi) || (dn && q < lo)) return 0; } return s;
  }

int Trend4()                                                                           // one_formula.py, trend(): the state of the 20/10 H4 breakout
  {
   int c = 0; for(int i = 250; i >= 1; i--) { double q = C(PERIOD_H4, i); if(q > HH(PERIOD_H4, 20, i + 1)) c = 1; else if(q < LL(PERIOD_H4, 20, i + 1)) c = -1; else if((c == 1 && q < LL(PERIOD_H4, 10, i + 1)) || (c == -1 && q > HH(PERIOD_H4, 10, i + 1))) c = 0; } return c;
  }

void Break(const int rule, const ENUM_TIMEFRAMES t, const double goal = 0)              // one_formula.py, h4(rule, with_trend)
  {
   double c = C(t, 1); int s = c > HH(t, 20, 2) ? 1 : c < LL(t, 20, 2) ? -1 : 0; if(s != 0 && !Mine(rule) && Trend4() == s) Enter(rule, s, 0, 2 * Atr(t, 20), 0, goal);
  }

void DayReset(const datetime d)
  {
   dailyDone = TimeCurrent() > d + 7200 + 1800; vwapTrades = 0; priorDone = 0; threeState = 0; threeSide = 0; gvz = 0; vegaWay = 0; int how = FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, h = FileOpen("gold4_gate.csv", how | (MQLInfoInteger(MQL_TESTER) ? FILE_COMMON : 0)); if(h == INVALID_HANDLE && MQLInfoInteger(MQL_TESTER)) h = FileOpen("gold4_gate.csv", how);
   if(h != INVALID_HANDLE) { string q = ""; while(!FileIsEnding(h)) { string z = FileReadString(h); if(StringLen(z) > 10 && StringToTime(StringSubstr(z, 0, 10)) <= TimeCurrent()) q = z; } FileClose(h); string f[]; if(StringSplit(q, ';', f) > 3 && TimeCurrent() - StringToTime(f[0]) < 6 * 86400) { gvz = StringToDouble(f[3]); double v = ArraySize(f) > 4 ? StringToDouble(f[4]) : 0, m = C(PERIOD_D1, 1) - C(PERIOD_D1, 6); if(gvz > 0 && v > 0 && m != 0 && gvz != v) vegaWay = (gvz > v) == (m > 0) ? 1 : -1; } }
   // yesterday's time at each dollar (reel_methods.py, d_shape): most-used price, and the 70% area around it
   poc = 0; int cnt[2000]; ArrayInitialize(cnt, 0); datetime y = TM(PERIOD_D1, 1); double lo = L(PERIOD_D1, 1), hi = H(PERIOD_D1, 1); int base = (int)MathFloor(lo), all = 0, p = 0;
   for(int i = iBarShift(_Symbol, PERIOD_M1, d - 1, false); TM(PERIOD_M1, i) >= y && i < 5000; i++) { if(TM(PERIOD_M1, i) >= d) continue; int b = (int)MathFloor(C(PERIOD_M1, i)) - base; if(b >= 0 && b < 2000) { cnt[b]++; all++; } }
   if(all < 300 || hi <= lo) return; for(int b = 0; b < 2000; b++) if(cnt[b] > cnt[p]) p = b; int a = p, z = p, tot = cnt[p]; while(tot < 0.7 * all) { int up = z + 1 < 2000 ? cnt[z + 1] : -1, dn = a > 0 ? cnt[a - 1] : -1; if(up >= dn) tot += cnt[++z]; else tot += cnt[--a]; }
   double m = base + p + 0.5; if(m >= lo + (hi - lo) / 3 && m < lo + 2 * (hi - lo) / 3) { poc = m; vaLo = base + a; vaHi = base + z + 1; }
  }

// every tick: levels of the public bots (gr_rebuild2.py, gr_style_rebuild.py) and yesterday's high and low (best_bots_ideas.py)
void Levels(const bool fresh, const datetime d, const datetime now)
  {
   double a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   for(int k = 0; k < 13; k++)
     {
      ENUM_TIMEFRAMES t = grTf[k];
      if(fresh && grBar[k] != TM(t, 0))
        {
         bool first = grBar[k] == 0; grBar[k] = TM(t, 0); double c = C(t, 1), up = 0, dn = 0;
         if(k < 7) { up = HH(t, grN[k], 1) * (1 - 0.0004); dn = LL(t, grN[k], 1) * (1 + 0.0004); }
         else Swings(t, grN[k], up, dn);
         grUp[k] = up; grDn[k] = dn; grU[k] = !first && up > 0 && c < up && a < up; grD[k] = !first && dn > 0 && c > dn && b > dn;
        }
      if(grU[k] && a >= grUp[k]) { grU[k] = false; Enter(24 + k, 1, 0, k < 7 ? a * 0.005 : 10 * Wild(PERIOD_H1, 14), now + 72 * 3600); }
      if(grD[k] && b <= grDn[k]) { grD[k] = false; Enter(24 + k, -1, 0, k < 7 ? b * 0.005 : 10 * Wild(PERIOD_H1, 14), now + 72 * 3600); }
     }
   if(priorDone == 0 && now >= d + 36000) { double o = b; int i = iBarShift(_Symbol, PERIOD_M1, d + 36000, false); if(i >= 0 && TM(PERIOD_M1, i) >= d + 36000) o = O(PERIOD_M1, i); double x, y; bool was = i > 0 && Range(PERIOD_M1, d + 36000, TM(PERIOD_M1, 0), x, y, 1) && (x > H(PERIOD_D1, 1) || y < L(PERIOD_D1, 1)); priorDone = now > d + 75600 || was || o >= H(PERIOD_D1, 1) || o <= L(PERIOD_D1, 1) ? 2 : 1; }
   if(priorDone == 1 && now < d + 75600) { int s = a >= H(PERIOD_D1, 1) ? 1 : b <= L(PERIOD_D1, 1) ? -1 : 0; if(s != 0) { priorDone = 2; Enter(42, s, 0, 0.5 * Atr(PERIOD_D1, 14), d + 84600); } }
  }

// nearest of the two newest swing highs above and swing lows below that no later bar has passed, a little before the level
void Swings(const ENUM_TIMEFRAMES t, const int n, double &up, double &dn)
  {
   double c = C(t, 1), mx = H(t, 1), mn = L(t, 1); int nu = 0, nd = 0; up = 0; dn = 0;
   for(int p = 2; p < 400 && (nu < 2 || nd < 2); p++)
     {
      double h = H(t, p), l = L(t, p);
      if(h > mx) { mx = h; if(p > n && nu < 2 && iHighest(_Symbol, t, MODE_HIGH, 2 * n + 1, p - n) == p) { nu++; if(h > c && (up == 0 || h < up)) up = h; } }
      if(l < mn) { mn = l; if(p > n && nd < 2 && iLowest(_Symbol, t, MODE_LOW, 2 * n + 1, p - n) == p) { nd++; if(l < c && (dn == 0 || l > dn)) dn = l; } }
     }
   up = up * (1 - 0.0002); dn = dn * (1 + 0.0002);
  }
#include "KalpaRules2.mqh"
