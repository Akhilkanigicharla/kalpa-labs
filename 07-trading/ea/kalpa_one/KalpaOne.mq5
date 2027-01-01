//+------------------------------------------------------------------+
//| KalpaOne.mq5 - Kalpa Labs b7, A659 (1 Jan 2027)                   |
//| Akhil: "Combine all of them build one final production grade".    |
//| One bot, one settings file, one range of magic numbers. Parts:    |
//| the joined formula, its grid, its martingale, its hedge with the  |
//| 4x order, 62 reel and public bot rules, the half-hour brain (the  |
//| 67% version) and the 33 setups of the running bot.                |
//| One brain picks every lot and learns again each weekend; one 2%   |
//| limit over the account; at most 15 trades a day; his stop steps   |
//| on every trade; only the stop closes a losing trade.              |
//| Clock = the broker's server time = New York + 7 hours.            |
//| Simulated, no mix of the parts passed the marks for real money    |
//| (research/one-bot-2027-01-02.md). Demo only. Not investment       |
//| advice.                                                           |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
#include "OneCore.mqh"
#include "OneParts.mqh"
#include "OneFormula.mqh"
#include "OneRules.mqh"
#include "OneSetups.mqh"
#include "OneWatch.mqh"
#include "OneBank.mqh"
datetime lastM5 = 0, lastH4 = 0; bool setupsOn = false;

string PartName(const int id) { return id < 40 ? FName[id % 10] + FWay[id / 10] : id < 100 ? "part " + IntegerToString(id) : id < 164 ? RName[id - 100] : id >= 200 && id < 248 ? SlotName(id - 200) : "part " + IntegerToString(id); }

bool OwnEnd(const int id, const int side, const double entry, const datetime opened)
  {
   if(id < 40) return FormulaEnd(id % 10, side, opened); if(id < 200) return OwnExit(id - 100, side, entry, opened); return iBarShift(_Symbol, PERIOD_M1, opened, false) >= 1440;
  }

// the setups send their own orders, so the bot's shared limits are asked here before each of them
bool SetupMay(const int i)
  {
   if(!OneOn(300 + i) || Killed() || TimeCurrent() < pauseTill || InpNoOpposite || Room(AccountInfoDouble(ACCOUNT_EQUITY), OpenRisk()) <= 0) return false; int opened, lost; Today(opened, lost, 300 + i); return opened + Waiting() < InpMaxDay && lost < InpPartLosers && ownDay > -InpDayStopPct / 100 * dayStart;
  }

int OnInit()
  {
   int r = CoreInit(); if(r != INIT_SUCCEEDED) return r; if(!HalfInit()) return INIT_PARAMETERS_INCORRECT; if(!LockIn()) return INIT_FAILED; EventSetTimer(1); kAcct = KalpaAccount(InpDemoOnly); if(kAcct == 0) return INIT_FAILED;
   if(kAcct == 1) KalpaReady(); else Log("WAIT;the broker has not filled in the account yet; checked every second, no trade before"); return INIT_SUCCEEDED;
  }

void KalpaReady()                                                                                                      // once the account is there and checked
  {
   RulesStart();
   lastM5 = iTime(_Symbol, PERIOD_M5, 0); lastH4 = iTime(_Symbol, PERIOD_H4, 0); dayStart = AccountInfoDouble(ACCOUNT_EQUITY); PartsNews();
   if(InpSetups) { setupsOn = SetupsInit() == INIT_SUCCEEDED; EventSetTimer(1); if(!setupsOn) Say("the 33 setups did not start; every other part runs without them"); }
   Log(StringFormat("START;mode %d;most open risk %.1f%%;most trades a day %d;setups %s;spread %.2f", (int)InpMode, InpOpenRiskCapPct, InpMaxDay, setupsOn && ONE_WITH_SETUPS ? "in" : "out", SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID)));
  }

void OnDeinit(const int reason)
  {
   if(setupsOn) SetupsEnd(reason); EventKillTimer(); if(lockMine) { GlobalVariableDel(GV("LC", InpMagicBase)); GlobalVariableDel(GV("LT", InpMagicBase)); GlobalVariablesFlush(); Log("STOP;reason " + IntegerToString(reason) + ";open trades keep their stops at the broker"); }
  }

void OnTimer()
  {
   if(kAcct != 1) { kAcct = KalpaAccount(InpDemoOnly); if(kAcct < 0) return; if(kAcct == 0) { Alert("KalpaOne: not a demo hedging account"); ExpertRemove(); return; } KalpaReady(); }
   WatchTimer(); if(setupsOn) SetupsTimer();
  }

void OnTick()
  {
   if(kAcct != 1) return;
   datetime d = iTime(_Symbol, PERIOD_D1, 0); if(d == 0) return; if(d != dayNow) { NewDay(d); PartsNews(); } if(setupsOn) SetupsTick(); if(Bars(_Symbol, PERIOD_D1) < 60 || Bars(_Symbol, PERIOD_H4) < 60) return;
   datetime t5 = iTime(_Symbol, PERIOD_M5, 0), t4 = iTime(_Symbol, PERIOD_H4, 0); bool n5 = t5 != lastM5, n4 = t4 != lastH4; lastM5 = t5; lastH4 = t4; Bank(); Manage(n5); if(InpGrid) Chain(); if(OrdersTotal() > 0) CleanOrders(); if(InpHedge) Hedge();
   MqlDateTime x; TimeToStruct(d, x); if(x.day_of_week == 0 || x.day_of_week == 6) return; if(InpFormula || InpGrid || InpMartingale || InpHedge) { FiveDays(d); dayStartedLate = false; if(n5) Asia(d - KSkew(d)); if(n4) FourHours(); MonthStart(d); } if(InpRules) RulesTick(d); if(InpHalf) HalfTick();
  }
//+------------------------------------------------------------------+
