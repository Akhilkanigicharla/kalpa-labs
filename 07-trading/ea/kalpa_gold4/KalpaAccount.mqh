// KalpaAccount.mqh - Kalpa Labs A603/A604 (1 Jan 2027, demo). At a terminal start the charts load before the broker has filled in the
// account: on the demo, 1 Jan 13:17 UTC, KalpaGold4 read "not hedging" 1.5 s before the journal said "demo account - hedging mode" and
// refused. So no Kalpa bot refuses or trades on a blank account: it checks every 5 s, trades nothing until the check passes, and refuses
// (and leaves the chart) only when the account is still not a demo hedging account 60 s after the start. Include after the inputs.
#ifndef KALPA_ACCOUNT_MQH
#define KALPA_ACCOUNT_MQH
int      kAcct = -1;                       // -1 not known yet, 0 refused, 1 checked: no trade before 1
datetime kStart = 0;
void KalpaReady();                         // each bot: what to do once the account is checked (its start line)

int KalpaAccount(const bool demoOnly)
  {
   if(kStart == 0) kStart = TimeLocal();
   if(!MQLInfoInteger(MQL_TESTER) && (!TerminalInfoInteger(TERMINAL_CONNECTED) || AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0)) return -1;   // the tester has no connection
   bool demo = AccountInfoInteger(ACCOUNT_TRADE_MODE) == ACCOUNT_TRADE_MODE_DEMO, hedge = AccountInfoInteger(ACCOUNT_MARGIN_MODE) == ACCOUNT_MARGIN_MODE_RETAIL_HEDGING;
   if((demo || !demoOnly) && hedge) return 1;
   if(TimeLocal() - kStart < 60) return -1;                                   // the broker may still be filling in the account
   Print(demoOnly && !demo ? "Kalpa refuses: this is not a demo account" : "Kalpa refuses: it needs a hedging account, so its trades stay apart from the other bots'");
   return 0;
  }

bool KalpaStart(const bool demoOnly)       // from OnInit; false = refuse now
  {
   kAcct = KalpaAccount(demoOnly); if(kAcct == 0) return false;
   if(kAcct == 1) KalpaReady(); else { Print("Kalpa waits: the account is not filled in yet; it checks every 5 s and trades nothing before"); EventSetTimer(5); }
   return true;
  }

#ifndef KALPA_OWN_TIMER                    // KalpaOne has a timer of its own that does the same
void OnTimer()
  {
   if(kAcct == 1) { EventKillTimer(); return; }
   kAcct = KalpaAccount(InpDemoOnly); if(kAcct < 0) return;
   EventKillTimer(); if(kAcct == 0) ExpertRemove(); else KalpaReady();
  }
#endif
#endif
