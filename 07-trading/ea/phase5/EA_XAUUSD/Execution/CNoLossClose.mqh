//+------------------------------------------------------------------+
//| CNoLossClose.mqh - A583 (25 Dec 2026), Akhil's rule:               |
//|   "if it SL that ok but you can't close a trade in loss".          |
//| With inp_NoLossClose=true the bot never closes a trade itself      |
//| while that trade is in loss: time, channel, trend, day-end and     |
//| bailout exits, news de-risk, Friday / holiday cut, daily stop,     |
//| profit-target flatten and guard suspends all leave a losing trade  |
//| to its stop loss, which stays at the broker and is never widened.  |
//| A trade whose exit was refused this way is closed the moment it is |
//| back at or above entry + costs + one more spread (A589: a close at |
//| a daily reopen or news minute can slip; the exit keeps retrying).  |
//| Exceptions, kept as before and named in the log: the account       |
//| equity floor (EQUITY_FAST_CHECK, equity_floor, fatal:PROP_FIRM)   |
//| and the manual                                                     |
//| kill switch level 2 (kalpa_kill.txt / KALPA_KILL), Akhil's own.    |
//+------------------------------------------------------------------+
#ifndef KALPA_NOLOSSCLOSE_MQH
#define KALPA_NOLOSSCLOSE_MQH

input bool   inp_NoLossClose    = false;  // A583: never close a trade in loss by the bot's own exit (stop loss still works)
input double inp_NoLossCloseBuf = 0.10;   // A583/A589: "not in loss" = profit + swap >= (this + the spread now) $ per ounce

class CNoLossClose
{
public:
   //--- true: the close path named in why must leave this position alone (it is in loss and the rule is on)
   static bool Keep(ulong ticket, string why)
   {
      if(!inp_NoLossClose) return false;
      if(StringFind(why, "equity_floor") >= 0 || StringFind(why, "EQUITY_FAST_CHECK") >= 0 || StringFind(why, "fatal:PROP_FIRM") >= 0 ||
         StringFind(why, "kill_switch") >= 0)
         return false;
      if(!PositionSelectByTicket(ticket)) return false;
      double vol = PositionGetDouble(POSITION_VOLUME);
      double cs  = SymbolInfoDouble(PositionGetString(POSITION_SYMBOL), SYMBOL_TRADE_CONTRACT_SIZE);
      double pl  = PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP);
      double spr = SymbolInfoDouble(PositionGetString(POSITION_SYMBOL), SYMBOL_ASK) - SymbolInfoDouble(PositionGetString(POSITION_SYMBOL), SYMBOL_BID);
      //--- A589: the close can slip; keep one more spread in hand, so a wide spread (daily reopen, news) waits
      if(pl >= (inp_NoLossCloseBuf + MathMax(spr, 0.0)) * vol * (cs > 0 ? cs : 100.0)) return false;
      static ulong    last_tk[8];
      static datetime last_t[8];
      int slot = (int)(ticket % 8);
      if(last_tk[slot] != ticket || TimeCurrent() - last_t[slot] >= 3600)
      {
         last_tk[slot] = ticket; last_t[slot] = TimeCurrent();
         Logger.Info("NO_LOSS_CLOSE", StringFormat("%s skipped: ticket=%I64u in loss %.2f, left to its stop %.2f (closes when back above entry + costs)",
                     why, ticket, pl, PositionGetDouble(POSITION_SL)));
      }
      return true;
   }
};

#endif // KALPA_NOLOSSCLOSE_MQH
