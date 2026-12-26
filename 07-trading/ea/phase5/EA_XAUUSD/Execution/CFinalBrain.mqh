//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - final brain (A593, v2.7, 25 Dec 2026)  |
//| File: Execution/CFinalBrain.mqh                                  |
//| Akhil, 25 Dec: "add everything in this final brain", "in sync    |
//| market movies", "orderflow and fvp order block and everything a  |
//| quant can think of", "Install all". DEMO ONLY.                   |
//| At every order it reads the live market again (gold, EURUSD,     |
//| USDJPY, silver, the news list, the server's kalpa_market.csv and |
//| the bot's own closed trades), and sets                           |
//|  - the lot: 0.5x to 1.5x, or up to 3x for its best 1% when       |
//|    inp_FbSizeMax allows (2% open-risk cap and day stop still on),|
//|  - the trail: Akhil's steps, or wider steps. BOTH move the stop  |
//|    to entry + costs at +0.5R and only ever up.                   |
//| It never skips a trade. If it cannot read enough, the trade goes |
//| at the normal lot with Akhil's steps. Every trade is written     |
//| with all inputs to kalpa_brain_log.csv for the weekly retrain.   |
//+------------------------------------------------------------------+
#ifndef KALPA_FINALBRAIN_MQH
#define KALPA_FINALBRAIN_MQH

#include "../Core/CClock.mqh"
#include "CFinalBrainInputs.mqh"
#include "CFinalBrainTrees.mqh"

input int    inp_FinalBrain = 0;       // A593 (v2.7): 1 = the final brain sets each mix trade's lot and trailing steps (0 = v2.6b)
input double inp_FbSizeMax  = 1.5;     // A593: largest lot multiplier the final brain may use (1.0-3.0)
input bool   inp_FbWiderSteps = false; // A594: false = every trade trails with Akhil's steps (his rule); true lets the brain pick the wider steps

#define FB_FILE "kalpa_market.csv"      // written by ea/cloud/market_feed.py: made_utc,vix,vix_chg,us10_chg,real,real_chg,cot_net,cot_chg,tone
#define FB_LOG  "kalpa_brain_log.csv"
#define FB_MAXAGE 345600                // the slow numbers are used up to 4 days old (a long weekend), then count as not known

//--- the mix engine's strategy number (order comment "m23|...") of each setup in FB_SETUPS, in the same order; tests/test_final_brain.py checks it
const int FB_INDEX[] = {23, 21, 24, 12, 22, 30, 25, 26, 28, 27, 32, 29, 31};

class CFinalBrain
{
   static double m_mult;                                                       // last multiplier, for the smallest-lot rule in Lot()

   static bool Load(const string sym, ENUM_TIMEFRAMES tf, datetime last, int want, long off, SFbBars &b)
   {
      MqlRates r[]; int n = CopyRates(sym, tf, last, want, r); if(n <= 0) return false;
      CFbCore::Size(b, n);
      for(int i = 0; i < n; i++) { b.t[i] = (long)r[i].time + off; b.o[i] = r[i].open; b.h[i] = r[i].high; b.l[i] = r[i].low; b.c[i] = r[i].close; b.v[i] = (double)r[i].tick_volume; b.a[i] = 0.0; }
      return true;
   }

   //--- log move of another market over the last `back` closed hours, in percent
   static double Move(const string sym, datetime last_hour, int back)
   {
      if(!SymbolSelect(sym, true)) return FB_NA;
      MqlRates r[]; int n = CopyRates(sym, PERIOD_H1, last_hour, back + 1, r);
      if(n < back + 1 || r[0].close <= 0.0 || r[n - 1].close <= 0.0 || (long)last_hour - (long)r[n - 1].time > FB_MAXAGE) return FB_NA;
      return 100.0 * MathLog(r[n - 1].close / r[0].close);
   }

   static void Slow(double &ctx[])
   {
      int h = FileOpen(FB_FILE, FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE); if(h == INVALID_HANDLE) return;
      string line = ""; while(!FileIsEnding(h)) { string s = FileReadString(h); if(StringLen(s) > 20) line = s; }
      FileClose(h); string p[]; if(StringSplit(line, StringGetCharacter(",", 0), p) != 9) return;
      long age = (long)TimeGMT() - (long)StringToTime(p[0]); if(age < -600 || age > FB_MAXAGE) return;
      for(int i = 1; i < 9; i++) if(p[i] != "nan" && p[i] != "") ctx[5 + i] = StringToDouble(p[i]);
   }

   //--- the account's own closed mix trades before t: losses in the last 3, this setup's last result, averages of the last 20
   static void Own(int code, datetime t, double &ctx[])
   {
      ctx[16] = 0.0; ctx[17] = 0.0; ctx[18] = 0.0; ctx[19] = 0.0; if(!HistorySelect(t - 400 * 86400, t)) return;
      long pid[]; double pnl[], risk[]; int six[]; bool shut[]; int np = 0; long order[]; int no = 0;
      for(int d = 0; d < HistoryDealsTotal(); d++)
      {
         ulong k = HistoryDealGetTicket(d); if(k == 0 || HistoryDealGetString(k, DEAL_SYMBOL) != EA_SYMBOL) continue;
         long id = HistoryDealGetInteger(k, DEAL_POSITION_ID), en = HistoryDealGetInteger(k, DEAL_ENTRY); int q = np - 1; while(q >= 0 && pid[q] != id) q--;
         if(en == DEAL_ENTRY_IN)
         {
            string s[]; if(q >= 0 || StringSplit(HistoryDealGetString(k, DEAL_COMMENT), StringGetCharacter("|", 0), s) < 2 || StringSubstr(s[0], 0, 1) != "m") continue;
            q = np++; ArrayResize(pid, np); ArrayResize(pnl, np); ArrayResize(risk, np); ArrayResize(six, np); ArrayResize(shut, np);
            pid[q] = id; pnl[q] = 0.0; six[q] = (int)StringToInteger(StringSubstr(s[0], 1)); risk[q] = StringToDouble(s[1]); shut[q] = false;
         }
         if(q < 0) continue;
         pnl[q] += HistoryDealGetDouble(k, DEAL_PROFIT) + HistoryDealGetDouble(k, DEAL_SWAP) + HistoryDealGetDouble(k, DEAL_COMMISSION);
         if((en == DEAL_ENTRY_OUT || en == DEAL_ENTRY_OUT_BY) && !shut[q] && !PositionSelectByTicket((ulong)id)) { shut[q] = true; no++; ArrayResize(order, no); order[no - 1] = q; }
      }
      double all = 0.0, mine = 0.0; int a = 0, m = 0;
      for(int i = no - 1; i >= 0; i--)
      {
         int q = (int)order[i]; if(risk[q] <= 0.0) continue;
         double r = pnl[q] / risk[q]; if(a < 3 && r < 0.0) ctx[16] += 1.0;
         if(a < 20) { all += r; a++; }
         if(six[q] == FB_INDEX[code] && m < 20) { if(m == 0) ctx[17] = MathMax(-1.0, MathMin(3.0, r)); mine += r; m++; }
      }
      if(a > 0) ctx[19] = all / a;
      if(m > 0) ctx[18] = mine / m;
   }

   //--- all inputs at broker time t for a trade of setup `name`; false = not enough to decide
   static bool Read(const string name, int side, datetime t, double dist, CFbInputs &f, string &why)
   {
      string s[]; int code = -1; StringSplit(FB_SETUPS, StringGetCharacter("|", 0), s); for(int i = 0; i < ArraySize(s); i++) if(s[i] == name) code = i;
      if(code < 0) { why = "setup not in the training"; return false; }
      long off = (long)CClock::ResearchTime(t) - (long)t; datetime m0 = (datetime)((long)t - (long)t % 60), h0 = (datetime)((long)t - (long)t % 3600);
      SFbBars m1, h1; if(!Load(EA_SYMBOL, PERIOD_M1, m0 - 60, FB_M1, off, m1) || !Load(EA_SYMBOL, PERIOD_H1, h0 - 3600, FB_H1, off, h1)) { why = "no price history"; return false; }
      double ctx[]; ArrayResize(ctx, FB_CTX); for(int i = 0; i < FB_CTX; i++) ctx[i] = FB_NA;
      ctx[0] = code; ctx[1] = Move("EURUSD", h0 - 3600, 4); ctx[2] = Move("EURUSD", h0 - 3600, 24); ctx[3] = Move("USDJPY", h0 - 3600, 24); ctx[4] = Move("XAGUSD", h0 - 3600, 4); ctx[5] = Move("XAGUSD", h0 - 3600, 24);
      Slow(ctx); long utc = (long)m0 - CClock::BrokerOffset(); ctx[14] = 720.0; ctx[15] = 720.0;
      for(int i = 0; i < ArraySize(MLG_NEWS_UTC); i++)
      { if(MLG_NEWS_UTC[i] <= utc) ctx[14] = MathMin(720.0, (utc - MLG_NEWS_UTC[i]) / 3600.0); else { ctx[15] = MathMin(720.0, (MLG_NEWS_UTC[i] - utc) / 3600.0); break; } }
      Own(code, t, ctx);
      if(!f.Build(m1, h1, ctx, side, dist, (long)m0 + off)) { why = StringFormat("too little price history (%d minutes, %d hours)", m1.n, h1.n); return false; }
      if(f.k != FB_NIN) { why = "model and inputs do not match"; return false; }
      for(int i = 0; i < f.k; i++) if(f.nm[i] != FB_NAMES[i]) { why = "model and inputs do not match: " + f.nm[i]; return false; }
      return true;
   }

   //--- one line a trade for the weekly retrain: what the brain saw, plus the live tick counts and the book if the broker sends one
   static void Log(ulong ticket, const string name, int side, datetime t, double open, double dist, int style, const double &sc[], const CFbInputs &f)
   {
      MqlTick tk[]; int n = CopyTicks(EA_SYMBOL, tk, COPY_TICKS_INFO, ((ulong)t - 900) * 1000, 20000), up = 0, dn = 0;
      for(int i = 1; i < n; i++) { double d = (tk[i].bid + tk[i].ask) - (tk[i - 1].bid + tk[i - 1].ask); if(d > 0.0) up++; else if(d < 0.0) dn++; }
      MqlBookInfo bk[]; double bid = 0.0, ask = 0.0; bool book = MarketBookGet(EA_SYMBOL, bk);
      if(book) for(int i = 0; i < ArraySize(bk); i++) { if(bk[i].type == BOOK_TYPE_BUY) bid += (double)bk[i].volume; else if(bk[i].type == BOOK_TYPE_SELL) ask += (double)bk[i].volume; }
      bool fresh = !FileIsExist(FB_LOG); int h = FileOpen(FB_LOG, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return;
      FileSeek(h, 0, SEEK_END); string s = "ticket,setup,side,broker_time,utc_offset,open,stop_dist,lots,spread,trail,score_his,score_wide,score_winners,ticks_up,ticks_down,book_bid,book_ask";
      if(fresh) { for(int i = 0; i < f.k; i++) s += "," + f.nm[i]; FileWriteString(h, s + "\r\n"); }
      s = StringFormat("%I64u,%s,%d,%I64d,%I64d,%.2f,%.2f,%.2f,%.2f,%d,%.5f,%.5f,%.5f,%d,%d,%.0f,%.0f", ticket, name, side, (long)t, CClock::BrokerOffset(), open, dist, PositionGetDouble(POSITION_VOLUME),
                       SymbolInfoInteger(EA_SYMBOL, SYMBOL_SPREAD) * _Point, style, sc[0], sc[1], sc[2], up, dn, bid, ask);
      for(int i = 0; i < f.k; i++) s += (f.x[i] <= -1e299) ? "," : StringFormat(",%.6g", f.x[i]);
      FileWriteString(h, s + "\r\n"); FileClose(h);
   }

public:
   //--- once at start: other markets in view, book asked for, and one line in the log about what is live
   static void Start()
   {
      if(inp_FinalBrain != 1) return;
      bool e = SymbolSelect("EURUSD", true), j = SymbolSelect("USDJPY", true), g = SymbolSelect("XAGUSD", true), b = MarketBookAdd(EA_SYMBOL); double ctx[]; ArrayResize(ctx, FB_CTX); ArrayInitialize(ctx, FB_NA); Slow(ctx);
      MqlRates r[]; int m = CopyRates(EA_SYMBOL, PERIOD_M1, 0, FB_M1, r), h = CopyRates(EA_SYMBOL, PERIOD_H1, 0, FB_H1, r);
      Logger.Info("MIX", StringFormat("final brain on: %d inputs, %d trees x 3, lot up to %.1fx, EURUSD=%d USDJPY=%d XAGUSD=%d, market depth=%d, slow file %s, history %d minutes %d hours",
                  FB_NIN, FB_NTREES, inp_FbSizeMax, e, j, g, b, (ctx[6] > -1e299) ? "read" : "missing", m, h));
   }

   //--- lot multiplier for a new trade (side +1 buy, -1 sell; dist = stop distance)
   static double Mult(const string name, int side, double dist)
   {
      m_mult = 1.0; if(side == 0 || dist <= 0.0) return 1.0;
      CFbInputs f; string why = ""; double cap = MathMax(1.0, MathMin(3.0, inp_FbSizeMax));
      if(Read(name, side, TimeCurrent(), dist, f, why))
      {
         double a = CFbTrees::Score(0, f.x), w = CFbTrees::Score(1, f.x), s = MathMax(a, w);
         m_mult = (s < FB_CUT1) ? 0.5 : (s < FB_CUT2) ? 1.0 : (s < FB_CUT3) ? 1.5 : (s < FB_CUT4) ? 2.0 : 3.0; m_mult = MathMin(m_mult, cap); why = StringFormat("score %+.3f, winners-only view %+.3f", s, CFbTrees::Score(2, f.x));
      }
      Logger.Info("MIX", StringFormat("final brain: %s %s lot x%.2f (%s)", name, side > 0 ? "BUY" : "SELL", m_mult, why)); return m_mult;
   }

   //--- a trade the brain makes smaller still trades 0.01 lot where the normal size would have (nothing is skipped by the brain)
   static double KeepMin() { double k = (inp_FinalBrain == 1 && m_mult < 1.0) ? 1.0 / m_mult : 1.0; m_mult = 1.0; return k; }

   //--- trailing steps of an open trade: 1 = Akhil's, 2 = wider. Decided once from what was known when it opened, then kept.
   static int Style(ulong ticket, const string name, int side, datetime t, double open, double dist)
   {
      string gv = StringFormat("kfb_%I64u", ticket); if(GlobalVariableCheck(gv)) return (GlobalVariableGet(gv) > 1.5) ? 2 : 1;
      CFbInputs f; string why = ""; int pick = 1; double sc[3] = {0.0, 0.0, 0.0}; bool ok = Read(name, side, t, dist, f, why);
      if(!PositionSelectByTicket(ticket)) return 1;                                 // Read() looked at other positions: select this one again
      if(ok) { for(int i = 0; i < 3; i++) sc[i] = CFbTrees::Score(i, f.x); pick = (inp_FbWiderSteps && sc[1] > sc[0]) ? 2 : 1; why = StringFormat("his steps %+.3f, wider %+.3f", sc[0], sc[1]); }
      GlobalVariableSet(gv, pick); Logger.Info("MIX", StringFormat("final brain: ticket %I64u %s trails with %s (%s)", ticket, name, pick == 2 ? "the wider steps" : "Akhil's steps", why));
      if(ok) Log(ticket, name, side, t, open, dist, pick, sc, f);
      return pick;
   }
};
double CFinalBrain::m_mult = 1.0;

#endif // KALPA_FINALBRAIN_MQH
