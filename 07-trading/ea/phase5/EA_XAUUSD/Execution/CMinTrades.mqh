//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - trades a day: at least / at most (A596)|
//| File: Execution/CMinTrades.mqh                                   |
//| Akhil, 31 Dec 2026: "Repair the same settings with minimum of 5  |
//| trades maximum 15". Demo only.                                   |
//| At most: no new mix trade once today's mix trades (opened today  |
//| plus orders waiting) reach Config.MaxDailyTrades.                |
//| At least: when the day runs behind inp_MinDailyTrades (pace from |
//| 01:00 to 22:00 server), a setup that only the ML filters (ML gate|
//| A443, ML brain A491) would skip is taken. Every guard stays: his |
//| trailing steps, no bot-made loss close, 1% day stop, 2% open-risk|
//| cap, news/spread/rollover gates, setup day stop, weights of 0.   |
//| Each server day ends with one MIN_TRADES line in the EA log.     |
//+------------------------------------------------------------------+
#ifndef KALPA_MINTRADES_MQH
#define KALPA_MINTRADES_MQH

#include "../Include/Defines.mqh"

input int      inp_MinDailyTrades = 0;       // A596: when the day runs behind this many mix trades, take setups that only the ML filters would skip (0 = off)
input bool     inp_MixCapAll = false;         // A601: the 2% open-risk cap counts every gold order of the account (other bots too), not only this bot's
input bool     inp_GridDynLot = true;         // A602: Sir 1 Jan, "I said dynamic lot": each grid order sized by the bot's lot sizer (Lot(): % of equity x weight, size brain, 0.10 cap); false = inp_GridLot

class CMinTrades
{
   static datetime s_day;        // server day the counters below belong to
   static datetime s_read;       // last count from history (once a minute)
   static int      s_count;      // mix trades opened today + mix orders waiting (for the maximum)
   static int      s_open;       // mix trades opened today (for the minimum; A600: waiting grid orders are not trades)
   static int      s_taken;      // setups taken past an ML filter today
   static int      s_capped;     // setups refused at the daily maximum today
   static int      s_filtered;   // ML filter skips seen today

   static bool Mix(long mg)
   {
      long b = Config.MagicNumber + MIX_MAGIC_OFFSET;
      return mg >= b && mg < b + 64;
   }

   static datetime DayStart(datetime t) { return t - (t % 86400); }

   //--- new server day: report the day that ended, then reset
   static void Roll()
   {
      datetime d = DayStart(TimeTradeServer());
      if(d == s_day) return;
      if(s_day > 0 && (inp_MinDailyTrades > 0 || s_capped > 0))
      {
         int n = Opened(s_day, s_day + 86400);
         string why = (n >= inp_MinDailyTrades) ? "met" :
            StringFormat("short by %d: no more setups passed the guards (day stop, 2%% open-risk cap, news, spread, closed market, setup day stop)", inp_MinDailyTrades - n);
         Logger.Info("MIX", StringFormat("MIN_TRADES %s: %d mix trades (at least %d, at most %d) %s; taken past an ML filter %d of %d skips; refused at the maximum %d",
                     TimeToString(s_day, TIME_DATE), n, inp_MinDailyTrades, Config.MaxDailyTrades, why, s_taken, s_filtered, s_capped));
      }
      s_day = d; s_read = 0; s_count = 0; s_open = 0; s_taken = 0; s_capped = 0; s_filtered = 0;
   }

   //--- mix trades opened in [from, to) on this symbol (entry deals)
   static int Opened(datetime from, datetime to)
   {
      if(!HistorySelect(from, to)) return 0;
      int n = 0;
      for(int k = HistoryDealsTotal() - 1; k >= 0; k--)
      {
         ulong t = HistoryDealGetTicket(k);
         if(t == 0 || HistoryDealGetString(t, DEAL_SYMBOL) != EA_SYMBOL) continue;
         if(HistoryDealGetInteger(t, DEAL_ENTRY) != DEAL_ENTRY_IN || !Mix(HistoryDealGetInteger(t, DEAL_MAGIC))) continue;
         n++;
      }
      return n;
   }

   static int Count()
   {
      Roll();
      datetime now = TimeTradeServer();
      if(s_read != 0 && now - s_read < 60) return s_count;
      int n = Opened(s_day, now + 60); s_open = n;
      for(int k = OrdersTotal() - 1; k >= 0; k--)
      {
         ulong t = OrderGetTicket(k);
         if(t != 0 && OrderGetString(ORDER_SYMBOL) == EA_SYMBOL && Mix(OrderGetInteger(ORDER_MAGIC))) n++;
      }
      s_count = n; s_read = now;
      return n;
   }

public:
   //--- trades the day should have by now: at least x hours-gone / 21 (01:00 to 22:00 server)
   static int Due()
   {
      if(inp_MinDailyTrades <= 0) return 0;
      MqlDateTime t; TimeToStruct(TimeTradeServer(), t);
      double h = t.hour + t.min / 60.0;
      double f = MathMax(0.0, MathMin(1.0, (h - 1.0) / 21.0));
      return (int)MathCeil(inp_MinDailyTrades * f - 1e-9);
   }

   //--- true = the day is at its maximum: refuse this new trade (logged once a minute at most)
   static bool AtMax(const string name)
   {
      if(Config.MaxDailyTrades <= 0 || Count() < Config.MaxDailyTrades) return false;
      static datetime last = 0;
      s_capped++;
      if(TimeTradeServer() - last >= 60) { last = TimeTradeServer(); Logger.Info("MIX", StringFormat("%s skipped: %d mix trades today, at most %d a day", name, s_count, Config.MaxDailyTrades)); }
      return true;
   }

   //--- an ML filter would skip this setup: true = take it anyway because the day is behind its minimum
   static bool Take(const string name, const string filter)
   {
      if(inp_MinDailyTrades <= 0) return false;
      Count(); int n = s_open, due = Due();
      s_filtered++;
      if(n >= due || n >= Config.MaxDailyTrades) return false;
      s_taken++;
      Logger.Info("MIX", StringFormat("%s: %s would skip, taken for the minimum (%d trades today, %d due by now, at least %d a day)", name, filter, n, due, inp_MinDailyTrades));
      return true;
   }

   //--- at start: limits and whether trading is allowed (the install check reads this line)
   static void Start()
   {
      Logger.Info("MIX", StringFormat("trades a day: at least %d, at most %d | trading allowed: terminal=%d expert=%d account=%d account_experts=%d",
                  inp_MinDailyTrades, Config.MaxDailyTrades, (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED), (int)MQLInfoInteger(MQL_TRADE_ALLOWED),
                  (int)AccountInfoInteger(ACCOUNT_TRADE_ALLOWED), (int)AccountInfoInteger(ACCOUNT_TRADE_EXPERT)));
   }

   //--- once a tick from the mix engine: writes the day line when the server day changes
   static void Tick() { if(inp_MinDailyTrades > 0 || Config.MaxDailyTrades > 0) Roll(); }
};
datetime CMinTrades::s_day = 0;
datetime CMinTrades::s_read = 0;
int      CMinTrades::s_count = 0;
int      CMinTrades::s_open = 0;
int      CMinTrades::s_taken = 0;
int      CMinTrades::s_capped = 0;
int      CMinTrades::s_filtered = 0;

#endif // KALPA_MINTRADES_MQH
