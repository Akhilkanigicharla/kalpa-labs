//+------------------------------------------------------------------+
//| KalpaHalf.mq5 - Kalpa Labs b7, A657 (1 Jan 2027)                  |
//| The half-hour part of the version for about 10 trades a day:      |
//| every half hour the brain scores a buy and a sell, and the better |
//| side goes in when its chance to end above zero is among the best  |
//| of the last two years and its expected result is above zero.      |
//| Stop 2 times the hourly range. Akhil's stop steps on every trade, |
//| no target, and after 1,440 minutes of trading it closes only in   |
//| profit: only the stop closes a loser. The brain picks the lot.    |
//| Runs beside KalpaGold4 (formula and grid); 2% open risk over all. |
//| Clock = the broker's server time = New York + 7 hours.            |
//| Simulated, it LOST in 2022 to 2024. Demo only. Not investment     |
//| advice.                                                           |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
#define KIT_MAGIC  770900                  // magic = 770900 + the half hour of the day, 0 to 47
#define KIT_FROM   770400                  // the formula and the grid count in the day's 15 too
#define KIT_TO     770599
#define KIT_LOG    "kalpa_half_log.csv"
#define KIT_OWNDAY true
#include "../kalpa_everything/KalpaKit.mqh"
#include "HalfCuts.mqh"
#include "HalfPapers.mqh"
#include "HalfTrees.mqh"

#define HALF_ENTER(slot, side, dist, size) Enter(slot, side, 0, dist, 0, 0, size)
#include "HalfLook.mqh"

datetime slotNow = 0;                      // the half hour that was already looked at

void KalpaReady() { if(ask_ >= 0) PrintFormat("KalpaHalf start: asked for %d trades a day, least chance %.4f, slow trend %.6f +/- %.6f", InpAsked, HF_CUT[ask_], HF_TREND_MEAN, HF_TREND_SD); }

int OnInit()
  {
   int r = KitInit(); if(r != INIT_SUCCEEDED) return r; if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0) { Alert("KalpaHalf: not gold"); return INIT_FAILED; }
   if(!HalfInit()) return INIT_PARAMETERS_INCORRECT; for(int i = 0; i < 48; i++) RName[i] = SlotName(i); if(kAcct == 1) KalpaReady(); return INIT_SUCCEEDED;      // A604: the start line needs ask_
  }

bool OwnExit(const int rule, const int side, const double entry, const datetime opened) { return iBarShift(_Symbol, PERIOD_M1, opened, false) >= 1440; }

void OnTick()
  {
   if(kAcct != 1) return;                                                          // A604
   datetime d = iTime(_Symbol, PERIOD_D1, 0), t = iTime(_Symbol, PERIOD_M1, 0); if(d == 0 || t == 0 || Bars(_Symbol, PERIOD_D1) < 130 || Bars(_Symbol, PERIOD_H1) < 800) return; if(d != dayNow) NewDay(d); static datetime five = 0; datetime m5 = iTime(_Symbol, PERIOD_M5, 0); Manage(m5 != five); five = m5;
   MqlDateTime x; TimeToStruct(TimeCurrent(), x); if(x.day_of_week == 0 || x.day_of_week == 6) return; datetime slot = t - t % 1800; if(slot == slotNow) return;
   if(t - slot >= 300) { slotNow = slot; return; }                                         // started late in this half hour: the next one
   if(SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID) > InpMaxSpread) return; slotNow = slot; Look(t);
  }
//+------------------------------------------------------------------+
