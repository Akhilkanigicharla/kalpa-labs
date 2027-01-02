// KalpaBrain.mqh - Kalpa Labs b7, A653 (1 Jan 2027, Akhil: "I don't said anywhere fixed lot I said dynamic lot"): the gold ML brain picks the lot of each trade.
// It reads the same 103 inputs as the running bot's brain (CFinalBrainInputs.mqh, one source for test and bot), scores the trade with trees trained on the joined formula's
// own trades and every setup's (Gold4Model.mqh, research/gold_brain.py), and answers 0.5, 1 or 1.5 times the normal size. It never skips a trade: when it can't read enough, the size is normal.
#include "../phase5/EA_XAUUSD/Execution/CFinalBrainInputs.mqh"
#include "Gold4Trees.mqh"
#include "KalpaBrainFile.mqh"
input bool   InpBrain          = true;     // the ML brain picks each trade's lot, 0.5x to 1.5x (false = the same risk for every trade)
input double InpMinLotX        = 0.0;      // 0.01 lot is taken when it risks at most this many times the trade's budget (0 = always, inside the 2% limit)
input bool   InpWeekendBrain   = true;     // use the brain of the weekend relearn (kalpa_brain_lot.bin, kalpa_brain_half.bin); without a good file the one compiled in goes on
input bool   InpEuropeClock    = true;     // the broker's clock changes on Europe's dates (UTC+2 and +3); the tests' clock changes on New York's. false for a broker that follows New York
string brainSaid = ""; CBrainFile lotFile;

// A662: seconds from the broker's clock to the tests' clock (New York + 7 hours). One hour from the second to the last Sunday of March and from the last Sunday of October to the first of November, else nothing
int KSkew(const datetime t)
  {
   if(!InpEuropeClock) return 0; MqlDateTime x; TimeToStruct(t, x); if(x.mon != 3 && x.mon != 10 && x.mon != 11) return 0;
   int first = ((x.day - x.day_of_week - 1) % 7 + 7) % 7 + 1, end = first + 28 <= 31 ? first + 28 : first + 21; return (x.mon == 3 ? x.day >= first + 7 && x.day < end : x.mon == 10 ? x.day >= end : x.day < first) ? 3600 : 0;
  }

// looks for a new brain of the weekend relearn and says in the log what it did
void BrainNews(CBrainFile &f, const string file, const string &names[], const int models)
  {
   if(!InpWeekendBrain || !f.Load(file, names, models)) return; Log(f.why == "" ? "NEW BRAIN;" + file + ";made for the week of " + TimeToString(f.monday, TIME_DATE) + (f.alarm ? ";drift alarm ON" : "") : "BRAIN FILE NOT USED;" + file + ";" + f.why);
  }

bool BLoad(const string sym, const ENUM_TIMEFRAMES tf, const datetime last, const int want, SFbBars &b)
  {
   MqlRates r[]; int n = CopyRates(sym, tf, last, want, r); if(n <= 0) return false; CFbCore::Size(b, n);
   for(int i = 0; i < n; i++) { b.t[i] = (long)r[i].time + (tf == PERIOD_D1 ? 0 : KSkew(r[i].time)); b.o[i] = r[i].open; b.h[i] = r[i].high; b.l[i] = r[i].low; b.c[i] = r[i].close; b.v[i] = (double)r[i].tick_volume; b.a[i] = 0.0; } return true;
  }

double BMove(const string sym, const datetime hour, const int back)                       // another market's move over its last closed hours, in percent
  {
   if(!SymbolSelect(sym, true)) return FB_NA; MqlRates r[]; int n = CopyRates(sym, PERIOD_H1, hour, back + 1, r); if(n < back + 1 || r[0].close <= 0.0 || (long)hour - (long)r[n - 1].time > 345600) return FB_NA; return 100.0 * MathLog(r[n - 1].close / r[0].close);
  }

// the bot's own closed trades: losers in the last 3, this part's last result, averages of the last 20 (in units of each trade's own risk)
void BOwn(const long from, const long to, const long me, double &ctx[])
  {
   ctx[16] = 0.0; ctx[17] = 0.0; ctx[18] = 0.0; ctx[19] = 0.0; if(!HistorySelect(TimeCurrent() - 200 * 86400, TimeCurrent() + 60)) return; double all = 0, mine = 0; int a = 0, m = 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0 && (a < 20 || m < 20); i--)
     {
      ulong d = HistoryDealGetTicket(i); long g = HistoryDealGetInteger(d, DEAL_MAGIC); if(g < from || g > to || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue; string k = "KBR_" + IntegerToString(HistoryDealGetInteger(d, DEAL_POSITION_ID)); if(!GlobalVariableCheck(k)) continue;
      double r = (HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION)) / GlobalVariableGet(k); if(a < 3 && r < 0) ctx[16] += 1.0; if(a < 20) { all += r; a++; } if(g == me && m < 20) { if(m == 0) ctx[17] = MathMax(-1.0, MathMin(3.0, r)); mine += r; m++; }
     }
   if(a > 0) ctx[19] = all / a; if(m > 0) ctx[18] = mine / m;
  }

// how much of the normal size this trade gets. from to: the bot's own magic numbers, me: this part's
double BrainSize(const long from, const long to, const long me, const int side, const double dist)
  {
   brainSaid = "brain off"; if(!InpBrain) return 1.0; datetime t = TimeCurrent(), m0 = t - t % 60, h0 = t - t % 3600; SFbBars m1, h1; double ctx[]; ArrayResize(ctx, FB_CTX); for(int i = 0; i < FB_CTX; i++) ctx[i] = FB_NA; brainSaid = "brain: too little to read, normal size";
   if(!BLoad(_Symbol, PERIOD_M1, m0 - 60, FB_M1, m1) || !BLoad(_Symbol, PERIOD_H1, h0 - 3600, FB_H1, h1)) return 1.0;
   ctx[1] = BMove("EURUSD", h0 - 3600, 4); ctx[2] = BMove("EURUSD", h0 - 3600, 24); ctx[3] = BMove("USDJPY", h0 - 3600, 24); ctx[4] = BMove("XAGUSD", h0 - 3600, 4); ctx[5] = BMove("XAGUSD", h0 - 3600, 24);
   int f = FileOpen("kalpa_market.csv", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);      // the slow numbers the server already writes for the running bot
   if(f != INVALID_HANDLE) { string line = ""; while(!FileIsEnding(f)) { string s = FileReadString(f); if(StringLen(s) > 20) line = s; } FileClose(f); string p[]; if(StringSplit(line, ',', p) == 9) { long age = (long)TimeGMT() - (long)StringToTime(p[0]); if(age > -600 && age < 345600) for(int i = 1; i < 9; i++) if(p[i] != "nan" && p[i] != "") ctx[5 + i] = StringToDouble(p[i]); } }
   long utc = (long)TimeGMT(); utc -= utc % 60; ctx[14] = 720.0; ctx[15] = 720.0; for(int i = 0; i < ArraySize(G4_NEWS_UTC); i++) { if(G4_NEWS_UTC[i] <= utc) ctx[14] = MathMin(720.0, (utc - G4_NEWS_UTC[i]) / 3600.0); else { ctx[15] = MathMin(720.0, (G4_NEWS_UTC[i] - utc) / 3600.0); break; } }
   BOwn(from, to, me, ctx); CFbInputs q; if(!q.Build(m1, h1, ctx, side, dist, (long)m0 + KSkew(m0)) || q.k != FB_NIN) return 1.0; for(int i = 0; i < q.k; i++) if(q.nm[i] != FB_NAMES[i]) { brainSaid = "brain: inputs don't match, normal size"; return 1.0; }
   BrainNews(lotFile, "kalpa_brain_lot.bin", FB_NAMES, 1); double s = lotFile.on ? lotFile.Score(0, q.x) : CFbTrees::Score(0, q.x), x = s < FB_CUT1 ? 0.5 : s < FB_CUT2 ? 1.0 : 1.5; if(lotFile.on && lotFile.alarm) x = 1.0; brainSaid = StringFormat("brain %.1fx, score %+.3f%s", x, s, lotFile.on ? " (week of " + TimeToString(lotFile.monday, TIME_DATE) + ")" : ""); return x;
  }

// the lot of a trade (or of each of n orders that share its risk): budget x the brain's answer, never under 0.01 where the normal size would have allowed 0.01. 0 = the smallest lot is too big for the budget
double DynamicLot(const double budget, const double size, const double R, const double perDollar, const double most, const int n = 1)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), one = (R + 0.2) * perDollar * n, lot = MathFloor(budget * size / one / step + 1e-9) * step;
   double x = InpMinLotX > 0 ? InpMinLotX : (n > 1 ? 2.0 : 0.0);   // a grid that is too big gets fewer orders first; a single order is never left out for its size
   if(lot < mn - 1e-9) lot = x <= 0 || mn * one <= x * budget * MathMax(1.0, size) ? mn : 0; return NormalizeDouble(MathMin(lot, most), 2);
  }

void BrainKeep(const ulong ticket, const double R, const double lot, const double perDollar) { if(R > 0 && lot > 0) GlobalVariableSet("KBR_" + IntegerToString((long)ticket), R * lot * perDollar); }      // each trade's own risk, for BOwn
