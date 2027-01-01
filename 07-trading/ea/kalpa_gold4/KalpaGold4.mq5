//+------------------------------------------------------------------+
//| KalpaGold4.mq5 - Kalpa Labs b7, A648 (1 Jan 2027)                 |
//| The four-part gold formula (research/gold3s.py, all_asks.py) as a |
//| demo bot of its own, beside the running one. Not installed:       |
//| it goes on the demo only on Akhil's own yes.                      |
//|  ASIA  first M5 close outside the 00-08 range, with the 20-day    |
//|        trend, stop on the other side, own exit 22:00              |
//|  H4    close beyond 20 bars, stop 2 ATR, own exit 10 bars; buys   |
//|        only while real yields or the dollar fall (gate file)      |
//|  MS    buy on the first two trading days of a month, 08:00-22:00  |
//|  FIVE  first touch beyond 5 days, stop 1.5 daily ATR, goal 2R     |
//| Akhil's exit on every trade: +0.5R stop to entry plus costs,      |
//| +1.5R to +0.5R, +2.5R to +1.5R, from +4R 60% of the best. Only    |
//| the stop closes a losing trade: a part's own exit closes a trade  |
//| only when it covers its costs, otherwise the stop keeps it.       |
//| Clock = the broker's server time = New York + 7 hours.            |
//| Simulated record only. Demo only. Not investment advice.          |
//+------------------------------------------------------------------+
#property copyright "Kalpa Labs"
#property version   "1.00"
#include <Trade/Trade.mqh>
#include "KalpaBrain.mqh"

input bool   InpDemoOnly       = true;     // refuse to start on a real-money account
input double InpFixedLot       = 0.0;      // 0 = dynamic lot: sized by risk, and the brain picks 0.5x to 1.5x (above 0 = that lot for every trade)
input double InpMaxLot         = 0.10;     // largest lot of one order
input double InpRiskPct        = 0.50;     // % of equity for a trade of size 1 when InpFixedLot is 0
input double InpOpenRiskCapPct = 2.0;      // most % of equity at risk in all open trades of this account and symbol
input double InpDayStopPct     = 1.0;      // no new trade after losing this % in a day
input double InpFirmFloor      = 0.0;      // funded account: the lowest equity the firm allows, in dollars (0 = off). No trade whose stop could take the account there
input double InpFirmTrailPct   = 0.0;      // funded account: the firm's loss limit that follows the highest equity, in % of InpFirmSize (0 = off)
input double InpFirmDayPct     = 0.0;      // funded account: the firm's daily loss limit in % (0 = off). No trade whose stop could pass it
input bool   InpNoOpposite     = false;    // funded account: some firms forbid a buy and a sell on gold at the same time; then the later one is not taken
input double InpFirmSize       = 10000;    // funded account: its size in dollars
input int    InpMaxDay         = 10;       // most new trades a day
input double InpMaxSpread      = 1.20;     // no entry while the spread is wider (dollars an ounce)
input double InpCost           = 0.50;     // dollars an ounce that "entry plus costs" adds
input string InpGateFile       = "gold4_gate.csv"; // lines: date;real_yield_falling;dollar_falling  (written by gold4_gate.py)
input int    InpGateMaxDays    = 5;        // an older gate file counts as "no": H4 buys wait
input long   InpMagicBase      = 770400;   // magic = base + part (0..3). Formula 770400, grid 770500
input int    InpGrid           = 1;        // orders for each signal (1 = no grid). Tested: 3, 5, 15 (research/all_asks.py, run())
input int    InpGridWay        = 1;        // +1: stop orders added as gold moves the right way. -1: limit orders on the way to the stop
input bool   InpGridFit        = true;     // when InpGrid orders don't fit the 2% limit, try 3, then 1
input bool   InpMartingale     = false;    // row 5: a quarter of the size, doubled after each loser in a row, never above one normal size (research/fourteen.py)
input bool   InpHedge4         = false;    // row 4: a buy and a sell together, then 4 times the lot on the side that is half a risk ahead; all three share one trade's risk
// each part's share and the median daily range, set each January from closed results (research/all_asks.py, SIZES)
input double InpW_ASIA = 0.3886, InpW_H4 = 0.4822, InpW_MS = 1.4649, InpW_FIVE = 0.6643;
input double InpMedianAtrPct   = 0.013588; // gold's usual daily range for 2027; 0 = no volatility scaling (only used when InpFixedLot is 0)

enum PART { P_ASIA = 0, P_H4, P_MS, P_FIVE, NPART };
string   PName[NPART] = {"ASIA", "H4", "MS", "FIVE"};
CTrade   T;
datetime lastM5 = 0, lastH4 = 0, dayNow = 0, msDay = 0, fiveUpDay = 0, fiveDnDay = 0, asiaDay = 0;
int      fiveWait = 0;                     // +1 or -1: a touch happened, in at the next minute
datetime fiveBar = 0, lastTick = 0;
double   dayStart = 0;
bool     dayStartedLate = true;                // until the first tick after the start has marked touches that are already old

int OnInit()
  {
   // right after a start the broker hasn't answered yet and the account reads as empty: wait up to 30 seconds, then refuse
   for(int i = 0; i < 60 && (AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0); i++) Sleep(500);
   if(AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0) { Print("GOLD4: no answer from the broker yet, start it again"); return INIT_FAILED; }
   if(InpDemoOnly && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO)
     { Print("GOLD4 refuses: this is not a demo account"); return INIT_FAILED; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING)
     { Print("GOLD4 refuses: it needs a hedging account, so its trades stay apart from the other bot's"); return INIT_FAILED; }
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0) { Print("GOLD4 refuses: not gold"); return INIT_FAILED; }
   if(InpOpenRiskCapPct > 2.0 || InpFixedLot < 0 || InpRiskPct > 1.0) { Print("GOLD4 refuses: limits above Akhil's 2%"); return INIT_PARAMETERS_INCORRECT; }
   T.SetTypeFillingBySymbol(_Symbol); T.SetDeviationInPoints(50);
   lastM5 = iTime(_Symbol, PERIOD_M5, 0); lastH4 = iTime(_Symbol, PERIOD_H4, 0);      // a restart never acts on a bar that closed before it
   dayStart = AccountInfoDouble(ACCOUNT_EQUITY);
   PrintFormat("GOLD4 start: %s, lot %.2f, cap %.1f%%, spread %.2f", _Symbol, InpFixedLot, InpOpenRiskCapPct, Spread());
   return INIT_SUCCEEDED;
  }

double Spread() { return SymbolInfoDouble(_Symbol, SYMBOL_ASK) - SymbolInfoDouble(_Symbol, SYMBOL_BID); }
double Norm(const double p) { double t = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); return NormalizeDouble(MathRound(p / t) * t, _Digits); }
double MoneyPerDollar() { double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); return ts > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS) / ts : 100.0; }   // for 1 lot

bool Killed()
  {
   if(GlobalVariableCheck("KALPA_KILL") && GlobalVariableGet("KALPA_KILL") > 0) return true;
   if(!FileIsExist("kalpa_kill.txt")) return false;
   int h = FileOpen("kalpa_kill.txt", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE); if(h == INVALID_HANDLE) return true;
   string s = FileReadString(h); FileClose(h); return StringToInteger(s) > 0;
  }

bool Mine(const int part)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
      if(PositionGetTicket(i) > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && PositionGetInteger(POSITION_MAGIC) == InpMagicBase + part) return true;
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderGetTicket(i) > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol && OrderGetInteger(ORDER_MAGIC) == InpMagicBase + part) return true;
   return false;
  }

// what the whole ladder risks when every order fills, each at its own stop: dollars an ounce
double LadderRisk(const double R, const int n) { double r = R; for(int k = 1; k < n; k++) { double q = InpGridWay > 0 ? R : R - R * k / n; if(q < 1.5) break; r += q; } return r; }

// the other orders of the ladder: same size, own stop; they wait only as long as the first trade is open
void Ladder(const int part, const int side, const double e, const double stop, const double tp, const double lot, const int n)
  {
   double R = side * (e - stop), gap = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point;
   for(int k = 1; k < n; k++)
     {
      double p = Norm(e + InpGridWay * side * R * k / n), st = InpGridWay > 0 ? Norm(p - side * R) : Norm(stop), a = SymbolInfoDouble(_Symbol, SYMBOL_ASK), b = SymbolInfoDouble(_Symbol, SYMBOL_BID); if(MathAbs(p - st) < 1.5) break; string c = StringFormat("G4 %s L%d", PName[part], k + 1); bool ok;
      if(InpGridWay > 0) { if(side > 0 ? p < a + gap : p > b - gap) continue; ok = side > 0 ? T.BuyStop(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c) : T.SellStop(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c); }
      else { if(side > 0 ? p > a - gap : p < b + gap) continue; ok = side > 0 ? T.BuyLimit(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c) : T.SellLimit(lot, p, _Symbol, st, tp, ORDER_TIME_GTC, 0, c); }
      Log(StringFormat("%s;%s;order %d of %d at %.2f;stop %.2f", ok ? "WAITING" : "REFUSED", PName[part], k + 1, n, p, st));
     }
  }

// waiting orders go as soon as the first trade of their signal is closed, or the kill switch is on
void CleanOrders()
  {
   for(int i = OrdersTotal() - 1; i >= 0; i--)
     {
      ulong o = OrderGetTicket(i); if(o == 0 || OrderGetString(ORDER_SYMBOL) != _Symbol) continue; long m = OrderGetInteger(ORDER_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + NPART) continue; string first = "G4 " + PName[(int)(m - InpMagicBase)]; bool open = false;
      for(int j = PositionsTotal() - 1; j >= 0 && !open; j--) open = PositionGetTicket(j) > 0 && PositionGetInteger(POSITION_MAGIC) == m && PositionGetString(POSITION_COMMENT) == first;
      if(!open || Killed()) T.OrderDelete(o);
     }
  }

double OpenRisk()
  {
   double r = 0;                                                                    // every open gold trade of the account counts, the other bot's too
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue;
      double sl = PositionGetDouble(POSITION_SL), e = PositionGetDouble(POSITION_PRICE_OPEN), v = PositionGetDouble(POSITION_VOLUME); int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      if(sl <= 0) return 1e9;                                                       // a trade with no stop: nothing new until it has one
      r += MathMax(0, s * (e - sl)) * MoneyPerDollar() * v;
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderGetTicket(i) > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol) { if(OrderGetDouble(ORDER_SL) <= 0) return 1e9; r += MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - OrderGetDouble(ORDER_SL)) * MoneyPerDollar() * OrderGetDouble(ORDER_VOLUME_CURRENT); }
   return r;
  }

// trades opened today, and losers of one part today
void Today(int &opened, int &lost, const int part)
  {
   opened = 0; lost = 0; if(!HistorySelect(dayNow, TimeCurrent() + 60)) return;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i); long m = HistoryDealGetInteger(d, DEAL_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + NPART) continue;
      long e = HistoryDealGetInteger(d, DEAL_ENTRY); if(e == DEAL_ENTRY_IN) opened++;
      if(e == DEAL_ENTRY_OUT && m == InpMagicBase + part && HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION) < 0) lost++;
     }
  }

double DayAtr(const int n = 20)
  {
   double a = 0; for(int i = 1; i <= n; i++) { double c = iClose(_Symbol, PERIOD_D1, i + 1); a += MathMax(iHigh(_Symbol, PERIOD_D1, i), c) - MathMin(iLow(_Symbol, PERIOD_D1, i), c); }
   return a / n;
  }

void Log(const string what)
  {
   int h = FileOpen("gold4_log.csv", FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) return;
   FileSeek(h, 0, SEEK_END); FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + ";" + what + "\r\n"); FileClose(h); Print("GOLD4 ", what);
  }

// how much may still be lost before one of the firm's limits, if every open trade went to its stop; 2% is kept back for gaps
double FirmRoom(const double eq, const double open)
  {
   double most = 1e12, keep = 0.02 * InpFirmSize * (InpFirmFloor > 0 || InpFirmTrailPct > 0 ? 1 : 0); string g = "G4P_" + (string)InpMagicBase;
   if(InpFirmFloor > 0) most = eq - open - InpFirmFloor - keep;
   if(InpFirmTrailPct > 0) { double top = MathMax(InpFirmSize, MathMax(eq, GlobalVariableCheck(g) ? GlobalVariableGet(g) : 0.0)); GlobalVariableSet(g, top); most = MathMin(most, eq - open - (top - InpFirmTrailPct / 100 * InpFirmSize) - keep); }
   if(InpFirmDayPct > 0) most = MathMin(most, eq - open - dayStart * (1 - 0.8 * InpFirmDayPct / 100));
   return most;
  }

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

bool OppositeOpen(const int side)
  {
   if(!InpNoOpposite) return false;
   for(int i = PositionsTotal() - 1; i >= 0; i--) { ulong t = PositionGetTicket(i); if(t == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; if((PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != (side > 0)) return true; }
   return false;
  }

void Enter(const int part, const int side, double stop, const double dist, const double goalR)
  {
   if(Mine(part)) return;
   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK), bid = SymbolInfoDouble(_Symbol, SYMBOL_BID), e = side > 0 ? ask : bid; if(stop <= 0) stop = e - side * dist;
   double R = side * (e - stop), w = part == P_ASIA ? InpW_ASIA : part == P_H4 ? InpW_H4 : part == P_MS ? InpW_MS : InpW_FIVE, eq = AccountInfoDouble(ACCOUNT_EQUITY); int opened, lost; Today(opened, lost, part);
   string why = Killed() ? "kill switch" : OppositeOpen(side) ? "the firm forbids a buy and a sell at once" : R < 1.5 ? "stop too near" : ask - bid > InpMaxSpread ? "spread" : opened >= InpMaxDay ? "trades a day" : lost >= 2 ? "two losers today" : eq - dayStart <= -InpDayStopPct / 100 * dayStart ? "day stop" : "";
   double lot = InpFixedLot, mn = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN), per = MoneyPerDollar(), budget = 0, size = 1; int n = MathMax(1, InpHedge4 ? 1 : InpGrid); double units = InpHedge4 ? 6 : 1; double atRisk = OpenRisk(), room = MathMin(eq * InpOpenRiskCapPct / 100 - atRisk, FirmRoom(eq, atRisk));
   if(InpFixedLot <= 0 && R > 0)                                                        // dynamic lot: the part's share, a calm or wild month, and the brain's answer
     { double c1 = iClose(_Symbol, PERIOD_D1, 1), scale = InpMedianAtrPct > 0 && c1 > 0 ? MathMin(1.5, MathMax(0.5, InpMedianAtrPct / (DayAtr() / c1))) : 1.0; budget = eq * InpRiskPct / 100 * w * scale; if(why == "") size = BrainSize(InpMagicBase, InpMagicBase + NPART - 1, InpMagicBase + part, side, R); if(InpMartingale) { int q = LosersInARow(); size *= q == 0 ? 0.25 : q == 1 ? 0.5 : 1.0; brainSaid += StringFormat(" after %d losers", q); } budget /= units; }
   while(true)                                                                          // a grid shares one trade's risk: as many orders as fit, 5, then 3, then 1
     {
      if(InpFixedLot <= 0) lot = DynamicLot(budget, size, R, per, InpMaxLot, n); if(n == 1 || !InpGridFit || (lot >= mn && LadderRisk(R, n) * per * lot <= room && opened + n <= InpMaxDay)) break; n = n > 3 ? 3 : 1;
     }
   if(why == "" && lot < mn) why = "0.01 lot is over twice the trade's budget";
   if(why == "" && LadderRisk(R, n) * per * lot * units > room) { lot = MathFloor(room / (LadderRisk(R, n) * per * units) / 0.01 + 1e-9) * 0.01; if(lot < mn) why = "2% limit or the firm's limit"; }
   string t = StringFormat("%s;%s;entry %.2f;stop %.2f;R %.2f;lot %.2f;spread %.2f;orders %d;%s", PName[part], side > 0 ? "buy" : "sell", e, stop, R, lot, ask - bid, n, brainSaid);
   if(why != "") { Log("NOT TAKEN;" + t + ";" + why); return; }
   double tp = goalR > 0 ? Norm(e + side * goalR * R) : 0; T.SetExpertMagicNumber(InpMagicBase + part);
   if(InpHedge4)
     {
      bool o1 = Order(part, side, lot, stop, 0, " own"); double f = T.ResultPrice() > 0 ? T.ResultPrice() : e, x = side > 0 ? bid : ask; bool o2 = o1 && Order(part, -side, lot, x + side * R, 0, " other"); Log((o1 && o2 ? "IN both sides;" : o1 ? "IN, the other side REFUSED;" : "REFUSED " + T.ResultRetcodeDescription() + ";") + t);
      if(o1 && o2) { GlobalVariableSet(HV(part, "R"), R); GlobalVariableSet(HV(part, "L"), lot); GlobalVariableSet(HV(part, "E"), f); GlobalVariablesFlush(); } return;
     }
   bool ok = side > 0 ? T.Buy(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, "G4 " + PName[part]) : T.Sell(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, "G4 " + PName[part]);
   ok = ok && (T.ResultRetcode() == TRADE_RETCODE_DONE || T.ResultRetcode() == TRADE_RETCODE_DONE_PARTIAL); Log((ok ? "IN;" : "REFUSED " + T.ResultRetcodeDescription() + ";") + t);
   if(ok && n > 1) Ladder(part, side, T.ResultPrice() > 0 ? T.ResultPrice() : e, Norm(stop), tp, NormalizeDouble(lot, 2), n);
  }

bool Gate()
  {
   int h = FileOpen(InpGateFile, FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE); if(h == INVALID_HANDLE) return false;
   string last = ""; while(!FileIsEnding(h)) { string s = FileReadString(h); if(StringLen(s) > 10) last = s; } FileClose(h);
   string f[]; if(StringSplit(last, ';', f) < 3) return false;
   if(TimeCurrent() - StringToTime(f[0]) > InpGateMaxDays * 86400) { Log("GATE file is old: H4 buys wait"); return false; }
   return StringToInteger(f[1]) > 0 || StringToInteger(f[2]) > 0;
  }

// a part's own exit: only a trade that covers its costs; a losing one is left to its stop, and closes as soon as it covers its costs
bool OwnExit(const int part, const int side, const datetime opened)
  {
   datetime now = TimeCurrent();
   if(part == P_ASIA || part == P_MS) { datetime d = opened - opened % 86400; return now >= d + 22 * 3600; }
   if(part == P_H4)
      for(int i = 1; i < 400; i++)                                                  // any H4 close since the entry beyond its last 10 bars
        {
         if(iTime(_Symbol, PERIOD_H4, i) + 4 * 3600 <= opened) break; double c = iClose(_Symbol, PERIOD_H4, i);
         if(side > 0 && c < iLow(_Symbol, PERIOD_H4, iLowest(_Symbol, PERIOD_H4, MODE_LOW, 10, i + 1))) return true;
         if(side < 0 && c > iHigh(_Symbol, PERIOD_H4, iHighest(_Symbol, PERIOD_H4, MODE_HIGH, 10, i + 1))) return true;
        }
   return false;
  }

void Manage(const bool newM5)
  {
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; long m = PositionGetInteger(POSITION_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + NPART) continue;
      int part = (int)(m - InpMagicBase), s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double e = PositionGetDouble(POSITION_PRICE_OPEN), sl = PositionGetDouble(POSITION_SL), tp = PositionGetDouble(POSITION_TP), px = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      string gr = "G4R_" + (string)k, gb = "G4B_" + (string)k; if(!GlobalVariableCheck(gr)) { if(sl <= 0 || s * (e - sl) <= 0) continue; GlobalVariableSet(gr, s * (e - sl)); BrainKeep(k, s * (e - sl), PositionGetDouble(POSITION_VOLUME), MoneyPerDollar()); GlobalVariablesFlush(); }
      double R = GlobalVariableGet(gr), best = MathMax(GlobalVariableCheck(gb) ? GlobalVariableGet(gb) : 0, s * (px - e) / R); GlobalVariableSet(gb, best);
      double w = -1; if(best >= 0.5) w = InpCost / R; if(best >= 1.5) w = MathMax(w, 0.5); if(best >= 2.5) w = MathMax(w, 1.5); if(best >= 4.0) w = MathMax(w, 0.6 * best);
      double gap = (SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL) + 1) * _Point, ns = Norm(e + s * w * R);
      if(w > 0 && s * (ns - sl) > _Point && s * (px - ns) > gap) { T.SetExpertMagicNumber(m); if(T.PositionModify(k, ns, tp)) Log(StringFormat("STEP;%s;best %.2fR;stop %.2f", PName[part], best, ns)); }
      string gw = "G4W_" + (string)k; if(newM5 && OwnExit(part, s, (datetime)PositionGetInteger(POSITION_TIME))) GlobalVariableSet(gw, 1);      // kept for each trade by itself
      if(GlobalVariableCheck(gw) && s * (px - e) >= InpCost && PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) >= 0.5 * InpCost * MoneyPerDollar() * PositionGetDouble(POSITION_VOLUME)) { T.SetExpertMagicNumber(m); if(T.PositionClose(k)) Log(StringFormat("OUT at its own exit, in profit;%s;%.2f", PName[part], px)); }
     }
   for(int i = GlobalVariablesTotal() - 1; newM5 && i >= 0; i--) { string n = GlobalVariableName(i); if(StringFind(n, "G4R_") == 0 || StringFind(n, "G4B_") == 0 || StringFind(n, "G4W_") == 0) if(!PositionSelectByTicket((ulong)StringToInteger(StringSubstr(n, 4)))) GlobalVariableDel(n); }
  }

void Asia(const datetime d)
  {
   datetime b = iTime(_Symbol, PERIOD_M5, 1); if(asiaDay == d || b < d + 8 * 3600 || b >= d + 16 * 3600) return;
   double H = 0, L = 1e9; int n = 0, a = iBarShift(_Symbol, PERIOD_M5, d, false), z = iBarShift(_Symbol, PERIOD_M5, d + 8 * 3600 - 1, false);
   for(int i = z; i <= a; i++) { datetime t = iTime(_Symbol, PERIOD_M5, i); if(t < d || t >= d + 8 * 3600) continue; H = MathMax(H, iHigh(_Symbol, PERIOD_M5, i)); L = MathMin(L, iLow(_Symbol, PERIOD_M5, i)); n++; }
   if(n < 12 || H - L < 1.5) return; double c = iClose(_Symbol, PERIOD_M5, 1); int s = c > H ? 1 : c < L ? -1 : 0; if(s == 0) return;
   asiaDay = d; for(int i = 2; iTime(_Symbol, PERIOD_M5, i) >= d + 8 * 3600; i++) { double q = iClose(_Symbol, PERIOD_M5, i); if(q > H || q < L) return; }      // only the first close outside counts, also after a restart
   double ma = 0; for(int i = 1; i <= 20; i++) ma += iClose(_Symbol, PERIOD_D1, i) / 20; if((iClose(_Symbol, PERIOD_D1, 1) > ma ? 1 : -1) != s) return;
   Enter(P_ASIA, s, s > 0 ? L : H, 0, 0);
  }

void FourHours()
  {
   double c = iClose(_Symbol, PERIOD_H4, 1), U = iHigh(_Symbol, PERIOD_H4, iHighest(_Symbol, PERIOD_H4, MODE_HIGH, 20, 2)), D = iLow(_Symbol, PERIOD_H4, iLowest(_Symbol, PERIOD_H4, MODE_LOW, 20, 2)), a = 0; int s = c > U ? 1 : c < D ? -1 : 0; if(s == 0) return;
   for(int i = 1; i <= 20; i++) { double p = iClose(_Symbol, PERIOD_H4, i + 1); a += (MathMax(iHigh(_Symbol, PERIOD_H4, i), p) - MathMin(iLow(_Symbol, PERIOD_H4, i), p)) / 20; }
   if(s > 0 && !Gate()) { Log("NOT TAKEN;H4;buy;yields and dollar not falling"); return; } Enter(P_H4, s, 0, 2 * a, 0);
  }

void MonthStart(const datetime d)
  {
   if(msDay == d || TimeCurrent() < d + 8 * 3600) return; msDay = d; if(TimeCurrent() > d + 8 * 3600 + 900) return;      // started late: not today
   MqlDateTime x; TimeToStruct(d, x); int n = 1; for(int i = 1; i < 6; i++) { MqlDateTime y; TimeToStruct(iTime(_Symbol, PERIOD_D1, i), y); if(y.mon != x.mon) break; if(y.day_of_week > 0 && y.day_of_week < 6) n++; }
   if(n <= 2) Enter(P_MS, 1, 0, iHigh(_Symbol, PERIOD_D1, 1) - iLow(_Symbol, PERIOD_D1, 1), 0);
  }

void FiveDays(const datetime d)
  {
   datetime m1 = iTime(_Symbol, PERIOD_M1, 0); if(fiveWait != 0) { if(m1 > fiveBar) { int s = fiveWait; fiveWait = 0; Enter(P_FIVE, s, 0, 1.5 * DayAtr(), 2.0); } return; }
   double U = iHigh(_Symbol, PERIOD_D1, iHighest(_Symbol, PERIOD_D1, MODE_HIGH, 5, 1)), L = iLow(_Symbol, PERIOD_D1, iLowest(_Symbol, PERIOD_D1, MODE_LOW, 5, 1)), b = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   bool late = dayStartedLate; if(fiveUpDay != d && iHigh(_Symbol, PERIOD_D1, 0) > U) { fiveUpDay = d; if(b > U && !late) { fiveWait = 1; fiveBar = m1; } } else if(fiveDnDay != d && iLow(_Symbol, PERIOD_D1, 0) < L) { fiveDnDay = d; if(b < L && !late) { fiveWait = -1; fiveBar = m1; } }
  }

void OnTick()
  {
   datetime d = iTime(_Symbol, PERIOD_D1, 0); if(d == 0 || Bars(_Symbol, PERIOD_D1) < 60 || Bars(_Symbol, PERIOD_H4) < 60) return; MqlDateTime x; TimeToStruct(d, x);
   if(d != dayNow)                                                                // the day's first balance outlives a restart
     {
      string gd = "G4D_" + (string)InpMagicBase, gs = "G4S_" + (string)InpMagicBase; dayNow = d; if(!GlobalVariableCheck(gd) || (datetime)GlobalVariableGet(gd) != d) { GlobalVariableSet(gs, AccountInfoDouble(ACCOUNT_EQUITY)); GlobalVariableSet(gd, (double)d); GlobalVariablesFlush(); }
      dayStart = GlobalVariableGet(gs);
     }
   datetime t5 = iTime(_Symbol, PERIOD_M5, 0), t4 = iTime(_Symbol, PERIOD_H4, 0); bool n5 = t5 != lastM5, n4 = t4 != lastH4; lastM5 = t5; lastH4 = t4; Manage(n5); if(OrdersTotal() > 0) CleanOrders(); if(InpHedge4) Hedge();
   if(x.day_of_week == 0 || x.day_of_week == 6) return; FiveDays(d); dayStartedLate = false; if(n5) Asia(d); if(n4) FourHours(); MonthStart(d);
  }
//+------------------------------------------------------------------+
