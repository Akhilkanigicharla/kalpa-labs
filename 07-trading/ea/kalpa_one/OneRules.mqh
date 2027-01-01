// OneRules.mqh - Kalpa Labs b7, A659: gives the 62 rules of KalpaExtra (kalpa_everything/KalpaRules*.mqh, unchanged) and the half-hour brain of KalpaHalf (kalpa_half, unchanged) to KalpaOne's engine.
input group "Rules and half hours"
input double InpRuleRisk       = 0.25;     // % of equity at risk in a rule's or a setup's trade of normal size
input double InpHalfRisk       = 0.25;     // % of equity at risk in a half-hour trade of normal size
#define NRULE 64
string RName[NRULE];

bool Mine(const int rule) { return Count(100 + rule) > 0; }

void Enter(const int rule, const int side, const double stop, const double dist = 0, const datetime until = 0, const double goal = 0)
  {
   SWant w = Want(100 + rule, side, stop, dist, InpRuleRisk); w.until = until; w.goal = goal; Open(w);
  }

#include "../kalpa_everything/KalpaRules.mqh"

void HalfIn(const int slot, const int side, const double dist, const double size) { SWant w = Want(200 + slot, side, 0, dist, InpHalfRisk); w.size = size; Open(w); }
#define HALF_ENTER(slot, side, dist, size) HalfIn(slot, side, dist, size)
#include "../kalpa_half/HalfCuts.mqh"
#include "../kalpa_half/HalfPapers.mqh"
#include "../kalpa_half/HalfTrees.mqh"
#include "../kalpa_half/HalfLook.mqh"

datetime rulesDay = 0, slotNow = 0;
void RulesStart() { Names(); for(int i = 0; i < 7; i++) last[i] = iTime(_Symbol, TFs[i], 0); }                                     // a restart never acts on a bar that closed before it

void RulesTick(const datetime d)                                                                                       // as KalpaExtra.mq5's OnTick
  {
   if(Bars(_Symbol, PERIOD_D1) < 260 || Bars(_Symbol, PERIOD_H4) < 300) return; bool n[7], nd = d != rulesDay; if(nd) { rulesDay = d; DayReset(d - KSkew(d)); } for(int i = 0; i < 7; i++) { datetime t = iTime(_Symbol, TFs[i], 0); n[i] = t != last[i]; last[i] = t; }
   datetime now = TimeCurrent(), w = d - KSkew(d); Levels(n[3] || n[4] || n[5] || nd, w, now); if(!n[0]) return; Minute(w, now); if(n[1]) Five(w, now); if(n[2]) Quarter(w, now); if(n[6]) Half(); if(n[3]) Hour(now); if(now >= w + 7200 && !dailyDone) { dailyDone = true; if(now < w + 7200 + 1800) Daily(); }
  }

void HalfTick()                                                                                                        // as KalpaHalf.mq5's OnTick
  {
   datetime t = iTime(_Symbol, PERIOD_M1, 0); if(t == 0 || Bars(_Symbol, PERIOD_D1) < 130 || Bars(_Symbol, PERIOD_H1) < 800 || !OneOn(200)) return; datetime slot = t - t % 1800; if(slot == slotNow) return; if(t - slot >= 300) { slotNow = slot; return; }
   if(SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID) > InpMaxSpread) return; slotNow = slot; Look(t);
  }
