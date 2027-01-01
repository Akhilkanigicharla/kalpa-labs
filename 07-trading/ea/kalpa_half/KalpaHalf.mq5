//+------------------------------------------------------------------+
//| KalpaHalf.mq5 - Kalpa Labs b7, A657 (1 Jan 2027)                  |
//| The half-hour part of the version for about 10 trades a day:      |
//| every half hour the brain scores a buy and a sell, and the better |
//| side goes in when its chance to end above zero is among the best  |
//| of the last two years and its expected result is above zero.      |
//| Stop 2 times the hourly range. Akhil's stop steps on every trade, |
//| no target, and after 1,440 minutes of trading it closes only in   |
//| profit: only the stop closes a loser. The brain picks the lot.    |
//| Runs beside KalpaGold4 (formula and grid); 2% open risk over all. |
//| Clock = the broker's server time = New York + 7 hours.            |
//| Simulated, it LOST in 2022 to 2024. Demo only. Not investment     |
//| advice.                                                           |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
#define KIT_MAGIC  770900                  // magic = 770900 + the half hour of the day, 0 to 47
#define KIT_FROM   770400                  // the formula and the grid count in the day's 15 too
#define KIT_TO     770599
#define KIT_LOG    "kalpa_half_log.csv"
#define KIT_OWNDAY true
#include "../kalpa_everything/KalpaKit.mqh"
#include "HalfCuts.mqh"
#include "HalfPapers.mqh"
#include "HalfTrees.mqh"

input int InpAsked = 30;                   // trades a day asked of this bot: 30 comes nearest to 10 real trades a day with the formula and the grid; 10 is the 67% version (about 5 a day)
input bool InpLogInputs = false;             // write every input of the brain in the log (for checks)
datetime slotNow = 0;                      // the half hour that was already looked at
int      ask_ = -1;                        // which line of HalfCuts.mqh

int OnInit()
  {
   int r = KitInit(); if(r != INIT_SUCCEEDED) return r; if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0) { Alert("KalpaHalf: not gold"); return INIT_FAILED; }
   for(int i = 0; i < ArraySize(HF_ASKED); i++) if(HF_ASKED[i] == InpAsked) ask_ = i; if(ask_ < 0) { Alert("KalpaHalf: InpAsked must be 10, 15, 20 or 30"); return INIT_PARAMETERS_INCORRECT; }
   if(kAcct == 1) KalpaReady();                                                  // A604: the start line needs ask_
   for(int i = 0; i < 48; i++) RName[i] = StringFormat("half hour %02d:%02d", i / 2, i % 2 * 30);
   return INIT_SUCCEEDED;
  }

bool OwnExit(const int rule, const int side, const double entry, const datetime opened) { return iBarShift(_Symbol, PERIOD_M1, opened, false) >= 1440; }

// what the brain knows of other markets, yields, positions and news, as in KalpaBrain.mqh; it has no memory of its own trades
void Outside(const datetime h0, double &ctx[])
  {
   ArrayResize(ctx, FB_CTX); for(int i = 0; i < FB_CTX; i++) ctx[i] = FB_NA; ctx[1] = BMove("EURUSD", h0 - 3600, 4); ctx[2] = BMove("EURUSD", h0 - 3600, 24); ctx[3] = BMove("USDJPY", h0 - 3600, 24); ctx[4] = BMove("XAGUSD", h0 - 3600, 4); ctx[5] = BMove("XAGUSD", h0 - 3600, 24);
   int f = FileOpen("kalpa_market.csv", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(f != INVALID_HANDLE) { string line = ""; while(!FileIsEnding(f)) { string s = FileReadString(f); if(StringLen(s) > 20) line = s; } FileClose(f); string p[]; if(StringSplit(line, ',', p) == 9) { long age = (long)TimeGMT() - (long)StringToTime(p[0]); if(age > -600 && age < 345600) for(int i = 1; i < 9; i++) if(p[i] != "nan" && p[i] != "") ctx[5 + i] = StringToDouble(p[i]); } }
   long utc = (long)TimeGMT(); utc -= utc % 60; ctx[14] = 720.0; ctx[15] = 720.0; for(int i = 0; i < ArraySize(G4_NEWS_UTC); i++) { if(G4_NEWS_UTC[i] <= utc) ctx[14] = MathMin(720.0, (utc - G4_NEWS_UTC[i]) / 3600.0); else { ctx[15] = MathMin(720.0, (G4_NEWS_UTC[i] - utc) / 3600.0); break; } }
  }

// the hourly range as the test has it: a running average of 14 true ranges that remembers (Wilder)
double HourRange(const SFbBars &h)
  {
   double a = h.h[0] - h.l[0]; for(int i = 1; i < h.n; i++) { double tr = MathMax(h.h[i], h.c[i - 1]) - MathMin(h.l[i], h.c[i - 1]); a += (tr - a) / 14.0; } return a;
  }

// the brain's two answers for one side: the chance to end above zero, and the expected result in risks
bool Ask(const int side, const SFbBars &m1, const SFbBars &h1, const double &ctx[], CPapers &p, const double dist, const datetime t, double &chance, double &gain)
  {
   CFbInputs q; if(!q.Build(m1, h1, ctx, side, dist, (long)t)) return false; double x[]; ArrayResize(x, HF_NIN); int j = 0;
   for(int i = 0; i < HF_NIN; i++)
     {
      if(StringFind(HF_NAMES[i], "p_") == 0) { x[i] = PaperSide(p, HF_NAMES[i], side); continue; } while(j < q.k && q.nm[j] != HF_NAMES[i]) j++; if(j >= q.k) { Log("the brain's inputs don't match"); return false; } x[i] = q.x[j];
     }
   if(InpLogInputs) { string a = ""; for(int i = 0; i < HF_NIN; i++) a += x[i] <= -1e299 ? "nan," : StringFormat("%.9g,", x[i]); Log("INPUTS;" + IntegerToString((long)t) + ";" + IntegerToString(side) + ";" + a); }
   chance = 0; gain = 0; for(int i = 0; i < 5; i++) { chance += 1.0 / (1.0 + MathExp(-CHfTrees::Score(i, x))) / 5.0; gain += CHfTrees::Score(5 + i, x) / 5.0; } return true;
  }

void Look(const datetime t)
  {
   int slot = (int)(t % 86400 / 1800); datetime h0 = t - t % 3600; SFbBars m1, h1, d1; double ctx[]; if(!BLoad(_Symbol, PERIOD_M1, t - 60, FB_M1, m1) || !BLoad(_Symbol, PERIOD_H1, h0 - 3600, FB_H1, h1) || !BLoad(_Symbol, PERIOD_D1, t - t % 86400 - 86400, 400, d1)) { Log("SEEN;" + RName[slot] + ";prices not ready"); return; }
   Outside(h0, ctx); CPapers p; if(!p.Build(m1, d1, (long)t, ctx[6])) { Log("SEEN;" + RName[slot] + ";too little history"); return; } double dist = MathMax(2.0 * HourRange(h1), 1.5), c1, g1, c2, g2; if(!Ask(1, m1, h1, ctx, p, dist, t, c1, g1) || !Ask(-1, m1, h1, ctx, p, dist, t, c2, g2)) { Log("SEEN;" + RName[slot] + ";too little history"); return; }
   double v1 = g1 > 0 ? c1 : -1, v2 = g2 > 0 ? c2 : -1; int s = v1 >= v2 ? 1 : -1; double v = MathMax(v1, v2), g = s > 0 ? g1 : g2, size = g < HF_LOW[ask_] ? 0.5 : g < HF_HIGH[ask_] ? 1.0 : 1.5; bool go = v >= HF_CUT[ask_] && v > -1;
   Log(StringFormat("SEEN;%s;%lld;stop %.4f;buy %.6f %.6f;sell %.6f %.6f;%s", RName[slot], (long)t, dist, c1, g1, c2, g2, go ? StringFormat("%s %.1fx", s > 0 ? "BUY" : "SELL", size) : "no trade")); if(go) Enter(slot, s, 0, dist, 0, 0, size);
  }

void KalpaReady() { if(ask_ >= 0) PrintFormat("KalpaHalf start: asked for %d trades a day, least chance %.4f, slow trend %.6f +/- %.6f", InpAsked, HF_CUT[ask_], HF_TREND_MEAN, HF_TREND_SD); }

void OnTick()
  {
   if(kAcct != 1) return;                                                          // A604
   datetime d = iTime(_Symbol, PERIOD_D1, 0), t = iTime(_Symbol, PERIOD_M1, 0); if(d == 0 || t == 0 || Bars(_Symbol, PERIOD_D1) < 130 || Bars(_Symbol, PERIOD_H1) < 800) return; if(d != dayNow) NewDay(d); static datetime five = 0; datetime m5 = iTime(_Symbol, PERIOD_M5, 0); Manage(m5 != five); five = m5;
   MqlDateTime x; TimeToStruct(TimeCurrent(), x); if(x.day_of_week == 0 || x.day_of_week == 6) return; datetime slot = t - t % 1800; if(slot == slotNow) return;
   if(t - slot >= 300) { slotNow = slot; return; }                                         // started late in this half hour: the next one
   if(SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID) > InpMaxSpread) return; slotNow = slot; Look(t);
  }
//+------------------------------------------------------------------+
