//+------------------------------------------------------------------+
//| KalpaExport.mq5 - Kalpa Labs A606 (1 Jan 2027)                    |
//| Read-only: writes the broker's prices to plain files for the gold |
//| brain's weekend relearn, then closes its terminal. Places no      |
//| order. Run only in the second MT5 copy (MT5 Tester), never on the |
//| live charts. Files: MQL5/Files/prices_<symbol>_<tf>.csv           |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
input string InpJobs  = "XAUUSD:M1:2026.10.01,EURUSD:H1:2026.01.01,USDJPY:H1:2026.01.01,XAGUSD:H1:2026.01.01";
input int    InpTries = 30;                // each job waits up to this many 10-second rounds for the history to load
int round_ = 0;

ENUM_TIMEFRAMES Tf(const string s) { return s == "M1" ? PERIOD_M1 : s == "M5" ? PERIOD_M5 : s == "H1" ? PERIOD_H1 : s == "D1" ? PERIOD_D1 : PERIOD_CURRENT; }

// one job: <symbol>:<tf>:<from>; true when its file is written (the bar count stayed the same for two rounds)
bool Job(const string job, int &last)
  {
   string p[]; if(StringSplit(job, ':', p) != 3) { Print("EXPORT bad job ", job); return true; }
   if(p[1] == "FIRST")                                                             // A607: how far back the broker's history goes
     {
      SymbolSelect(p[0], true); datetime f1 = (datetime)SeriesInfoInteger(p[0], PERIOD_M1, SERIES_SERVER_FIRSTDATE); MqlTick tk[];
      int n = CopyTicks(p[0], tk, COPY_TICKS_ALL, (ulong)StringToTime(p[2]) * 1000, 1);
      if(f1 == 0 && n <= 0) return false;
      PrintFormat("EXPORT %s first 1-minute bar on the server: %s; first tick on or after %s: %s", p[0], f1 > 0 ? TimeToString(f1) : "not given",
                  p[2], n > 0 ? TimeToString(tk[0].time, TIME_DATE | TIME_SECONDS) : "none yet (" + IntegerToString(GetLastError()) + ")");
      return true;
     }
   ENUM_TIMEFRAMES tf = Tf(p[1]); datetime from = StringToTime(p[2]), to = TimeCurrent() + 86400;
   if(tf == PERIOD_CURRENT || from == 0) { Print("EXPORT bad job ", job); return true; }
   SymbolSelect(p[0], true); MqlRates r[]; ArraySetAsSeries(r, false);
   int n = CopyRates(p[0], tf, from, to, r);
   if(n <= 0 || n != last) { last = n; return false; }                           // still loading: look again next round
   string name = "prices_" + p[0] + "_" + p[1] + ".csv"; int h = FileOpen(name, FILE_WRITE | FILE_TXT | FILE_ANSI);
   if(h == INVALID_HANDLE) { Print("EXPORT cannot write ", name); return true; }
   int dg = (int)SymbolInfoInteger(p[0], SYMBOL_DIGITS); FileWriteString(h, "time_server,open,high,low,close,tick_volume,spread_points\n");
   for(int i = 0; i < n; i++)
      FileWriteString(h, StringFormat("%s,%s,%s,%s,%s,%I64d,%d\n", TimeToString(r[i].time, TIME_DATE | TIME_MINUTES),
                      DoubleToString(r[i].open, dg), DoubleToString(r[i].high, dg), DoubleToString(r[i].low, dg),
                      DoubleToString(r[i].close, dg), r[i].tick_volume, r[i].spread));
   FileClose(h);
   PrintFormat("EXPORT %s %s: %d bars, %s to %s", p[0], p[1], n, TimeToString(r[0].time), TimeToString(r[n - 1].time));
   return true;
  }

string jobs[]; int lastN[]; bool done[];
int OnInit()
  {
   int k = StringSplit(InpJobs, ',', jobs); ArrayResize(lastN, k); ArrayResize(done, k);
   for(int i = 0; i < k; i++) { lastN[i] = -1; done[i] = false; }
   Print("EXPORT start: ", k, " jobs, read-only, no orders"); EventSetTimer(10); return INIT_SUCCEEDED;
  }

void OnTimer()
  {
   round_++; bool all = true;
   for(int i = 0; i < ArraySize(jobs); i++) if(!done[i]) { done[i] = Job(jobs[i], lastN[i]) || round_ >= InpTries; all = all && done[i]; }
   if(all || round_ >= InpTries + 1) { Print("EXPORT done after ", round_, " rounds"); EventKillTimer(); TerminalClose(0); }
  }
void OnTick() {}
//+------------------------------------------------------------------+
