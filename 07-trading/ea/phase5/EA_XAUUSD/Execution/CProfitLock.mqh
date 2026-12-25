//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - profit lock (A566, v2.2, 24 Dec 2026)  |
//| File: Execution/CProfitLock.mqh                                  |
//| Akhil, 24 Dec: "every trade must close in profit, use a trailing |
//| stop". Once a mix trade is inp_MixLockAtR R in profit, its stop  |
//| moves to entry + inp_MixLockR R (breakeven plus costs) and, with |
//| inp_MixTrailR > 0, then follows price at that distance. The stop |
//| only ever moves toward profit. R = the trade's own risk, read    |
//| from its order comment ("name|risk_usd"). 0 = off (v2.1).        |
//| Replay: research/validation/exits-v21-2026-12-24.md.             |
//| A570 (24 Dec): Akhil's rule preset: +0.5R -> breakeven + costs, |
//| +1.5R -> +0.5R, +2.5R -> +1.5R, then 60% of best profit from 4R.|
//| A573 (v2.3): with inp_MixExitBrain=1 the brain picks A or B.    |
//+------------------------------------------------------------------+
#ifndef KALPA_PROFITLOCK_MQH
#define KALPA_PROFITLOCK_MQH

#include <Trade/Trade.mqh>
#include "CExitBrain.mqh"
#include "CFinalBrain.mqh"          // A593 (v2.7)

input double   inp_MixLockAtR = 0.0;    // A566 (v2.2): move the stop once the trade is this many R in profit (0 = off)
input double   inp_MixLockR   = 0.05;   // A566: stop goes to entry + this many R (breakeven plus costs)
input double   inp_MixTrailR  = 0.0;    // A566: after the lock, trail this many R behind price (0 = no trail)
input double   inp_MixStep2AtR = 0.0;   // A568 (v2.3): second step: once this many R in profit (0 = off) ...
input double   inp_MixStep2R   = 0.0;   // A568: ... the stop goes to entry + this many R
input double   inp_MixStep3AtR = 0.0;   // A568: third step (0 = off) ...
input double   inp_MixStep3R   = 0.0;   // A568: ... to entry + this many R
input double   inp_MixKeepFromR = 0.0;  // A568: from this many R of best profit (0 = off) ...
input double   inp_MixKeepShare = 0.0;  // A568: ... keep this share of the best open profit (0.5 = half)
input double   inp_MixAtrFromR = 0.0;   // A568: from this many R (0 = off) ...
input double   inp_MixAtrK     = 0.0;   // A568: ... trail k x ATR(14, M15, last closed bar) behind the best price

//--- A573: one set of exit settings; the inputs, or the brain's pick (A = Akhil's rule, B = v2.2)
struct SLockSet { double at, r, trail, s2at, s2r, s3at, s3r, keep_from, keep_share, atr_from, atr_k; };

class CProfitLock
{
   static void Set(SLockSet &p, int which)   // which: -1 inputs, 1 = A, 0 = B, 2 = A593 wider steps (same first step as A: breakeven + costs at +0.5R)
   {
      if(which == 2) { p.at = 0.5; p.r = 0.05; p.trail = 0.0; p.s2at = 1.5; p.s2r = 0.5; p.s3at = 3.0; p.s3r = 1.5; p.keep_from = 5.0; p.keep_share = 0.5; p.atr_from = 0.0; p.atr_k = 0.0; return; }
      if(which == 1) { p.at = 0.5; p.r = 0.05; p.trail = 0.0; p.s2at = 1.5; p.s2r = 0.5; p.s3at = 2.5; p.s3r = 1.5; p.keep_from = 4.0; p.keep_share = 0.6; p.atr_from = 0.0; p.atr_k = 0.0; return; }
      if(which == 0) { p.at = 1.5; p.r = 0.5; p.trail = 0.0; p.s2at = 0.0; p.s2r = 0.0; p.s3at = 0.0; p.s3r = 0.0; p.keep_from = 0.0; p.keep_share = 0.0; p.atr_from = 0.0; p.atr_k = 0.0; return; }
      p.at = inp_MixLockAtR; p.r = inp_MixLockR; p.trail = inp_MixTrailR; p.s2at = inp_MixStep2AtR; p.s2r = inp_MixStep2R;
      p.s3at = inp_MixStep3AtR; p.s3r = inp_MixStep3R; p.keep_from = inp_MixKeepFromR; p.keep_share = inp_MixKeepShare;
      p.atr_from = inp_MixAtrFromR; p.atr_k = inp_MixAtrK;
   }

   //--- A568: steps, share of best profit, ATR trail; 0 = none. The best price is kept per ticket in a global variable.
   static double Best(const SLockSet &p, ulong ticket, int s, double open, double px, double r_px)
   {
      string gv = StringFormat("kpl_%I64u", ticket);
      double best = GlobalVariableCheck(gv) ? GlobalVariableGet(gv) : open;
      if((s > 0 && px > best) || (s < 0 && px < best)) { best = px; GlobalVariableSet(gv, best); }
      double peak = s * (best - open) / r_px, lock_r = -1e9;
      if(p.s2at > 0.0 && peak >= p.s2at) lock_r = MathMax(lock_r, p.s2r);
      if(p.s3at > 0.0 && peak >= p.s3at) lock_r = MathMax(lock_r, p.s3r);
      if(p.keep_from > 0.0 && peak >= p.keep_from) lock_r = MathMax(lock_r, p.keep_share * peak);
      double out = (lock_r > -1e9) ? open + s * lock_r * r_px : 0.0;
      if(p.atr_from > 0.0 && peak >= p.atr_from)
      {
         static int h = INVALID_HANDLE;
         if(h == INVALID_HANDLE) h = iATR(EA_SYMBOL, PERIOD_M15, 14);
         double a[1];
         if(h != INVALID_HANDLE && CopyBuffer(h, 0, 1, 1, a) == 1 && a[0] > 0.0)
         {
            double tr = best - s * p.atr_k * a[0];
            out = (out == 0.0) ? tr : ((s > 0) ? MathMax(out, tr) : MathMin(out, tr));
         }
      }
      return out;
   }

public:
   //--- call for each open mix position (selected); never loosens a stop
   static void Manage(CTrade &trade, ulong ticket, long magic, const string name)
   {
      if(inp_MixLockAtR <= 0.0 && inp_MixExitBrain == 0 && inp_FinalBrain == 0) return;
      string parts[];
      if(StringSplit(PositionGetString(POSITION_COMMENT), StringGetCharacter("|", 0), parts) < 2) return;
      double risk_usd = StringToDouble(parts[1]);
      double vol = PositionGetDouble(POSITION_VOLUME);
      double cs = SymbolInfoDouble(EA_SYMBOL, SYMBOL_TRADE_CONTRACT_SIZE);
      if(risk_usd <= 0.0 || vol <= 0.0 || cs <= 0.0) return;
      double r_px = risk_usd / (vol * cs);
      int s = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
      double open = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP);
      double px = (s > 0) ? SymbolInfoDouble(EA_SYMBOL, SYMBOL_BID) : SymbolInfoDouble(EA_SYMBOL, SYMBOL_ASK);
      if(px <= 0.0) return;
      double gain_r = s * (px - open) / r_px;
      SLockSet p; if(inp_FinalBrain == 1) Set(p, CFinalBrain::Style(ticket, name, s, (datetime)PositionGetInteger(POSITION_TIME), open, r_px)); else Set(p, inp_MixExitBrain == 1 ? CExitBrain::Pick(ticket, name, s, (datetime)PositionGetInteger(POSITION_TIME), open, r_px) : -1);
      if(p.at <= 0.0 || gain_r < p.at) return;
      double spr = SymbolInfoInteger(EA_SYMBOL, SYMBOL_SPREAD) * _Point;
      double want = open + s * MathMax(p.r * r_px, 2.0 * spr + 0.10);   // A570: never below entry + spread x2 + $0.10 (costs)
      if(p.trail > 0.0) want = (s > 0) ? MathMax(want, px - p.trail * r_px) : MathMin(want, px + p.trail * r_px);
      double lk = Best(p, ticket, s, open, px, r_px);
      if(lk != 0.0) want = (s > 0) ? MathMax(want, lk) : MathMin(want, lk);
      double gap = MathMax((double)SymbolInfoInteger(EA_SYMBOL, SYMBOL_TRADE_STOPS_LEVEL), 1.0) * _Point;
      want = (s > 0) ? MathMin(want, px - gap) : MathMax(want, px + gap);
      want = NormalizeDouble(want, _Digits);
      double step = MathMax(0.05 * r_px, 10 * _Point);                 // fewer modify requests
      if(sl > 0.0 && ((s > 0 && want < sl + step) || (s < 0 && want > sl - step))) return;
      trade.SetExpertMagicNumber(magic);
      if(trade.PositionModify(ticket, want, tp))
         Logger.Info("MIX", StringFormat("%s profit lock: stop %.2f -> %.2f at %+.2fR", name, sl, want, gain_r));
      else
         Logger.Warn("MIX", StringFormat("%s profit lock failed rc=%d", name, trade.ResultRetcode()));
   }
};

#endif // KALPA_PROFITLOCK_MQH
