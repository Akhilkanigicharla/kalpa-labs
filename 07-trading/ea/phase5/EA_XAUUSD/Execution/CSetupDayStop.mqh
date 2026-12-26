//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - setup day stop (A565, v2.1, 23 Dec 2026)|
//| File: Execution/CSetupDayStop.mqh                                |
//| After inp_MixSetupDayLosses losing trades of one mix setup on a  |
//| server day, that setup takes no new trade until the next server  |
//| day. Why: on 22-23 Dec the 5-minute pullback setup sold 6 times  |
//| into a rising market and was stopped out each time. Replay       |
//| 2016-2026 on $10K (research/validation/v21-guards-2026-12-23.md):|
//| worst drawdown $2,987 -> $2,510, profit $14,504 -> $12,516.      |
//| 0 = off (v2.0 behaviour).                                        |
//+------------------------------------------------------------------+
#ifndef KALPA_SETUPDAYSTOP_MQH
#define KALPA_SETUPDAYSTOP_MQH

#define SDS_MAX 64

input int      inp_MixSetupDayLosses = 0;     // A565 (v2.1): a mix setup stops for the server day after this many losing trades (0 = off)

class CSetupDayStop
{
   static int      s_losses[SDS_MAX];
   static bool     s_logged[SDS_MAX];
   static datetime s_day;

   //--- start of the current server day; counters reset when it changes
   static void Roll()
   {
      MqlDateTime t; TimeToStruct(TimeTradeServer(), t);
      t.hour = 0; t.min = 0; t.sec = 0;
      datetime d = StructToTime(t);
      if(d == s_day) return;
      s_day = d;
      ArrayInitialize(s_losses, 0);
      ArrayInitialize(s_logged, false);
   }

public:
   //--- true = setup i is done for today (logged once a day)
   static bool Off(int i, const string name)
   {
      if(inp_MixSetupDayLosses <= 0 || i < 0 || i >= SDS_MAX) return false;
      Roll();
      if(s_losses[i] < inp_MixSetupDayLosses) return false;
      if(!s_logged[i])
      {
         s_logged[i] = true;
         Logger.Info("MIX", StringFormat("%s off for today: %d losses (setup day stop)", name, s_losses[i]));
      }
      return true;
   }

   //--- a closed trade of setup i; only losses count
   static void OnClose(int i, double pnl)
   {
      if(i < 0 || i >= SDS_MAX) return;
      Roll();
      if(pnl < 0.0) s_losses[i]++;
   }
};

int      CSetupDayStop::s_losses[SDS_MAX];
bool     CSetupDayStop::s_logged[SDS_MAX];
datetime CSetupDayStop::s_day = 0;

#endif // KALPA_SETUPDAYSTOP_MQH
