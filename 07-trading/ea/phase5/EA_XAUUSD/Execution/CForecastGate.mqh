//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - forecast gate (A562, v2.0, 23 Dec 2026)|
//| File: Execution/CForecastGate.mqh                                |
//| The advisory desk rule that passed A561 (trial T0106): skip a    |
//| trade when the 24-hour forecast gives its direction under 40%,   |
//| half size from 40% to 45%. The forecast (P(gold higher in 24 h), |
//| LightGBM, research/forecast_feed.py) is written each hour to     |
//| MQL5/Files/kalpa_forecast.csv as "YYYY.MM.DD HH:MM,p_up" (UTC     |
//| time the last closed hour ended). Missing or stale file = the    |
//| trade goes ahead as v1.9 would take it (never a silent skip).    |
//+------------------------------------------------------------------+
#ifndef KALPA_FCGATE_MQH
#define KALPA_FCGATE_MQH

#define FCG_FILE "kalpa_forecast.csv"
#include "CProfitLock.mqh"           // A566 (v2.2): profit lock, included here for the same reason
#include "CSizeBrain.mqh"            // A580 (v2.4): ML lot sizer, included here so CMixEngine.mqh does not grow
#include "CSetupDayStop.mqh"         // A565 (v2.1): included here so CMixEngine.mqh does not grow (file size rule)
#include "CMinTrades.mqh"            // A596: at least / at most trades a day, same reason

input bool     inp_FcGate         = false;    // A562 (v2.0): advisory desk rule: skip when the 24-hour forecast gives the trade's side < inp_FcSkip, half size < inp_FcHalf (off = v1.9)
input double   inp_FcSkip         = 0.40;     // A561 T0106: tested cut
input double   inp_FcHalf         = 0.45;     // A561 T0106: tested cut
input int      inp_FcMaxAgeMin    = 150;      // older forecast = trade at full size as v1.9 (hourly feed + GitHub's schedule delay)
input bool     inp_TradeAlerts    = false;    // A562: send every opened and closed trade to the alert file / Telegram

class CForecastGate
{
public:
   //--- latest forecast: true and p_up / made (UTC) when the file has a row; re-read at most once a minute
   static bool Latest(double &p_up, datetime &made)
   {
      static double s_p = -1.0; static datetime s_made = 0, s_read = 0;
      if(TimeLocal() - s_read >= 60 || s_read == 0)
      {
         s_read = TimeLocal();
         int h = FileOpen(FCG_FILE, FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
         if(h != INVALID_HANDLE)
         {
            while(!FileIsEnding(h))
            {
               string p[]; string line = FileReadString(h);
               if(StringSplit(line, ',', p) != 2) continue;
               datetime d = StringToTime(p[0]); double v = StringToDouble(p[1]);
               if(d < D'2026.01.01' || v <= 0.0 || v >= 1.0) continue;          // header and bad rows are skipped
               if(d >= s_made) { s_made = d; s_p = v; }
            }
            FileClose(h);
         }
      }
      p_up = s_p; made = s_made;
      return (s_p > 0.0 && s_made > 0);
   }

   //--- size multiplier for a trade on `side` (1 buy, -1 sell): 0 = skip, 0.5 = half, 1 = full; why says what happened
   static double Mult(int side, double skip_below, double half_below, int max_age_min, string &why)
   {
      double p; datetime made;
      if(!Latest(p, made)) { why = "forecast file missing: full size as v1.9"; return 1.0; }
      long age = (long)(TimeGMT() - made) / 60;
      if(age > max_age_min || age < -5) { why = StringFormat("forecast %d min old: full size as v1.9", (int)age); return 1.0; }
      double pd = (side == 1) ? p : 1.0 - p;
      if(pd < skip_below) { why = StringFormat("forecast %.3f for this side < %.2f: skip", pd, skip_below); return 0.0; }
      if(pd < half_below) { why = StringFormat("forecast %.3f for this side < %.2f: half size", pd, half_below); return 0.5; }
      why = StringFormat("forecast %.3f for this side: full size", pd); return 1.0;
   }

   //--- false = skip; mult = 1 or 0.5 for the next Lot() (CMixEngine::FcPass)
   static bool Pass(const string name, int side, double &mult)
   {
      mult = 1.0;
      if(!inp_FcGate) return true;
      string why; double mu = Mult(side, inp_FcSkip, inp_FcHalf, inp_FcMaxAgeMin, why);
      Logger.Info("MIX", name + " desk rule: " + why);
      if(mu <= 0.0) return false;
      mult = mu; return true;
   }

   //--- every order sent and every closed trade to the alert file (Telegram via kalpa-telegram) when inp_TradeAlerts is on
   static void TradeAlert(const string line, bool closed = false)
   {
      if(!inp_TradeAlerts) return;
      if(closed) Notify(line);
      else if(StringFind(line, "ok=1") >= 0) Notify("order sent: " + line);
   }

   //--- the broker's own costs, logged at start for the real-money check
   static void LogBrokerCosts()
   {
      Logger.Info("MIX", StringFormat("broker costs: swap long %.2f short %.2f (mode %d), spread %d points, contract %.0f, desk rule %s",
                  SymbolInfoDouble(EA_SYMBOL, SYMBOL_SWAP_LONG), SymbolInfoDouble(EA_SYMBOL, SYMBOL_SWAP_SHORT), (int)SymbolInfoInteger(EA_SYMBOL, SYMBOL_SWAP_MODE),
                  (int)SymbolInfoInteger(EA_SYMBOL, SYMBOL_SPREAD), SymbolInfoDouble(EA_SYMBOL, SYMBOL_TRADE_CONTRACT_SIZE), inp_FcGate ? "on" : "off"));
   }
};

#endif
