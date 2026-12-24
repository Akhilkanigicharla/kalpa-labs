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
//+------------------------------------------------------------------+
#ifndef KALPA_PROFITLOCK_MQH
#define KALPA_PROFITLOCK_MQH

#include <Trade/Trade.mqh>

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

class CProfitLock
{
   //--- A568: steps, share of best profit, ATR trail; 0 = none. The best price is kept per ticket in a global variable.
   static double Best(ulong ticket, int s, double open, double px, double r_px, double gain_r)
   {
      string gv = StringFormat("kpl_%I64u", ticket);
      double best = GlobalVariableCheck(gv) ? GlobalVariableGet(gv) : open;
      if((s > 0 && px > best) || (s < 0 && px < best)) { best = px; GlobalVariableSet(gv, best); }
      double peak = s * (best - open) / r_px, lock_r = -1e9;
      if(inp_MixStep2AtR > 0.0 && peak >= inp_MixStep2AtR) lock_r = MathMax(lock_r, inp_MixStep2R);
      if(inp_MixStep3AtR > 0.0 && peak >= inp_MixStep3AtR) lock_r = MathMax(lock_r, inp_MixStep3R);
      if(inp_MixKeepFromR > 0.0 && peak >= inp_MixKeepFromR) lock_r = MathMax(lock_r, inp_MixKeepShare * peak);
      double out = (lock_r > -1e9) ? open + s * lock_r * r_px : 0.0;
      if(inp_MixAtrFromR > 0.0 && peak >= inp_MixAtrFromR)
      {
         static int h = INVALID_HANDLE;
         if(h == INVALID_HANDLE) h = iATR(EA_SYMBOL, PERIOD_M15, 14);
         double a[1];
         if(h != INVALID_HANDLE && CopyBuffer(h, 0, 1, 1, a) == 1 && a[0] > 0.0)
         {
            double tr = best - s * inp_MixAtrK * a[0];
            out = (out == 0.0) ? tr : ((s > 0) ? MathMax(out, tr) : MathMin(out, tr));
         }
      }
      return out;
   }

public:
   //--- call for each open mix position (selected); never loosens a stop
   static void Manage(CTrade &trade, ulong ticket, long magic, const string name)
   {
      if(inp_MixLockAtR <= 0.0) return;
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
      if(gain_r < inp_MixLockAtR) return;
      double spr = SymbolInfoInteger(EA_SYMBOL, SYMBOL_SPREAD) * _Point;
      double want = open + s * MathMax(inp_MixLockR * r_px, 2.0 * spr + 0.10);   // A570: never below entry + spread x2 + $0.10 (costs)
      if(inp_MixTrailR > 0.0) want = (s > 0) ? MathMax(want, px - inp_MixTrailR * r_px) : MathMin(want, px + inp_MixTrailR * r_px);
      double lk = Best(ticket, s, open, px, r_px, gain_r);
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
