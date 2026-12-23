//+------------------------------------------------------------------+
//| KalpaGRStyle.mq5  -  Kalpa Labs b7, A512 (19 Dec 2026)            |
//| Our own breakout bot, rebuilt from Gold Reaper's PUBLIC live     |
//| trade list (SignalStart 289110) and public descriptions only.    |
//| No Gold Reaper code, settings or demo was used.                  |
//|                                                                  |
//| Rules (research/gr_rebuild2.py, gr_learn.py, final_bot.py):      |
//|  - 7 levels: highest high / lowest low of the last 48 and 96 H1  |
//|    bars, 30 H4 bars, 2, 5, 10 and 20 D1 bars (completed bars).   |
//|  - Entry 4 bp before the level, only when the last bar closed    |
//|    on our side and the window opened on our side; one trade per |
//|    level family at a time; a logistic skip filter (learned from |
//|    which breakouts Gold Reaper took) must pass.                 |
//|  - Target 0.30%, stop 0.50% of price; after +0.15% the stop goes |
//|    to +0.033% and trails 0.15% behind the best price; exit at    |
//|    the first M15 close back through entry; 72 h limit.           |
//|  - Size: InpRiskPct of the starting balance per trade; open-risk |
//|    cap 2%; day-loss stop; demo-only lock.                        |
//| Backtest (2016 - 11 Dec 2026, 0.20 spread, fixed $10K):          |
//|  Gold Reaper's live weeks PF 2.03; before 22 Oct 2024 PF 0.98-  |
//|  1.07, below 1 at double costs. NOT proven. Demo only.           |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"

#include <Trade/Trade.mqh>

input bool   InpDemoOnly        = true;     // refuse to trade on a real-money account
input double InpRiskPct         = 0.30;     // % of starting balance risked per trade at the stop
input double InpOpenRiskCapPct  = 2.0;      // max % of starting balance at risk across open trades
input double InpDayLossPct      = 1.5;      // stop new entries for the day after this % loss
input double InpInsideBp        = 4.0;      // order sits this many basis points before the level
input double InpTpPct           = 0.30;     // take profit, % of entry price
input double InpSlPct           = 0.50;     // stop loss, % of entry price
input double InpTrigPct         = 0.15;     // profit (% of price) that starts the lock and trail
input double InpLockPct         = 0.033;    // locked profit (% of price) once the trail starts
input int    InpMaxHoldHours    = 72;       // close after this many hours
input bool   InpUseFilter       = true;     // Gold Reaper skip filter (logistic)
input double InpMaxSpread       = 0.60;     // skip entries when the spread is wider (price units)
input bool   InpNfpBlock        = true;     // no entries 30 min either side of US payrolls (1st Friday 15:30 server)
input long   InpMagicBase       = 770100;   // magic = base + family index (0..6)

// ---- the filter, fitted in final_bot.py (reports/final-bot-2026-12-19.json) ----
// features: hour, dow, fam_h1, fam_h4, fam_d1, atr_h1_pct, atr_d1_pct, gap_atr, trend_h1, trend_d1, mom4h, mom24h, dayrange_atr, mins_since_last
const double F_MEAN[14]  = {11.809792, 2.139561, 0.667417, 0.140405, 0.192178, 0.373214, 1.96154, 1.063453, 0.999437, 0.53686, 1.616842, 0.839394, 0.718736, 2203.337085};
const double F_SCALE[14] = {6.628485, 1.301354, 0.471139, 0.347407, 0.394012, 0.174145, 0.736146, 0.704069, 0.033544, 0.843671, 1.057525, 0.481449, 0.484391, 4772.048396};
const double F_COEF[14]  = {0.311557, 0.05878, -0.179524, 0.045428, 0.174611, -0.058212, -0.130401, 0.539347, 0.119279, -0.018578, 0.238358, -1.124961, 0.363359, 1.314893};
const double F_INTERCEPT = -0.791256;
const double F_THRESHOLD = 0.522496;

#define NFAM 7
ENUM_TIMEFRAMES FamTf[NFAM] = {PERIOD_H1, PERIOD_H1, PERIOD_H4, PERIOD_D1, PERIOD_D1, PERIOD_D1, PERIOD_D1};
int             FamN[NFAM]  = {48, 96, 30, 2, 5, 10, 20};

struct FamState
  {
   datetime barTime;       // open time of the current (forming) bar of this family's timeframe
   double   up, dn;        // armed trigger prices (0 = not armed)
   double   upLevel, dnLevel;
   bool     fired;         // one entry per window
   datetime lastEntry;
  };
FamState S[NFAM];

struct PosState
  {
   ulong    ticket;
   int      fam;
   int      side;
   double   entry;
   double   peak;          // best favourable move in price units
   datetime opened;
   datetime foBarClose;    // close time of the first M15 bar that ends after entry
   bool     foDone;
  };
PosState P[NFAM];

CTrade   trade;
int      hAtrH1 = INVALID_HANDLE, hAtrD1 = INVALID_HANDLE, hEmaH1 = INVALID_HANDLE, hEmaD1 = INVALID_HANDLE;
double   startBalance = 0.0;
datetime dayStart = 0;
double   dayStartBalance = 0.0;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(InpDemoOnly && AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_REAL)
     {
      Print("KalpaGRStyle: demo-only lock is on and this is a real-money account. Not trading.");
      return(INIT_FAILED);
     }
   hAtrH1 = iATR(_Symbol, PERIOD_H1, 14);
   hAtrD1 = iATR(_Symbol, PERIOD_D1, 14);
   hEmaH1 = iMA(_Symbol, PERIOD_H1, 50, 0, MODE_EMA, PRICE_CLOSE);
   hEmaD1 = iMA(_Symbol, PERIOD_D1, 50, 0, MODE_EMA, PRICE_CLOSE);
   if(hAtrH1 == INVALID_HANDLE || hAtrD1 == INVALID_HANDLE || hEmaH1 == INVALID_HANDLE || hEmaD1 == INVALID_HANDLE)
      return(INIT_FAILED);
   startBalance = AccountInfoDouble(ACCOUNT_BALANCE);
   for(int f = 0; f < NFAM; f++)
     {
      S[f].barTime = 0; S[f].up = 0; S[f].dn = 0; S[f].upLevel = 0; S[f].dnLevel = 0; S[f].fired = false; S[f].lastEntry = 0;
      P[f].ticket = 0;
     }
   trade.SetDeviationInPoints(50);
   EventSetTimer(5);
   PrintFormat("KalpaGRStyle ready: risk %.2f%% of %.2f, filter %s", InpRiskPct, startBalance, InpUseFilter ? "on" : "off");
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason) { EventKillTimer(); }

//+------------------------------------------------------------------+
double Buf(int handle, int shift)
  {
   double v[1];
   if(CopyBuffer(handle, 0, shift, 1, v) != 1) return(0.0);
   return(v[0]);
  }

double CloseAt(datetime t)   // close of the M1 bar that holds time t (or the last one before it)
  {
   int sh = iBarShift(_Symbol, PERIOD_M1, t, false);
   if(sh < 0) return(0.0);
   return(iClose(_Symbol, PERIOD_M1, sh));
  }

bool NfpWindow(datetime t)
  {
   if(!InpNfpBlock) return(false);
   MqlDateTime d; TimeToStruct(t, d);
   if(d.day_of_week != 5 || d.day > 7) return(false);
   int m = d.hour * 60 + d.min;
   return(m >= 15 * 60 && m <= 16 * 60);          // 15:00-16:00 server around the 15:30 release
  }

bool RolloverWindow(datetime t)
  {
   MqlDateTime d; TimeToStruct(t, d);
   int m = d.hour * 60 + d.min;
   return(m >= 23 * 60 + 50 || m < 20);
  }

//+------------------------------------------------------------------+
void ArmFamily(int f)
  {
   ENUM_TIMEFRAMES tf = FamTf[f];
   datetime bt = iTime(_Symbol, tf, 0);
   if(bt == 0 || bt == S[f].barTime) return;
   S[f].barTime = bt; S[f].fired = false; S[f].up = 0; S[f].dn = 0;
   int hi = iHighest(_Symbol, tf, MODE_HIGH, FamN[f], 1);
   int lo = iLowest(_Symbol, tf, MODE_LOW, FamN[f], 1);
   if(hi < 0 || lo < 0) return;
   double hh = iHigh(_Symbol, tf, hi), ll = iLow(_Symbol, tf, lo), cl = iClose(_Symbol, tf, 1);
   double ins = InpInsideBp / 10000.0;
   double up = hh * (1.0 - ins), dn = ll * (1.0 + ins);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(cl < up && ask < up) { S[f].up = up; S[f].upLevel = hh; }
   if(cl > dn && bid > dn) { S[f].dn = dn; S[f].dnLevel = ll; }
  }

double FilterProb(int f, int side, double price, double level)
  {
   double atrH1 = Buf(hAtrH1, 1), atrD1 = Buf(hAtrD1, 1);
   if(atrH1 <= 0 || atrD1 <= 0) return(-1);
   datetime now = TimeCurrent();
   MqlDateTime d; TimeToStruct(now, d);
   double cPrev = iClose(_Symbol, PERIOD_M1, 1);
   double emaH1 = Buf(hEmaH1, 1), emaD1 = Buf(hEmaD1, 1);
   double c60 = CloseAt(now - 3600), c4 = CloseAt(now - 4 * 3600), c24 = CloseAt(now - 24 * 3600);
   double dayHi = iHigh(_Symbol, PERIOD_D1, 0), dayLo = iLow(_Symbol, PERIOD_D1, 0);
   double since = (S[f].lastEntry == 0) ? 100000.0 : MathMin(100000.0, (double)(now - S[f].lastEntry) / 60.0);
   double x[14];
   x[0]  = d.hour;
   x[1]  = d.day_of_week - 1;                                       // Monday = 0 as in pandas
   x[2]  = (FamTf[f] == PERIOD_H1) ? 1 : 0;
   x[3]  = (FamTf[f] == PERIOD_H4) ? 1 : 0;
   x[4]  = (FamTf[f] == PERIOD_D1) ? 1 : 0;
   x[5]  = atrH1 / price * 100.0;
   x[6]  = atrD1 / price * 100.0;
   x[7]  = (level - c60) * side / atrH1;
   x[8]  = (cPrev - emaH1 > 0 ? 1.0 : (cPrev - emaH1 < 0 ? -1.0 : 0.0)) * side;
   x[9]  = (cPrev - emaD1 > 0 ? 1.0 : (cPrev - emaD1 < 0 ? -1.0 : 0.0)) * side;
   x[10] = (cPrev - c4) * side / atrH1;
   x[11] = (cPrev - c24) * side / atrD1;
   x[12] = (dayHi - dayLo) / atrD1;
   x[13] = since;
   double z = F_INTERCEPT;
   for(int i = 0; i < 14; i++) z += F_COEF[i] * (x[i] - F_MEAN[i]) / F_SCALE[i];
   return(1.0 / (1.0 + MathExp(-z)));
  }

double OpenRisk()
  {
   double r = 0;
   for(int f = 0; f < NFAM; f++)
     {
      if(P[f].ticket == 0 || !PositionSelectByTicket(P[f].ticket)) continue;
      double sl = PositionGetDouble(POSITION_SL), op = PositionGetDouble(POSITION_PRICE_OPEN), vol = PositionGetDouble(POSITION_VOLUME);
      double loss = 0;
      if(OrderCalcProfit(P[f].side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, vol, op, sl, loss)) r += MathMax(0.0, -loss);
     }
   return(r);
  }

bool DayStopped()
  {
   datetime today = iTime(_Symbol, PERIOD_D1, 0);
   if(today != dayStart) { dayStart = today; dayStartBalance = AccountInfoDouble(ACCOUNT_BALANCE); }
   return(AccountInfoDouble(ACCOUNT_EQUITY) <= dayStartBalance * (1.0 - InpDayLossPct / 100.0));
  }

double LotFor(int side, double entry, double stop, double budget)
  {
   double lossPerLot = 0;
   if(!OrderCalcProfit(side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, 1.0, entry, stop, lossPerLot)) return(0);
   lossPerLot = MathAbs(lossPerLot);
   if(lossPerLot <= 0) return(0);
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), vmin = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), vmax = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   double lot = MathFloor(budget / lossPerLot / step) * step;
   if(lot < vmin)
      lot = (vmin * lossPerLot <= 2.0 * budget) ? vmin : 0.0;       // same 2x min-lot rule as the demo bot
   return(MathMin(lot, MathMin(vmax, 0.10)));
  }

void TryEntry(int f, int side)
  {
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   if(ask - bid > InpMaxSpread) return;
   datetime now = TimeCurrent();
   if(RolloverWindow(now) || NfpWindow(now) || DayStopped()) return;
   double price = side > 0 ? ask : bid;
   double level = side > 0 ? S[f].upLevel : S[f].dnLevel;
   S[f].fired = true;
   if(InpUseFilter)
     {
      double p = FilterProb(f, side, price, level);
      if(p < F_THRESHOLD) { PrintFormat("GR-style %d %s skipped by filter p=%.3f", f, side > 0 ? "BUY" : "SELL", p); return; }
     }
   double sl = price - side * price * InpSlPct / 100.0, tp = price + side * price * InpTpPct / 100.0;
   double budget = startBalance * InpRiskPct / 100.0;
   double lot = LotFor(side, price, sl, budget);
   if(lot <= 0) { Print("GR-style skip: min lot too big for the risk budget"); return; }
   double riskUsd = 0;
   if(!OrderCalcProfit(side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, lot, price, sl, riskUsd)) return;
   if(OpenRisk() + MathAbs(riskUsd) > startBalance * InpOpenRiskCapPct / 100.0) { Print("GR-style skip: open-risk cap"); return; }
   int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   trade.SetExpertMagicNumber(InpMagicBase + f);
   bool ok = side > 0 ? trade.Buy(lot, _Symbol, 0, NormalizeDouble(sl, dg), NormalizeDouble(tp, dg), "GRstyle")
                      : trade.Sell(lot, _Symbol, 0, NormalizeDouble(sl, dg), NormalizeDouble(tp, dg), "GRstyle");
   if(!ok) { PrintFormat("GR-style order failed: %d", trade.ResultRetcode()); return; }
   ulong deal = trade.ResultDeal();
   ulong pos = 0;
   if(HistoryDealSelect(deal)) pos = (ulong)HistoryDealGetInteger(deal, DEAL_POSITION_ID);
   if(pos == 0 || !PositionSelectByTicket(pos)) return;
   P[f].ticket = pos; P[f].fam = f; P[f].side = side; P[f].entry = PositionGetDouble(POSITION_PRICE_OPEN);
   P[f].peak = 0; P[f].opened = now; P[f].foDone = false;
   datetime m15 = iTime(_Symbol, PERIOD_M15, 0);
   P[f].foBarClose = m15 + 15 * 60;
   S[f].lastEntry = now;
   PrintFormat("GR-style %d %s %.2f lots at %.2f sl %.2f tp %.2f", f, side > 0 ? "BUY" : "SELL", lot, P[f].entry, sl, tp);
  }

void Manage(int f)
  {
   if(P[f].ticket == 0) return;
   if(!PositionSelectByTicket(P[f].ticket)) { P[f].ticket = 0; return; }        // closed by stop/target
   int s = P[f].side; double e = P[f].entry;
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   datetime now = TimeCurrent();
   // fake-out exit: the first M15 bar that ended after entry closed back through the entry price
   if(!P[f].foDone && now >= P[f].foBarClose)
     {
      P[f].foDone = true;
      int sh = iBarShift(_Symbol, PERIOD_M15, P[f].foBarClose - 15 * 60, true);
      double c = (sh >= 0) ? iClose(_Symbol, PERIOD_M15, sh) : 0;
      if(c > 0 && ((s > 0 && c < e) || (s < 0 && c > e)))
        { trade.PositionClose(P[f].ticket); PrintFormat("GR-style %d fake-out exit (M15 close %.2f vs entry %.2f)", f, c, e); P[f].ticket = 0; return; }
     }
   if(now - P[f].opened >= InpMaxHoldHours * 3600) { trade.PositionClose(P[f].ticket); P[f].ticket = 0; return; }
   double fav = s > 0 ? bid - e : e - ask;
   if(fav > P[f].peak) P[f].peak = fav;
   double trig = e * InpTrigPct / 100.0, lock = e * InpLockPct / 100.0;
   if(P[f].peak >= trig)
     {
      double want = e + s * MathMax(lock, P[f].peak - trig);
      double cur = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      int dg = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
      want = NormalizeDouble(want, dg);
      bool better = s > 0 ? (want > cur + _Point) : (cur == 0 || want < cur - _Point);
      double gap = SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) * _Point;
      bool legal = s > 0 ? (want < bid - gap) : (want > ask + gap);
      if(better && legal) trade.PositionModify(P[f].ticket, want, tp);
     }
  }

void Step()
  {
   for(int f = 0; f < NFAM; f++)
     {
      Manage(f);
      ArmFamily(f);
      if(P[f].ticket != 0 || S[f].fired) continue;
      double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if(S[f].up > 0 && ask >= S[f].up) TryEntry(f, 1);
      else if(S[f].dn > 0 && bid <= S[f].dn) TryEntry(f, -1);
     }
  }

void OnTick()  { Step(); }
void OnTimer() { Step(); }
//+------------------------------------------------------------------+
