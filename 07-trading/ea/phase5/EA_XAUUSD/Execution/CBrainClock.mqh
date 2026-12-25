//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - one clock for the brains (A585)        |
//| File: Execution/CBrainClock.mqh                                  |
//| Akhil, 25 Dec 2026: "Fix the time in all the" brains. Every      |
//| model is trained on the trade list's own time, which is BROKER   |
//| SERVER TIME (New York + 7 h). The live inputs must use the same  |
//| clock, so hour and weekday are read straight from the server     |
//| time of the entry. Never convert to UTC here.                    |
//| Python twin: research/gq_inputs.brain_clock. The test compiles   |
//| this very file: tests/test_gq_clock.py.                          |
//+------------------------------------------------------------------+
#ifndef KALPA_BRAINCLOCK_MQH
#define KALPA_BRAINCLOCK_MQH

class CBrainClock
{
public:
   //--- t = server time (POSITION_TIME, TimeCurrent, bar times). hour 0-23, weekday Monday = 0 ... Sunday = 6
   static void Read(datetime t, int &hour, int &weekday)
   {
      MqlDateTime s;
      TimeToStruct(t, s);
      hour = s.hour;
      weekday = (s.day_of_week + 6) % 7;
   }
};

#endif // KALPA_BRAINCLOCK_MQH
