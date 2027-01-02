// OneOrders.mqh - Kalpa Labs b7, A659: how KalpaOne opens a trade (one order, a grid, or a buy and a sell together) and looks after it until it closes.
#include "OneGrid.mqh"

// the other orders of a grid: same size, own stop, added as gold moves the right way; they wait only as long as the first trade is open
void Ladder(const int id, const int side, const double e, const double R, const double tp, const double lot, const int n)
  {
   double gap = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point; T.SetExpertMagicNumber(InpMagicBase + id);
   for(int k = 1; k < n; k++)
     {
      double p = Norm(e + side * R * k / n), st = Norm(p - side * R); if(side > 0 ? p < SymbolInfoDouble(_Symbol, SYMBOL_ASK) + gap : p > SymbolInfoDouble(_Symbol, SYMBOL_BID) - gap) continue; string c = StringFormat("K1 %s L%d", PartName(id), k + 1);
      bool ok = side > 0 ? T.BuyStop(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c) : T.SellStop(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c); Log(StringFormat("%s;%s;order %d of %d at %.2f;stop %.2f", ok ? "WAITING" : "REFUSED", PartName(id), k + 1, n, p, st));
     }
  }

// waiting orders go as soon as the first trade of their signal is closed, or the kill switch is on
void CleanOrders()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong o = OrderGetTicket(i); if(o == 0 || OrderGetString(ORDER_SYMBOL) != _Symbol) continue; long m = OrderGetInteger(ORDER_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + 300) continue; string first = "K1 " + PartName((int)(m - InpMagicBase)); bool open = false;
      for(int j = PositionsTotal() - 1; j >= 0 && !open; j--) open = PositionGetTicket(j) > 0 && PositionGetInteger(POSITION_MAGIC) == m && PositionGetString(POSITION_COMMENT) == first; if(!open || Killed()) T.OrderDelete(o);
     }
  }

int LosersInARow(const int id)                                                                                         // of this group's own closed trades, newest first
  {
   int n = 0; if(!HistorySelect(TimeCurrent() - 120 * 86400, TimeCurrent() + 60)) return 0;
   for(int i = HistoryDealsTotal() - 1; i >= 0 && n < 2; i--)
     {
      ulong d = HistoryDealGetTicket(i); long m = HistoryDealGetInteger(d, DEAL_MAGIC) - InpMagicBase; if(m < First(id) || m > Last(id) || HistoryDealGetInteger(d, DEAL_ENTRY) != DEAL_ENTRY_OUT) continue;
      if(HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) > 0) break; n++;
     } return n;
  }

int Waiting()                                                                                                          // orders of this bot that wait for their price: they count as trades of the day already
  {
   int n = 0; for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderGetTicket(i) > 0 && OrderGetInteger(ORDER_MAGIC) >= InpMagicBase && OrderGetInteger(ORDER_MAGIC) < InpMagicBase + ONE_N && OrderGetString(ORDER_SYMBOL) == _Symbol) n++; for(int h = 30; h < 34; h++) if(GlobalVariableCheck(GV("HE", h))) n++; return n;      // a hedge's 4x order that may still come counts too
  }

// every part's trade goes through here
bool Open(SWant &w)
  {
   int id = w.id, side = w.side; if(!OneOn(id) || Count(id) > 0 || TimeCurrent() - lastTry[id] < 60) return false; lastTry[id] = TimeCurrent();
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), e = side > 0 ? ask : bid, stop = w.stop > 0 ? w.stop : e - side * w.dist, R = side * (e - stop), eq = AccountInfoDouble(ACCOUNT_EQUITY), atRisk = OpenRisk(), room = Room(eq, atRisk), per = Money(), lot = InpFixedLot, mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), size = w.size;
   int opened, lost, n = MathMax(1, w.orders); Today(opened, lost, id); opened += Waiting();
   string why = Killed() ? "kill switch" : TimeCurrent() < pauseTill ? "pause after refused orders" : OppositeOpen(side) || (InpNoOpposite && w.both) ? "the firm forbids a buy and a sell at once" : R < 1.5 ? "stop too near" : ask - bid > InpMaxSpread ? "spread" : opened + (w.both ? 2 : 0) >= InpMaxDay ? "trades a day" : lost >= InpPartLosers ? "two losers today" : ownDay <= -InpDayStopPct / 100 * dayStart ? "day stop" : InpDayEquityPct > 0 && eq <= dayStart * (1 - InpDayEquityPct / 100) ? "the account is down for the day" : "";
   if(why == "" && InpFixedLot <= 0)
     {
      if(size <= 0) size = BrainSize(InpMagicBase + First(id), InpMagicBase + Last(id), InpMagicBase + id, side, R); else brainSaid = StringFormat("half-hour brain %.1fx", size);
      if(id >= 20 && id < 30) { int q = LosersInARow(id); size *= q == 0 ? 0.25 : q == 1 ? 0.5 : 1.0; brainSaid += StringFormat(", %d losers in a row", q); } if(id >= 100 && id < 200 && vegaWay != 0) { size *= 1 + 0.5 * side * vegaWay; brainSaid += side * vegaWay > 0 ? ", vega agrees" : ", vega against"; }
      lot = n > 1 ? GridLot(w.budget / w.units, size, R, per, eq, n) : DynamicLot(w.budget / w.units, size, R, per, InpMaxLot);       // A669: a grid or nothing, never one order in its name
      if(n > 1 && lot < mn) why = StringFormat("no room for a real grid: %.2f at 0.01 each is over %.1f%% of the account", LadderRisk(R, n) * per * mn, InpGridCapPct);
     }
   if(why == "" && lot < mn) why = "0.01 lot is over the trade's budget"; if(why == "") { lot = Affordable(side, lot, e, MathMax(n, w.units)); if(lot < mn) why = "not enough free margin"; }
   if(why == "" && LadderRisk(R, n) * per * lot * w.units > room) { lot = MathFloor(room / (LadderRisk(R, n) * per * w.units) / 0.01 + 1e-9) * 0.01; if(lot < mn) why = "2% limit or the firm's limit"; }
   string t = StringFormat("%s;%s;%s;entry %.2f;stop %.2f;R %.2f;lot %.2f;spread %.2f;orders %d;%s", KGroup(id), PartName(id), side > 0 ? "buy" : "sell", e, stop, R, lot, ask - bid, n, brainSaid); if(why != "") { if(why != "trades a day") Log("NOT TAKEN;" + t + ";" + why); return false; }
   double tp = w.goalR > 0 ? Norm(e + side * w.goalR * R) : w.goal > 0 ? Norm(e + side * w.goal) : 0;
   if(w.both)                                                                                                          // the hedge: a buy and a sell together, each with its own stop
     {
      bool o1 = Send(id, side, lot, stop, 0, " own"); double f = T.ResultPrice() > 0 ? T.ResultPrice() : e, x = side > 0 ? bid : ask; bool o2 = o1 && Send(id, -side, lot, x + side * R, 0, " other"); Log((o1 && o2 ? "IN both sides;" : o1 ? "IN, the other side REFUSED;" : "OUT;") + t);
      if(o1 && o2) { GlobalVariableSet(GV("HR", id), R); GlobalVariableSet(GV("HL", id), lot); GlobalVariableSet(GV("HE", id), f); GlobalVariablesFlush(); } return o1;
     }
   if(!Send(id, side, lot, stop, tp, "")) return false; double f = T.ResultPrice() > 0 ? T.ResultPrice() : e; Log("IN;" + t); if(w.until > 0) GlobalVariableSet(GV("U", id), (double)w.until); else GlobalVariableDel(GV("U", id)); if(n > 1 && InpGridWay == 2) { GlobalVariableSet(GV("N", id), 1); GlobalVariablesFlush(); } else if(n > 1) Ladder(id, side, f, side * (f - Norm(stop)), tp, NormalizeDouble(lot, 2), n); return true;
  }

// the third order of the hedge: 4 times the lot, with the move, once gold is half a risk away from where both sides went in
void Hedge()
  {
   for(int id = 30; id < 34; id++)
     {
      if(!GlobalVariableCheck(GV("HE", id))) continue; if(Count(id) == 0 || Killed()) { GlobalVariableDel(GV("HE", id)); continue; }
      double e = GlobalVariableGet(GV("HE", id)), R = GlobalVariableGet(GV("HR", id)), lot = MathMin(InpMaxLot, 4 * GlobalVariableGet(GV("HL", id))), a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID); int s = a >= e + 0.5 * R ? 1 : b <= e - 0.5 * R ? -1 : 0; if(s == 0) continue;
      GlobalVariableDel(GV("HE", id)); double room = Room(AccountInfoDouble(ACCOUNT_EQUITY), OpenRisk()), p = s > 0 ? a : b, per = Money(); string why = a - b > InpMaxSpread ? "spread" : ""; if(R * per * lot > room) { lot = MathFloor(room / (R * per) / 0.01 + 1e-9) * 0.01; if(lot < 0.01) why = "2% limit or the firm's limit"; }
      bool ok = why == "" && Send(id, s, lot, p - s * R, 0, " 4x"); Log(StringFormat("%s;hedge;%s;%s;4x order;entry %.2f;stop %.2f;lot %.2f;%s", ok ? "IN" : "NOT TAKEN", PartName(id), s > 0 ? "buy" : "sell", p, p - s * R, lot, why));
     }
  }

bool OwnEnd(const int id, const int side, const double entry, const datetime opened);                                   // in KalpaOne.mq5: a part's own way out

input int    InpBreakGuard     = 0;        // the last 15 minutes before the broker's daily break, for a trade in profit whose stop isn't at entry plus costs yet: 0 nothing, 1 stop to entry plus costs, 2 close it in profit. A trade at a loss is left to its stop
input double InpBreakAtR       = 0.25;     // from this much profit, in parts of its risk
bool NearBreak() { MqlDateTime x; TimeToStruct(TimeCurrent(), x); return x.hour == 23 && x.min >= 45; }

void Manage(const bool newM5)
  {
   const bool guard = InpBreakGuard > 0 && NearBreak();
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; long m = PositionGetInteger(POSITION_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + 300) continue;      // the setups look after their own trades, by the same steps
      int id = (int)(m - InpMagicBase), s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), px = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      string gr = GV("R", (long)k), gb = GV("B", (long)k), gw = GV("W", (long)k), gs = GV("L", (long)k); T.SetExpertMagicNumber(m);
      if(!GlobalVariableCheck(gr)) { if(sl <= 0 || s * (e - sl) <= 0) continue; GlobalVariableSet(gr, s * (e - sl)); GlobalVariableSet(gs, sl); BrainKeep(k, s * (e - sl), PositionGetDouble(POSITION_VOLUME), Money()); GlobalVariablesFlush(); }
      double R = GlobalVariableGet(gr), best = MathMax(GlobalVariableCheck(gb) ? GlobalVariableGet(gb) : 0, s * (px - e) / R), w = -1, gap = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point; GlobalVariableSet(gb, best);
      if(sl <= 0 && TimeCurrent() - lastModify > 5) { double q = GlobalVariableCheck(gs) ? GlobalVariableGet(gs) : Norm(e - s * R); if(s * (px - q) <= gap) q = Norm(px - s * gap); lastModify = TimeCurrent(); Log(StringFormat("STOP WAS MISSING;%s;put back at %.2f;%s", PartName(id), q, T.PositionModify(k, q, tp) ? "done" : "refused")); continue; }
      if(best >= 0.5 || (guard && InpBreakGuard == 1 && s * (px - e) >= MathMax(InpBreakAtR * R, 2 * InpCost))) w = InpCost / R; if(best >= 1.5) w = MathMax(w, 0.5); if(best >= 2.5) w = MathMax(w, 1.5); if(best >= 4.0) w = MathMax(w, 0.6 * best); double ns = Norm(e + s * w * R);
      if(w > 0 && s * (ns - sl) > _Point && s * (px - ns) > gap) { if(T.PositionModify(k, ns, tp)) { GlobalVariableSet(gs, ns); Log(StringFormat("STEP;%s;best %.2fR;stop %.2f", PartName(id), best, ns)); } else if(TimeCurrent() - lastModify > 300) { lastModify = TimeCurrent(); Log("STEP REFUSED;" + PartName(id) + ";" + T.ResultRetcodeDescription()); } }
      if(guard && InpBreakGuard == 2 && s * (sl - e) < 0 && !GlobalVariableCheck(gw) && s * (px - e) >= InpBreakAtR * R) { GlobalVariableSet(gw, 1); Log(StringFormat("BEFORE THE BREAK;%s;in profit, its stop isn't at entry yet: closed in profit", PartName(id))); }
      if(newM5 && !GlobalVariableCheck(gw) && ((GlobalVariableCheck(GV("U", id)) && TimeCurrent() >= (datetime)GlobalVariableGet(GV("U", id))) || OwnEnd(id, s, e, (datetime)PositionGetInteger(POSITION_TIME)))) GlobalVariableSet(gw, 1);
      if(GlobalVariableCheck(gw) && s * (px - e) >= InpCost && PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) >= 0.5 * InpCost * Money() * PositionGetDouble(POSITION_VOLUME)) { if(T.PositionClose(k)) Log(StringFormat("OUT at its own exit, in profit;%s;%.2f", PartName(id), px)); }
     }
   for(int i = GlobalVariablesTotal() - 1; newM5 && i >= 0; i--) { string n = GlobalVariableName(i); if(StringFind(n, "K1R_") == 0 || StringFind(n, "K1B_") == 0 || StringFind(n, "K1W_") == 0 || StringFind(n, "K1L_") == 0) if(!PositionSelectByTicket((ulong)StringToInteger(StringSubstr(n, 4)))) GlobalVariableDel(n); }
  }
