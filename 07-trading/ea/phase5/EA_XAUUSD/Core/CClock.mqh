//+------------------------------------------------------------------+
//| CClock.mqh - A590 (25 Dec 2026), Akhil: "Fix the time in all the  |
//| brains". Every model and research test runs on the research clock |
//| = New York time + 7 h (UTC+2 in US winter, UTC+3 in US summer),   |
//| which is where the gold day starts at 00:00 (17:00 New York).     |
//| ResearchTime() turns a broker time into that clock through UTC,   |
//| so a broker whose clock follows European summer time (about 3     |
//| weeks a year apart) cannot shift a brain's hour. Line() writes    |
//| broker time, UTC and India time side by side for the log.         |
//| US summer time: 2nd Sunday of March 07:00 UTC to 1st Sunday of    |
//| November 06:00 UTC (2 AM local both ways).                        |
//+------------------------------------------------------------------+
#ifndef KALPA_CLOCK_MQH
#define KALPA_CLOCK_MQH

class CClock
{
   static datetime NthSunday(int year, int mon, int nth)
   {
      MqlDateTime d; ZeroMemory(d); d.year = year; d.mon = mon; d.day = 1;
      datetime t = StructToTime(d); MqlDateTime w; TimeToStruct(t, w);
      int first = 1 + (7 - w.day_of_week) % 7;                     // day of the month of the 1st Sunday
      d.day = first + 7 * (nth - 1); return StructToTime(d);
   }
public:
   //--- hours to add to UTC for New York + 7 h at that UTC moment (2 or 3)
   static int NyPlus7(datetime utc)
   {
      MqlDateTime u; TimeToStruct(utc, u);
      datetime on  = NthSunday(u.year, 3, 2) + 7 * 3600;           // 2 AM EST = 07:00 UTC
      datetime off = NthSunday(u.year, 11, 1) + 6 * 3600;          // 2 AM EDT = 06:00 UTC
      return (utc >= on && utc < off) ? 3 : 2;
   }
   //--- the broker's live offset from UTC, rounded to 30 minutes
   static long BrokerOffset() { return (long)MathRound((double)((long)TimeTradeServer() - (long)TimeGMT()) / 1800.0) * 1800; }
   //--- a broker time (position open, bar time) on the research clock
   static datetime ResearchTime(datetime broker_t)
   {
      datetime utc = (datetime)((long)broker_t - BrokerOffset());
      return (datetime)((long)utc + NyPlus7(utc) * 3600);
   }
   static string Line()
   {
      datetime utc = TimeGMT(); long bo = BrokerOffset(); int rc = NyPlus7(utc);
      return StringFormat("clock: broker %s | UTC %s | IST %s | broker = UTC%+.1fh, research clock (New York + 7) = UTC%+dh%s",
                          TimeToString(TimeTradeServer(), TIME_DATE | TIME_MINUTES), TimeToString(utc, TIME_DATE | TIME_MINUTES),
                          TimeToString((datetime)((long)utc + 19800), TIME_DATE | TIME_MINUTES), bo / 3600.0, rc,
                          (bo == rc * 3600) ? " (match)" : " (DIFFERENT: brains use the research clock)");
   }
};

#endif // KALPA_CLOCK_MQH
