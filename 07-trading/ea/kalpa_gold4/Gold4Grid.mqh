// Gold4Grid.mqh - Kalpa Labs b7, A669: a grid that is really a grid. Research: 07-trading/research/real-grid-2027-01-02.md.
// Before this, a grid too big for one trade's budget became one order of 0.01: a second copy of the formula's trade. Now it is a grid or nothing.
input double InpGridCapPct     = 1.0;      // the most one whole grid may lose, % of the account. 0.01 for each order must stay under it, or the grid is left out (and logged)
input long   InpGridFollow     = 0;        // the formula chart's magic (770400): its own trade is the grid's first order, this chart only adds the next ones. 0 = this chart opens a first order of its own

string GN(const int part) { return "G4N_" + IntegerToString(InpMagicBase + part); }      // how many orders this part's grid has had: outlives a restart

// the lot of each order of a grid: the budget times the brain's answer, 0.01 at least where the whole grid stays under its own ceiling, never over it. 0 = no grid at all
double GridLot(const double budget, const double size, const double R, const double perDollar, const double eq, const int n)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), whole = LadderRisk(R, n) * perDollar; if(whole <= 0) return 0;
   double lot = MathMax(mn, MathFloor(budget * size / (whole + 0.2 * perDollar) / step + 1e-9) * step), most = MathFloor(eq * InpGridCapPct / 100 / whole / step + 1e-9) * step; lot = MathMin(MathMin(lot, most), InpMaxLot); return lot < mn - 1e-9 ? 0 : NormalizeDouble(lot, 2);
  }

int OrderNumber(const string comment) { int i = StringFind(comment, " L"); return i < 0 ? 1 : MathMax(1, (int)StringToInteger(StringSubstr(comment, i + 2))); }

string GF(const int part) { return "G4F_" + IntegerToString(InpMagicBase + part); }      // the formula's trade this part's grid follows
// the formula's open trade of this part: a new one starts a new grid, once the last grid's own orders are gone. Too big for the ceiling: no grid, and the log says so
ulong Followed(const int part, const int own, int &had)
  {
   ulong f = 0; for(int i = PositionsTotal() - 1; i >= 0 && f == 0; i--) { ulong k = PositionGetTicket(i); if(k != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpGridFollow + part) f = k; }
   ulong last = GlobalVariableCheck(GF(part)) ? (ulong)GlobalVariableGet(GF(part)) : 0; if(f == 0 || f == last) return f; if(own > 0) return 0;
   if(!GlobalVariableCheck("G4R_" + (string)f) || !PositionSelectByTicket(f)) return 0; double risk = GlobalVariableGet("G4R_" + (string)f) * MoneyPerDollar() * PositionGetDouble(POSITION_VOLUME), most = AccountInfoDouble(ACCOUNT_EQUITY) * InpGridCapPct / 100; bool fits = risk <= most; had = fits ? 1 : InpGrid;
   GlobalVariableSet(GF(part), (double)f); GlobalVariableSet(GN(part), had); GlobalVariablesFlush(); Log(StringFormat("%s;%s;the formula's trade is order 1;each order may lose %.2f dollars;the ceiling is %.2f", fits ? "GRID FOLLOWS" : "NOT TAKEN;no room for a real grid", PName[part], risk, most)); return f;
  }

// way 2, one risk at a time: the next order goes in only when the newest one's stop covers it (half its risk ahead), with the same lot, the same distance to its own stop and the same goal
void Chain()
  {
   static datetime told = 0, tried = 0; if(InpGridWay != 2 || InpGrid < 2 || InpHedge4) return;
   for(int part = 0; part < NPART; part++)
     {
      int had = GlobalVariableCheck(GN(part)) ? (int)GlobalVariableGet(GN(part)) : 1, own = 0; ulong newest = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagicBase + part) continue;
         int q = OrderNumber(PositionGetString(POSITION_COMMENT)); own++; if(q > had) had = q; if(q == had) newest = k;
        }
      if(InpGridFollow > 0) { ulong f = Followed(part, own, had); if(f != 0 && had == 1) newest = f; }
      if(newest == 0 || had >= InpGrid || !PositionSelectByTicket(newest)) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), lot = PositionGetDouble(POSITION_VOLUME), R = GlobalVariableCheck("G4R_" + (string)newest) ? GlobalVariableGet("G4R_" + (string)newest) : 0;
      if(R <= 0 || sl <= 0 || s * (sl - e) < 0) continue;                                 // not covered yet
      double a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID), p = s > 0 ? a : b, far = s * ((s > 0 ? b : a) - e) / R; string why = "";
      if(far > 1.0 || (tp > 0 && s * (tp - p) <= 0)) { GlobalVariableSet(GN(part), InpGrid); Log(StringFormat("GRID ENDS;%s;gold is %.2fR past order %d, too far for the next", PName[part], far, had)); continue; }
      if(far < 0.25) continue;                                                            // gold came back to the stop: wait
      int opened, lost; Today(opened, lost, part); if(Killed()) why = "kill switch"; else if(a - b > InpMaxSpread) why = "spread"; else if(opened >= InpMaxDay) why = "trades a day"; else if(R * MoneyPerDollar() * lot > MathMin(AccountInfoDouble(ACCOUNT_EQUITY) * InpOpenRiskCapPct / 100 - OpenRisk(), FirmRoom(AccountInfoDouble(ACCOUNT_EQUITY), OpenRisk()))) why = "2% limit or the firm's limit";
      if(why != "") { if(TimeCurrent() - told >= 300) { told = TimeCurrent(); Log(StringFormat("GRID WAITS;%s;order %d of %d;%s", PName[part], had + 1, InpGrid, why)); } continue; }
      if(TimeCurrent() - tried < 5) continue; tried = TimeCurrent(); string c = StringFormat("G4 %s L%d", PName[part], had + 1); double st = Norm(p - s * R); T.SetExpertMagicNumber(InpMagicBase + part);
      bool ok = s > 0 ? T.Buy(lot, _Symbol, 0, st, tp, c) : T.Sell(lot, _Symbol, 0, st, tp, c); ok = ok && (T.ResultRetcode() == TRADE_RETCODE_DONE || T.ResultRetcode() == TRADE_RETCODE_DONE_PARTIAL);
      if(ok) { GlobalVariableSet(GN(part), had + 1); GlobalVariablesFlush(); } Log(StringFormat("%s;%s;order %d of %d at %.2f;stop %.2f;lot %.2f;the one before is covered at %.2f", ok ? "GRID" : "GRID REFUSED " + T.ResultRetcodeDescription(), PName[part], had + 1, InpGrid, p, st, lot, sl));
     }
  }
