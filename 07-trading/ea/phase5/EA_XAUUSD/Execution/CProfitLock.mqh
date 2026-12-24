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
//+------------------------------------------------------------------+
#ifndef KALPA_PROFITLOCK_MQH
#define KALPA_PROFITLOCK_MQH

#include <Trade/Trade.mqh>

input double   inp_MixLockAtR = 0.0;    // A566 (v2.2): move the stop once the trade is this many R in profit (0 = off)
input double   inp_MixLockR   = 0.05;   // A566: stop goes to entry + this many R (breakeven plus costs)
input double   inp_MixTrailR  = 0.0;    // A566: after the lock, trail this many R behind price (0 = no trail)

class CProfitLock
{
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
      double want = open + s * inp_MixLockR * r_px;
      if(inp_MixTrailR > 0.0) want = (s > 0) ? MathMax(want, px - inp_MixTrailR * r_px) : MathMin(want, px + inp_MixTrailR * r_px);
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
