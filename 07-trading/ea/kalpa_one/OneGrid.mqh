// OneGrid.mqh - Kalpa Labs b7, A669: a grid that is really a grid, line for line the one in ea/kalpa_gold4/Gold4Grid.mqh. Research: 07-trading/research/real-grid-2027-01-02.md.
input group "The grid"
input int    InpGridOrders     = 5;        // orders for each grid signal; where the grid doesn't fit its ceiling it is left out, never cut to one order
input int    InpGridWay        = 2;        // 2: one risk at a time, the next order only when the one before is covered. 1: all orders wait from the start, as gold moves the right way
input double InpGridCapPct     = 1.0;      // the most one whole grid may lose, % of the account. 0.01 for each order must stay under it, or the grid is left out (and logged)
input bool   InpGridFollows    = false;    // true: the formula's own trade is the grid's first order, the grid only adds the next ones. false: the grid opens a first order of its own beside it

// what a whole grid risks when every order fills, each at its own stop: dollars an ounce. Way 2 never has two orders at risk
double LadderRisk(const double R, const int n) { return InpGridWay == 2 ? R : R * n; }

// the lot of each order: the budget times the brain's answer, 0.01 at least where the whole grid stays under its own ceiling, never over it. 0 = no grid at all
double GridLot(const double budget, const double size, const double R, const double perDollar, const double eq, const int n)
  {
   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP), mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), whole = LadderRisk(R, n) * perDollar; if(whole <= 0) return 0;
   double lot = MathMax(mn, MathFloor(budget * size / (whole + 0.2 * perDollar) / step + 1e-9) * step), most = MathFloor(eq * InpGridCapPct / 100 / whole / step + 1e-9) * step; lot = MathMin(MathMin(lot, most), InpMaxLot); return lot < mn - 1e-9 ? 0 : NormalizeDouble(lot, 2);
  }

int OrderNumber(const string comment) { int i = StringFind(comment, " L"); return i < 0 ? 1 : MathMax(1, (int)StringToInteger(StringSubstr(comment, i + 2))); }

// the formula's open trade of this part, when the grid follows it: a new one starts a new grid, once the last grid's own orders are gone. Too big for the ceiling: no grid, and the log says so
ulong Followed(const int id, const int own, int &had)
  {
   ulong f = 0; for(int i = PositionsTotal() - 1; i >= 0 && f == 0; i--) { ulong k = PositionGetTicket(i); if(k != 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagicBase + id - 10) f = k; }
   ulong last = GlobalVariableCheck(GV("F", id)) ? (ulong)GlobalVariableGet(GV("F", id)) : 0; if(f == 0 || f == last) return f; if(own > 0) return 0;
   if(!GlobalVariableCheck(GV("R", (long)f)) || !PositionSelectByTicket(f)) return 0; double risk = GlobalVariableGet(GV("R", (long)f)) * Money() * PositionGetDouble(POSITION_VOLUME), most = AccountInfoDouble(ACCOUNT_EQUITY) * InpGridCapPct / 100; bool fits = risk <= most; had = fits ? 1 : InpGridOrders;
   GlobalVariableSet(GV("F", id), (double)f); GlobalVariableSet(GV("N", id), had); GlobalVariablesFlush(); Log(StringFormat("%s;%s;the formula's trade is order 1;each order may lose %.2f dollars;the ceiling is %.2f", fits ? "GRID FOLLOWS" : "NOT TAKEN;no room for a real grid", PartName(id), risk, most)); return f;
  }

// way 2: the next order goes in only when the newest one's stop covers it, with the same lot, the same distance to its own stop and the same goal
void Chain()
  {
   static datetime told = 0, tried = 0; if(InpGridWay != 2 || InpGridOrders < 2) return;
   for(int id = 10; id < 14; id++)
     {
      if(!OneOn(id)) continue; int had = GlobalVariableCheck(GV("N", id)) ? (int)GlobalVariableGet(GV("N", id)) : 1, own = 0; ulong newest = 0;
      for(int i = PositionsTotal() - 1; i >= 0; i--)
        {
         ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol || PositionGetInteger(POSITION_MAGIC) != InpMagicBase + id) continue;
         int q = OrderNumber(PositionGetString(POSITION_COMMENT)); own++; if(q > had) had = q; if(q == had) newest = k;
        }
      if(InpGridFollows) { ulong f = Followed(id, own, had); if(f != 0 && had == 1) newest = f; }
      if(newest == 0 || had >= InpGridOrders || !PositionSelectByTicket(newest)) continue;
      int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), lot = PositionGetDouble(POSITION_VOLUME), R = GlobalVariableCheck(GV("R", (long)newest)) ? GlobalVariableGet(GV("R", (long)newest)) : 0;
      if(R <= 0 || sl <= 0 || s * (sl - e) < 0) continue;                                                                // not covered yet
      double a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID), p = s > 0 ? a : b, far = s * ((s > 0 ? b : a) - e) / R; string name = PartName(id), why = "";
      if(far > 1.0 || (tp > 0 && s * (tp - p) <= 0)) { GlobalVariableSet(GV("N", id), InpGridOrders); Log(StringFormat("GRID ENDS;%s;gold is %.2fR past order %d, too far for the next", name, far, had)); continue; }
      if(far < 0.25) continue;                                                                                           // gold came back to the stop: wait
      int opened, lost; Today(opened, lost, id); why = Killed() ? "kill switch" : TimeCurrent() < pauseTill ? "pause after refused orders" : a - b > InpMaxSpread ? "spread" : opened + Waiting() >= InpMaxDay ? "trades a day" : R * Money() * lot > Room(AccountInfoDouble(ACCOUNT_EQUITY), OpenRisk()) ? "2% limit or the firm's limit" : "";
      if(why != "") { if(TimeCurrent() - told >= 300) { told = TimeCurrent(); Log(StringFormat("GRID WAITS;%s;order %d of %d;%s", name, had + 1, InpGridOrders, why)); } continue; }
      if(TimeCurrent() - tried < 5) continue; tried = TimeCurrent(); bool ok = Send(id, s, lot, p - s * R, tp, StringFormat(" L%d", had + 1)); if(ok) { GlobalVariableSet(GV("N", id), had + 1); GlobalVariablesFlush(); }
      Log(StringFormat("%s;%s;order %d of %d at %.2f;stop %.2f;lot %.2f;the one before is covered at %.2f", ok ? "GRID" : "GRID REFUSED", name, had + 1, InpGridOrders, p, p - s * R, lot, sl));
     }
  }
