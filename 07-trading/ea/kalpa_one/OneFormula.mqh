// OneFormula.mqh - Kalpa Labs b7, A659: the joined formula's four signals (research/gold3s.py, all_asks.py), each played four ways: alone, as a grid, as a martingale, as a hedge.
//  ASIA  first M5 close outside the 00-08 range, with the 20-day trend, stop on the other side, over at 22:00
//  H4    close beyond 20 bars, stop 2 ATR, over after a close beyond 10 bars; buys only while real yields or the dollar fall (gate file)
//  MS    buy on the first two trading days of a month, 08:00 to 22:00
//  FIVE  first touch beyond 5 days, stop 1.5 daily ATR, goal 2R
// Line for line the signals of ea/kalpa_gold4/KalpaGold4.mq5; ea/mql_check/one_check.py sets every trade of both beside each other.
input group "The joined formula"
input double InpFormulaRisk    = 0.50;     // % of equity for a trade of size 1, before the part's share, a calm or wild month and the brain
input double InpW_ASIA = 0.3886, InpW_H4 = 0.4822, InpW_MS = 1.4649, InpW_FIVE = 0.6643;      // each part's share, set each January from closed results
input double InpMedianAtrPct   = 0.013588; // gold's usual daily range for the year
input string InpGateFile       = "gold4_gate.csv"; // date;real_yield_falling;dollar_falling
input int    InpGateMaxDays    = 5;        // an older gate file counts as "no": H4 buys wait
string   FName[4] = {"ASIA", "H4", "MS", "FIVE"}, FWay[4] = {"", " grid", " double", " hedge"};
datetime msDay = 0, fiveUpDay = 0, fiveDnDay = 0, asiaDay = 0, fiveBar = 0; int fiveWait = 0; bool dayStartedLate = true;      // until the first tick after the start has marked touches that are already old

double DayAtr(const int n = 20)
  {
   double a = 0; for(int i = 1; i <= n; i++) { double c = iClose(_Symbol, PERIOD_D1, i + 1); a += MathMax(iHigh(_Symbol, PERIOD_D1, i), c) - MathMin(iLow(_Symbol, PERIOD_D1, i), c); } return a / n;
  }

void Signal(const int part, const int side, const double stop, const double dist, const double goalR)
  {
   double c1 = iClose(_Symbol, PERIOD_D1, 1), share = part == 0 ? InpW_ASIA : part == 1 ? InpW_H4 : part == 2 ? InpW_MS : InpW_FIVE, scale = InpMedianAtrPct > 0 && c1 > 0 ? MathMin(1.5, MathMax(0.5, InpMedianAtrPct / (DayAtr() / c1))) : 1.0;
   for(int way = 0; way < 4; way++) { if(way == 1 && InpGridFollows && InpGridWay == 2) continue; SWant w = Want(10 * way + part, side, stop, dist, InpFormulaRisk * share * scale); w.goalR = way == 3 ? 0 : goalR; if(way == 1) w.orders = InpGridOrders; if(way == 3) { w.both = true; w.units = 6; } Open(w); }
  }

// the last day's line that had been written by now; in MetaTrader's tester the file is a dated history (mql_check/gate_history.py makes it), in the terminals' common folder or in the test agent's own MQL5/Files
bool Gate()
  {
   int how = FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE, h = FileOpen(InpGateFile, how | (MQLInfoInteger(MQL_TESTER) ? FILE_COMMON : 0)); if(h == INVALID_HANDLE && MQLInfoInteger(MQL_TESTER)) h = FileOpen(InpGateFile, how);
   static bool told = false; if(h == INVALID_HANDLE) { if(!told) { told = true; Log("GATE file not found: H4 buys wait"); } return false; } string at = ""; while(!FileIsEnding(h)) { string s = FileReadString(h); if(StringLen(s) > 10 && StringToTime(StringSubstr(s, 0, 10)) <= TimeCurrent()) at = s; } FileClose(h); if(!told) { told = true; Log("GATE file found"); }
   string f[]; if(StringSplit(at, ';', f) < 3) return false; if(TimeCurrent() - StringToTime(f[0]) > InpGateMaxDays * 86400) { Log("GATE file is old: H4 buys wait"); return false; } return StringToInteger(f[1]) > 0 || StringToInteger(f[2]) > 0;
  }

bool FormulaEnd(const int part, const int side, const datetime opened)
  {
   if(part == 0 || part == 2) return TimeCurrent() >= opened - opened % 86400 + 22 * 3600 - KSkew(opened); if(part != 1) return false;
   for(int i = 1; i < 400; i++)                                                                                        // any H4 close since the entry beyond its last 10 bars
     {
      if(iTime(_Symbol, PERIOD_H4, i) + 4 * 3600 <= opened) break; double c = iClose(_Symbol, PERIOD_H4, i); if(side > 0 && c < iLow(_Symbol, PERIOD_H4, iLowest(_Symbol, PERIOD_H4, MODE_LOW, 10, i + 1))) return true; if(side < 0 && c > iHigh(_Symbol, PERIOD_H4, iHighest(_Symbol, PERIOD_H4, MODE_HIGH, 10, i + 1))) return true;
     } return false;
  }

void Asia(const datetime d)
  {
   datetime b = iTime(_Symbol, PERIOD_M5, 1); if(asiaDay == d || b < d + 8 * 3600 || b >= d + 16 * 3600) return; double H1 = 0, L1 = 1e9; int n = 0, a = iBarShift(_Symbol, PERIOD_M5, d, false), z = iBarShift(_Symbol, PERIOD_M5, d + 8 * 3600 - 1, false);
   for(int i = z; i <= a; i++) { datetime t = iTime(_Symbol, PERIOD_M5, i); if(t < d || t >= d + 8 * 3600) continue; H1 = MathMax(H1, iHigh(_Symbol, PERIOD_M5, i)); L1 = MathMin(L1, iLow(_Symbol, PERIOD_M5, i)); n++; }
   if(n < 12 || H1 - L1 < 1.5) return; double c = iClose(_Symbol, PERIOD_M5, 1); int s = c > H1 ? 1 : c < L1 ? -1 : 0; if(s == 0) return;
   asiaDay = d; for(int i = 2; iTime(_Symbol, PERIOD_M5, i) >= d + 8 * 3600; i++) { double q = iClose(_Symbol, PERIOD_M5, i); if(q > H1 || q < L1) return; }      // only the first close outside counts, also after a restart
   double ma = 0; for(int i = 1; i <= 20; i++) ma += iClose(_Symbol, PERIOD_D1, i) / 20; if((iClose(_Symbol, PERIOD_D1, 1) > ma ? 1 : -1) != s) return; Signal(0, s, s > 0 ? L1 : H1, 0, 0);
  }

void FourHours()
  {
   double c = iClose(_Symbol, PERIOD_H4, 1), U = iHigh(_Symbol, PERIOD_H4, iHighest(_Symbol, PERIOD_H4, MODE_HIGH, 20, 2)), D = iLow(_Symbol, PERIOD_H4, iLowest(_Symbol, PERIOD_H4, MODE_LOW, 20, 2)), a = 0; int s = c > U ? 1 : c < D ? -1 : 0; if(s == 0) return;
   for(int i = 1; i <= 20; i++) { double p = iClose(_Symbol, PERIOD_H4, i + 1); a += (MathMax(iHigh(_Symbol, PERIOD_H4, i), p) - MathMin(iLow(_Symbol, PERIOD_H4, i), p)) / 20; } if(s > 0 && !Gate()) { Log("NOT TAKEN;formula;H4;buy;yields and dollar not falling"); return; } Signal(1, s, 0, 2 * a, 0);
  }

void MonthStart(const datetime d)
  {
   datetime at = d + 8 * 3600 - KSkew(d); if(msDay == d || TimeCurrent() < at) return; msDay = d; if(TimeCurrent() > at + 900) return;      // started late: not today
   MqlDateTime x; TimeToStruct(d, x); int n = 1; for(int i = 1; i < 6; i++) { MqlDateTime y; TimeToStruct(iTime(_Symbol, PERIOD_D1, i), y); if(y.mon != x.mon) break; if(y.day_of_week > 0 && y.day_of_week < 6) n++; } if(n <= 2) Signal(2, 1, 0, iHigh(_Symbol, PERIOD_D1, 1) - iLow(_Symbol, PERIOD_D1, 1), 0);
  }

void FiveDays(const datetime d)
  {
   datetime m1 = iTime(_Symbol, PERIOD_M1, 0); if(fiveWait != 0) { if(m1 > fiveBar) { int s = fiveWait; fiveWait = 0; Signal(3, s, 0, 1.5 * DayAtr(), 2.0); } return; }
   double U = iHigh(_Symbol, PERIOD_D1, iHighest(_Symbol, PERIOD_D1, MODE_HIGH, 5, 1)), D = iLow(_Symbol, PERIOD_D1, iLowest(_Symbol, PERIOD_D1, MODE_LOW, 5, 1)), b = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   bool late = dayStartedLate; if(fiveUpDay != d && iHigh(_Symbol, PERIOD_D1, 0) > U) { fiveUpDay = d; if(b > U && !late) { fiveWait = 1; fiveBar = m1; } } else if(fiveDnDay != d && iLow(_Symbol, PERIOD_D1, 0) < D) { fiveDnDay = d; if(b < D && !late) { fiveWait = -1; fiveBar = m1; } }
  }
