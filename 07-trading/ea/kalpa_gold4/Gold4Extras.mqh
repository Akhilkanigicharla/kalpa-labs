// Gold4Extras.mqh - Kalpa Labs b7: the martingale and the buy and sell hedge of KalpaGold4, rows 5 and 4 of research/fourteen.py. Off unless their settings are on.
int LosersInARow()                                                                     // of this bot's own closed trades, newest first
  {
   int n = 0; if(!HistorySelect(TimeCurrent() - 120 * 86400, TimeCurrent() + 60)) return 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0 && n < 2; i--)
     {
      ulong d = HistoryDealGetTicket(i); long m = HistoryDealGetInteger(d, DEAL_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + NPART || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue;
      if(HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) > 0) break; n++;
     }
   return n;
  }

string HV(const int part, const string what) { return "G4H" + what + "_" + IntegerToString(InpMagicBase + part); }      // the hedge's own notes outlive a restart

bool Order(const int part, const int side, const double lot, const double stop, const double tp, const string tag)
  {
   T.SetExpertMagicNumber(InpMagicBase + part); string c = "G4 " + PName[part] + tag; bool ok = side > 0 ? T.Buy(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, c) : T.Sell(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, c);
   return ok && (T.ResultRetcode() == TRADE_RETCODE_DONE || T.ResultRetcode() == TRADE_RETCODE_DONE_PARTIAL);
  }

// the third order of the hedge: 4 times the lot, with the move, once gold is half a risk away from where both sides went in
void Hedge()
  {
   for(int part = 0; part < NPART; part++)
     {
      if(!GlobalVariableCheck(HV(part, "E"))) continue; if(!Mine(part) || Killed()) { GlobalVariableDel(HV(part, "E")); continue; }
      double e = GlobalVariableGet(HV(part, "E")), R = GlobalVariableGet(HV(part, "R")), lot = MathMin(InpMaxLot, 4 * GlobalVariableGet(HV(part, "L"))), a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID); int s = a >= e + 0.5 * R ? 1 : b <= e - 0.5 * R ? -1 : 0; if(s == 0) continue;
      GlobalVariableDel(HV(part, "E")); double eq = AccountInfoDouble(ACCOUNT_EQUITY), atRisk = OpenRisk(), room = MathMin(eq * InpOpenRiskCapPct / 100 - atRisk, FirmRoom(eq, atRisk)), p = s > 0 ? a : b, per = MoneyPerDollar(); string why = a - b > InpMaxSpread ? "spread" : "";
      if(R * per * lot > room) { lot = MathFloor(room / (R * per) / 0.01 + 1e-9) * 0.01; if(lot < 0.01) why = "2% limit or the firm's limit"; }
      bool ok = why == "" && Order(part, s, lot, p - s * R, 0, " 4x"); Log(StringFormat("%s;%s;%s;4x order;entry %.2f;stop %.2f;lot %.2f;%s", ok ? "IN" : "NOT TAKEN", PName[part], s > 0 ? "buy" : "sell", p, p - s * R, lot, why));
     }
  }
