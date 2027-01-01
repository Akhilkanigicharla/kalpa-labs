// KalpaKit.mqh - Kalpa Labs b7, A650 (1 Jan 2027): orders, limits and Akhil's stop steps for KalpaExtra. Demo only. Not investment advice.
// +0.5R stop to entry plus costs, +1.5R to +0.5R, +2.5R to +1.5R, from +4R 60% of the best. Only the stop closes a losing trade: a rule's
// own exit closes a trade only once it covers its costs, otherwise the stop keeps it. Every trade has its stop at the broker from the start.
#include <Trade/Trade.mqh>
#include "../kalpa_gold4/KalpaBrain.mqh"
#ifndef KIT_MAGIC                          // KalpaHalf brings its own numbers; these are KalpaExtra's
#define KIT_MAGIC  770800
#define KIT_FROM   770700
#define KIT_TO     770863
#define KIT_LOG    "kalpa_extra_log.csv"
#define KIT_OWNDAY false
#endif

input bool   InpDemoOnly       = true;     // refuse to start on a real-money account
input double InpFixedLot       = 0.0;      // 0 = dynamic lot: sized by risk, and the brain picks 0.5x to 1.5x (above 0 = that lot for every trade)
input double InpRiskPct        = 0.25;     // % of equity at risk in a trade of normal size
input double InpMaxLot         = 0.10;     // largest lot of one order
input double InpOpenRiskCapPct = 2.0;      // most % of equity at risk in every open gold trade of this account, other bots' too
input double InpDayStopPct     = 1.0;      // no new trade after losing this % in a day
input bool   InpDayStopOwn     = KIT_OWNDAY; // the day stop counts only this bot's own closed trades (false = the whole account's equity)
input int    InpMaxDay         = 15;       // most new trades a day of the everything version (KalpaEvery's trades count too)
input int    InpPartLosers     = 2;        // a rule rests for the day after this many losers
input double InpMaxSpread      = 1.20;     // no entry while the spread is wider (dollars an ounce)
input double InpCost           = 0.50;     // dollars an ounce that "entry plus costs" adds
input long   InpMagicBase      = KIT_MAGIC;  // magic = base + rule number
input long   InpCountFrom      = KIT_FROM; // the day's count covers this bot and magic numbers from here ...
input long   InpCountTo        = KIT_TO;   // ... to here
input bool   InpVega           = true;     // row 11: 1.5x when gold's volatility moves with the trade, 0.5x against it (research/fourteen_inputs.py, greeks())
input string InpOff            = "";       // rule numbers to leave out, like ",17,23,"
input bool   InpNoOpposite     = false;    // funded account: some firms forbid a buy and a sell on gold at the same time; then the later one is not taken
input double InpFirmFloor      = 0.0;      // funded account: the lowest equity the firm allows, in dollars (0 = off). No trade whose stop could take the account near it
input double InpFirmDayPct     = 0.0;      // funded account: the firm's daily loss limit in % (0 = off). No trade whose stop could pass 80% of it

#define NRULE 64
CTrade   T;
datetime dayNow = 0, lastTry[NRULE];
double   dayStart = 0;
string   RName[NRULE];
double   ownDay = 0;                         // this bot's closed result of the day, in dollars
double   vegaWay = 0;                        // +1 good for buys, -1 good for sells, set once a day

double Norm(const double x) { return NormalizeDouble(x, _Digits); }
double Money() { return SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE) / SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); }
bool   Killed() { return GlobalVariableCheck("KALPA_KILL") && GlobalVariableGet("KALPA_KILL") > 0; }

void Log(const string what)
  {
   int h = FileOpen(KIT_LOG, FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END); FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + ";" + what + "\r\n"); FileClose(h);
  }

double OpenRisk()
  {
   double r = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      double sl = PositionGetDouble(POSITION_SL), e = PositionGetDouble(POSITION_PRICE_OPEN); int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      if(sl <= 0) return 1e9;                                                       // a trade with no stop: nothing new until it has one
      r += MathMax(0, s * (e - sl)) * Money() * PositionGetDouble(POSITION_VOLUME);
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderGetTicket(i) > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol) { if(OrderGetDouble(ORDER_SL) <= 0) return 1e9; r += MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - OrderGetDouble(ORDER_SL)) * Money() * OrderGetDouble(ORDER_VOLUME_CURRENT); }
   return r;
  }

bool Mine(const int rule)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--) if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagicBase + rule && PositionGetString(POSITION_SYMBOL) == _Symbol) return true;
   return false;
  }

void Today(int &opened, int &lost, const int rule)
  {
   opened = 0; lost = 0; ownDay = 0; if(!HistorySelect(dayNow, TimeCurrent() + 60)) return;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i); long m = HistoryDealGetInteger(d, DEAL_MAGIC), e = HistoryDealGetInteger(d, DEAL_ENTRY);
      bool own = m >= InpMagicBase && m < InpMagicBase + NRULE;
      if(e == DEAL_ENTRY_IN && (own || (m >= InpCountFrom && m <= InpCountTo))) opened++;
      if(e == DEAL_ENTRY_OUT && own) ownDay += HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION);
      if(e == DEAL_ENTRY_OUT && m == InpMagicBase + rule && HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) < 0) lost++;
     }
  }

bool OppositeOpen(const int side)
  {
   for(int i = PositionsTotal() - 1; InpNoOpposite && i >= 0; i--) if(PositionGetTicket(i) > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != (side > 0)) return true;
   return false;
  }

// given: the size a caller's own brain picked (0 = ask the shared brain)
// stop: a price, or 0 when dist is the distance. until: when the rule itself is over (0 = its own condition or none). goal: dollars an ounce (0 = none)
void Enter(const int rule, const int side, double stop, const double dist = 0, const datetime until = 0, const double goal = 0, const double given = 0)
  {
   if(StringFind(InpOff, "," + IntegerToString(rule) + ",") >= 0 || Mine(rule) || TimeCurrent() - lastTry[rule] < 60) return; lastTry[rule] = TimeCurrent();
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), e = side > 0 ? ask : bid; if(stop <= 0) stop = e - side * dist;
   double R = side * (e - stop), eq = AccountInfoDouble(ACCOUNT_EQUITY), risk = OpenRisk(), room = eq * InpOpenRiskCapPct / 100 - risk, lot = InpFixedLot; int opened, lost; Today(opened, lost, rule);
   if(InpFirmFloor > 0) room = MathMin(room, eq - risk - 1.02 * InpFirmFloor); if(InpFirmDayPct > 0) room = MathMin(room, eq - risk - dayStart * (1 - 0.8 * InpFirmDayPct / 100));
   string why = Killed() ? "kill switch" : OppositeOpen(side) ? "the firm forbids a buy and a sell at once" : R < 1.5 ? "stop too near" : ask - bid > InpMaxSpread ? "spread" : opened >= InpMaxDay ? "trades a day" : lost >= InpPartLosers ? "two losers today" : (InpDayStopOwn ? ownDay : eq - dayStart) <= -InpDayStopPct / 100 * dayStart ? "day stop" : ""; brainSaid = "";
   if(why == "" && lot <= 0) { lot = DynamicLot(eq * InpRiskPct / 100, (given > 0 ? given : BrainSize(InpMagicBase, InpMagicBase + NRULE - 1, InpMagicBase + rule, side, R)) * (InpVega ? 1 + 0.5 * side * vegaWay : 1), R, Money(), InpMaxLot); if(lot <= 0) why = "0.01 lot is over twice the trade's budget"; }
   if(why == "" && R * Money() * lot > room) { lot = MathFloor(room / (R * Money()) / 0.01 + 1e-9) * 0.01; if(lot < 0.01) why = "2% limit or the firm's limit"; }
   string t = RName[rule] + (side > 0 ? ";buy" : ";sell") + StringFormat(";entry %.2f;stop %.2f;R %.2f;lot %.2f;%s", e, stop, R, lot, brainSaid + (InpVega && vegaWay != 0 ? side * vegaWay > 0 ? ", vega agrees" : ", vega against" : "")); if(why != "") { if(why != "trades a day") Log("NOT TAKEN;" + t + ";" + why); return; }
   double tp = goal > 0 ? Norm(e + side * goal) : 0; string c = "KX " + IntegerToString(rule) + " " + RName[rule]; if(StringLen(c) > 30) c = StringSubstr(c, 0, 30); T.SetExpertMagicNumber(InpMagicBase + rule);
   bool ok = side > 0 ? T.Buy(lot, _Symbol, 0, Norm(stop), tp, c) : T.Sell(lot, _Symbol, 0, Norm(stop), tp, c); ok = ok && (T.ResultRetcode() == TRADE_RETCODE_DONE || T.ResultRetcode() == TRADE_RETCODE_DONE_PARTIAL);
   Log((ok ? "IN;" : "REFUSED " + T.ResultRetcodeDescription() + ";") + t); if(ok && until > 0) GlobalVariableSet("KXU_" + IntegerToString(InpMagicBase + rule), (double)until); else GlobalVariableDel("KXU_" + IntegerToString(InpMagicBase + rule));
  }

bool OwnExit(const int rule, const int side, const double entry, const datetime opened);      // in KalpaExtra.mq5: a rule's own condition

void Manage(const bool newM5)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; long m = PositionGetInteger(POSITION_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + NRULE) continue;
      int rule = (int)(m - InpMagicBase), s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), px = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      string id = IntegerToString((long)k), gr = "KXR_" + id, gb = "KXB_" + id, gw = "KXW_" + id, gu = "KXU_" + IntegerToString(m);
      if(!GlobalVariableCheck(gr)) { if(sl <= 0 || s * (e - sl) <= 0) continue; GlobalVariableSet(gr, s * (e - sl)); BrainKeep(k, s * (e - sl), PositionGetDouble(POSITION_VOLUME), Money()); GlobalVariablesFlush(); }
      double R = GlobalVariableGet(gr), best = MathMax(GlobalVariableCheck(gb) ? GlobalVariableGet(gb) : 0, s * (px - e) / R), w = -1; GlobalVariableSet(gb, best);
      if(best >= 0.5) w = InpCost / R; if(best >= 1.5) w = MathMax(w, 0.5); if(best >= 2.5) w = MathMax(w, 1.5); if(best >= 4.0) w = MathMax(w, 0.6 * best);
      double gap = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point, ns = Norm(e + s * w * R);
      if(w > 0 && s * (ns - sl) > _Point && s * (px - ns) > gap) { T.SetExpertMagicNumber(m); if(T.PositionModify(k, ns, tp)) Log(StringFormat("STEP;%s;best %.2fR;stop %.2f", RName[rule], best, ns)); }
      if(newM5 && !GlobalVariableCheck(gw) && ((GlobalVariableCheck(gu) && TimeCurrent() >= (datetime)GlobalVariableGet(gu)) || OwnExit(rule, s, e, (datetime)PositionGetInteger(POSITION_TIME)))) GlobalVariableSet(gw, 1);
      if(GlobalVariableCheck(gw) && s * (px - e) >= InpCost && PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) >= 0.5 * InpCost * Money() * PositionGetDouble(POSITION_VOLUME)) { T.SetExpertMagicNumber(m); if(T.PositionClose(k)) Log(StringFormat("OUT at its own exit, in profit;%s;%.2f", RName[rule], px)); }
     }
   for(int i = GlobalVariablesTotal() - 1; newM5 && i >= 0; i--) { string n = GlobalVariableName(i); if(StringFind(n, "KXR_") == 0 || StringFind(n, "KXB_") == 0 || StringFind(n, "KXW_") == 0) if(!PositionSelectByTicket((ulong)StringToInteger(StringSubstr(n, 4)))) GlobalVariableDel(n); }
  }

int KitInit()
  {
   // right after a start the broker hasn't answered yet and the account reads as empty: wait up to 30 seconds, then refuse
   for(int i = 0; i < 60 && (AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0); i++) Sleep(500);
   if(AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0) { Print("Kalpa: no answer from the broker yet, start it again"); return INIT_FAILED; }
   if(InpDemoOnly && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO) { Alert("This Kalpa bot is for demo accounts only"); return INIT_FAILED; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) { Alert("This Kalpa bot needs a hedging account"); return INIT_FAILED; }
   T.SetDeviationInPoints(50); T.SetTypeFillingBySymbol(_Symbol); for(int i = 0; i < NRULE; i++) lastTry[i] = 0; return INIT_SUCCEEDED;
  }

void NewDay(const datetime d)
  {
   string gd = "KXD_" + IntegerToString(InpMagicBase), gs = "KXS_" + IntegerToString(InpMagicBase); dayNow = d;                  // the day's first balance outlives a restart
   if(!GlobalVariableCheck(gd) || (datetime)GlobalVariableGet(gd) != d) { GlobalVariableSet(gs, AccountInfoDouble(ACCOUNT_EQUITY)); GlobalVariableSet(gd, (double)d); GlobalVariablesFlush(); }
   dayStart = GlobalVariableGet(gs);
  }
