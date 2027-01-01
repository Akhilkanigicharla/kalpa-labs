// OneWatch.mqh - Kalpa Labs b7, A659: what keeps KalpaOne safe when nobody looks: one chart only, a heartbeat file, a word when prices stop, and the weekend's own-trades and price files for the relearn.
input group "Watching"
input int    InpStaleMinutes    = 5;        // say so when the market is open and no price came for this long
input bool   InpAlerts          = true;     // alerts in the terminal (and on the phone when the terminal is set up for it)
datetime beat = 0, staleTill = 0, exported = 0; bool lockMine = false;

void Say(const string what) { Log("ALERT;" + what); if(InpAlerts) { Alert("KalpaOne: " + what); if(TerminalInfoInteger(TERMINAL_NOTIFICATIONS_ENABLED)) SendNotification("KalpaOne: " + what); } }

bool LockIn()                                                                                                          // a second chart with the same numbers would double every order
  {
   string a = GV("LC", InpMagicBase), b = GV("LT", InpMagicBase); if(GlobalVariableCheck(a) && GlobalVariableGet(a) != (double)(ChartID() % 1000000007) && TimeLocal() - (datetime)GlobalVariableGet(b) < 90) { Alert("KalpaOne already runs on another chart with the same magic numbers"); return false; }
   GlobalVariableSet(a, (double)(ChartID() % 1000000007)); GlobalVariableSet(b, (double)TimeLocal()); lockMine = true; return true;
  }

bool MarketOpen()
  {
   MqlDateTime x; TimeToStruct(TimeTradeServer(), x); datetime from, to, s = x.hour * 3600 + x.min * 60 + x.sec; for(uint i = 0; i < 4; i++) { if(!SymbolInfoSessionTrade(_Symbol, (ENUM_DAY_OF_WEEK)x.day_of_week, i, from, to)) break; if(s >= from + 600 && s < to - 60) return true; } return false;
  }

void Status()                                                                                                          // for the watcher on the server and for Akhil's page: no account number in it
  {
   int n = 0; for(int i = PositionsTotal() - 1; i >= 0; i--) if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) >= InpMagicBase && PositionGetInteger(POSITION_MAGIC) < InpMagicBase + ONE_N) n++; int opened, lost; Today(opened, lost, 0);
   int h = FileOpen("kalpa_one_status.json", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return; string s = lastSaid; StringReplace(s, "\"", "'"); StringReplace(s, "\\", "/");
   FileWriteString(h, StringFormat("{\"time\":\"%s\",\"connected\":%s,\"trading_allowed\":%s,\"kill\":%s,\"open_trades\":%d,\"trades_today\":%d,\"closed_today\":%.2f,\"open_risk_pct\":%.2f,\"lot_brain\":\"%s\",\"half_brain\":\"%s\",\"last\":\"%s\"}", TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS), TerminalInfoInteger(TERMINAL_CONNECTED) ? "true" : "false", TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && MQLInfoInteger(MQL_TRADE_ALLOWED) ? "true" : "false", Killed() ? "true" : "false", n, opened, ownDay, 100 * OpenRisk() / MathMax(1.0, AccountInfoDouble(ACCOUNT_EQUITY)), lotFile.on ? TimeToString(lotFile.monday, TIME_DATE) : "built in", halfFile.on ? TimeToString(halfFile.monday, TIME_DATE) : "built in", s)); FileClose(h);
  }

void Bars2File(const string sym, const ENUM_TIMEFRAMES tf, const int want, const string file)
  {
   if(!SymbolSelect(sym, true)) return; MqlRates r[]; int n = CopyRates(sym, tf, 0, want, r); if(n <= 0) return; int h = FileOpen(file, FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return;
   FileWriteString(h, "server_time,open,high,low,close,ticks,spread\r\n"); for(int i = 0; i < n; i++) FileWriteString(h, StringFormat("%s,%.3f,%.3f,%.3f,%.3f,%d,%d\r\n", TimeToString(r[i].time, TIME_DATE | TIME_MINUTES), r[i].open, r[i].high, r[i].low, r[i].close, (int)r[i].tick_volume, r[i].spread)); FileClose(h);
  }

// every closed trade of every Kalpa bot of the account with its own first risk: what the brain learns from at the weekend. No account number in it
void Trades2File()
  {
   if(!HistorySelect(0, TimeCurrent() + 60)) return; int h = FileOpen("kalpa_closed_trades.csv", FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return; FileWriteString(h, "magic,in_time,out_time,side,lot,entry,exit,dollars,first_risk_dollars\r\n"); int n = HistoryDealsTotal();
   for(int i = 0; i < n; i++)
     {
      ulong d = HistoryDealGetTicket(i); if(HistoryDealGetString(d, DEAL_SYMBOL) != _Symbol || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue; long id = HistoryDealGetInteger(d, DEAL_POSITION_ID); double risk = GlobalVariableCheck("KBR_" + IntegerToString(id)) ? GlobalVariableGet("KBR_" + IntegerToString(id)) : 0;
      for(int j = i - 1; j >= 0; j--)
        {
         ulong a = HistoryDealGetTicket(j); if(HistoryDealGetInteger(a, DEAL_POSITION_ID) != id || HistoryDealGetInteger(a, DEAL_ENTRY) != DEAL_ENTRY_IN) continue;
         FileWriteString(h, StringFormat("%d,%s,%s,%d,%.2f,%.2f,%.2f,%.2f,%.2f\r\n", (int)HistoryDealGetInteger(a, DEAL_MAGIC), TimeToString((datetime)HistoryDealGetInteger(a, DEAL_TIME), TIME_DATE | TIME_SECONDS), TimeToString((datetime)HistoryDealGetInteger(d, DEAL_TIME), TIME_DATE | TIME_SECONDS), HistoryDealGetInteger(a, DEAL_TYPE) == DEAL_TYPE_BUY ? 1 : -1, HistoryDealGetDouble(d, DEAL_VOLUME), HistoryDealGetDouble(a, DEAL_PRICE), HistoryDealGetDouble(d, DEAL_PRICE), HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) + HistoryDealGetDouble(a, DEAL_COMMISSION), risk)); break;
        }
     } FileClose(h);
  }

void WatchTimer()                                                                                                      // once a second, also when no price comes
  {
   if(TimeLocal() - beat < 30) return; beat = TimeLocal(); if(lockMine) GlobalVariableSet(GV("LT", InpMagicBase), (double)TimeLocal()); BrainNews(lotFile, "kalpa_brain_lot.bin", FB_NAMES, 1); BrainNews(halfFile, "kalpa_brain_half.bin", HF_NAMES, 10); Status(); bool open = MarketOpen(); long age = (long)TimeTradeServer() - SymbolInfoInteger(_Symbol, SYMBOL_TIME);
   if(open && age > InpStaleMinutes * 60 && TimeLocal() > staleTill) { staleTill = TimeLocal() + 3600; Say(StringFormat("no gold price for %d minutes while the market is open%s", (int)(age / 60), TerminalInfoInteger(TERMINAL_CONNECTED) ? "" : ", the terminal is not connected")); }
   if(open && (!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) || !MQLInfoInteger(MQL_TRADE_ALLOWED)) && TimeLocal() > staleTill) { staleTill = TimeLocal() + 3600; Say("automatic trading is switched off in the terminal"); }
   MqlDateTime x; TimeToStruct(TimeTradeServer(), x); datetime day = TimeTradeServer() - TimeTradeServer() % 86400; if((x.day_of_week == 6 || x.day_of_week == 0) && exported != day && x.hour >= 1) { exported = day; Bars2File(_Symbol, PERIOD_M1, 60000, "kalpa_m1.csv"); Bars2File("EURUSD", PERIOD_H1, 1500, "kalpa_h1_EURUSD.csv"); Bars2File("USDJPY", PERIOD_H1, 1500, "kalpa_h1_USDJPY.csv"); Bars2File("XAGUSD", PERIOD_H1, 1500, "kalpa_h1_XAGUSD.csv"); Trades2File(); Log("WEEKEND;prices and closed trades written for the relearn"); }
  }
