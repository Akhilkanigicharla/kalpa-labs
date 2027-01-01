//+------------------------------------------------------------------+
//| KalpaExtra.mq5 - Kalpa Labs b7, A650 (1 Jan 2027)                 |
//| The everything version, second half: the reel, course and public  |
//| bot rules that the running bot's code doesn't hold, 62 of them,   |
//| each with its own magic number. Written from the Python tests in  |
//| 07-trading/research (names beside each rule). Demo only, 0.01 lot.|
//| Clock = the broker's server time = New York + 7 hours.            |
//| Simulated, everything together LOSES money. Not investment advice.|
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
#include "KalpaKit.mqh"
#include "KalpaRules.mqh"

int OnInit()
  {
   int r = KitInit(); if(r != INIT_SUCCEEDED) return r; if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0) { Alert("KalpaExtra: not gold"); return INIT_FAILED; }
   Names(); for(int i = 0; i < 7; i++) last[i] = iTime(_Symbol, TFs[i], 0);      // a restart never acts on a bar that closed before it
   return INIT_SUCCEEDED;
  }

void KalpaReady() { Print("KalpaExtra start: 62 rules, demo only"); }

void OnTick()
  {
   if(kAcct != 1) return;                                                          // A604
   datetime d = iTime(_Symbol, PERIOD_D1, 0); if(d == 0 || Bars(_Symbol, PERIOD_D1) < 310 || Bars(_Symbol, PERIOD_H4) < 300) return; bool n[7]; bool nd = d != dayNow; if(nd) { NewDay(d); DayReset(d - KSkew(d)); }
   for(int i = 0; i < 7; i++) { datetime t = iTime(_Symbol, TFs[i], 0); n[i] = t != last[i]; last[i] = t; }
   Manage(n[1]); MqlDateTime x; TimeToStruct(TimeCurrent(), x); if(x.day_of_week == 0 || x.day_of_week == 6) return;
   datetime now = TimeCurrent(), w = d - KSkew(d); Levels(n[3] || n[4] || n[5] || nd, w, now); if(!n[0]) return;
   Minute(w, now); if(n[1]) Five(w, now); if(n[2]) Quarter(w, now); if(n[6]) Half(); if(n[3]) Hour(now); if(now >= w + 7200 && !dailyDone) { dailyDone = true; if(now < w + 7200 + 1800) Daily(); }
  }
//+------------------------------------------------------------------+
