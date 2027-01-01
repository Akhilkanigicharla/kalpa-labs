// OneCore.mqh - Kalpa Labs b7, A659 (1 Jan 2027, Akhil: "Combine all of them build one final production grade"): the one engine behind every part of KalpaOne.
// Every part only says "buy or sell here, stop there". This file alone counts risk, sizes the lot, sends orders, keeps the stop steps, and remembers its state over a restart.
// His rules: +0.5R stop to entry plus costs, +1.5R to +0.5R, +2.5R to +1.5R, from +4R 60% of the best. Only the stop closes a losing trade. 2% open risk over every gold trade of the account.
#include <Trade/Trade.mqh>
#include "../kalpa_gold4/KalpaBrain.mqh"

input group "Safety"
input bool   InpDemoOnly       = true;     // refuse to start on a real-money account
input long   InpMagicBase      = 771000;   // magic = base + part: formula +0, grid +10, martingale +20, hedge +30, rules +100, half hours +200, setups +300
input double InpOpenRiskCapPct = 2.0;      // most % of equity at risk in every open gold trade of this account, other bots' too
input double InpDayStopPct     = 1.0;      // no new trade after this bot's closed trades lost this % in a day
input double InpDayEquityPct   = 0.0;      // no new trade while the account's equity is this % under the day's start (0 = off)
input int    InpMaxDay         = 15;       // most new trades a day, every part together
input int    InpPartLosers     = 2;        // a part rests for the day after this many losers
input double InpMaxSpread      = 1.20;     // no entry while the spread is wider (dollars an ounce)
input double InpCost           = 0.50;     // dollars an ounce that "entry plus costs" adds
input bool   InpNoOpposite     = false;    // funded account: the firm forbids a buy and a sell on gold at the same time
input double InpFirmFloor      = 0.0;      // funded account: the lowest equity the firm allows, in dollars (0 = off)
input double InpFirmDayPct     = 0.0;      // funded account: the firm's daily loss limit in % (0 = off)
input double InpMaxMarginPct   = 50.0;     // most % of the free margin one order may use
input group "Lot"
input double InpFixedLot       = 0.0;      // 0 = dynamic lot: sized by risk, and the brain picks 0.5x to 1.5x
input double InpMaxLot         = 0.10;     // largest lot of one order

#define ONE_N    400                       // room for every part's number
#define ONE_LOG  "kalpa_one"
struct SWant { int id, side, orders; double stop, dist, budget, size, goalR, goal, units; datetime until; bool both; };
CTrade   T;
datetime dayNow = 0, lastTry[ONE_N], lastTick = 0, pauseTill = 0, lastModify = 0;
double   dayStart = 0, ownDay = 0;
int      refused = 0;
double   vegaWay = 0;                         // +1 good for buys, -1 good for sells, set once a day by the rules's day start
string   lastSaid = "";

double Norm(const double x) { return NormalizeDouble(x, _Digits); }
double Money() { double ts = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE); return ts > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE_LOSS) / ts : 100.0; }      // dollars for each dollar an ounce, 1 lot
string GV(const string what, const long n) { return "K1" + what + "_" + IntegerToString(n); }
string KGroup(const int id) { return id < 10 ? "formula" : id < 20 ? "grid" : id < 30 ? "martingale" : id < 40 ? "hedge" : id < 200 ? "rule" : id < 300 ? "half" : "setup"; }
int    First(const int id) { return id < 40 ? id / 10 * 10 : id / 100 * 100; }                                          // the brain remembers each group's own trades, as it learned them
int    Last(const int id) { return id < 40 ? First(id) + 9 : First(id) + 99; }
string PartName(const int id);                                                                                         // in KalpaOne.mq5

// one file for each month, so a log never grows without end
void Log(const string what)
  {
   lastSaid = what; MqlDateTime x; TimeToStruct(TimeCurrent(), x); int h = FileOpen(StringFormat("%s_%04d%02d.csv", ONE_LOG, x.year, x.mon), FILE_READ | FILE_WRITE | FILE_TXT | FILE_ANSI | FILE_SHARE_READ); if(h == INVALID_HANDLE) { Print("KalpaOne (no log file) ", what); return; }
   FileSeek(h, 0, SEEK_END); FileWriteString(h, TimeToString(TimeCurrent(), TIME_DATE | TIME_SECONDS) + ";" + what + "\r\n"); FileClose(h);
  }

// Akhil's own switch: the terminal's global variable KALPA_KILL or the file kalpa_kill.txt. 1 = nothing new; what is open stays with its stops
bool Killed()
  {
   if(GlobalVariableCheck("KALPA_KILL") && GlobalVariableGet("KALPA_KILL") > 0) return true; if(!FileIsExist("kalpa_kill.txt")) return false;
   int h = FileOpen("kalpa_kill.txt", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE); if(h == INVALID_HANDLE) return true; string s = FileReadString(h); FileClose(h); return StringToInteger(s) > 0;
  }

double OpenRisk()
  {
   double r = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      if(PositionGetTicket(i) == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; double sl = PositionGetDouble(POSITION_SL), e = PositionGetDouble(POSITION_PRICE_OPEN); int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1;
      if(sl <= 0) return 1e9; r += MathMax(0, s * (e - sl)) * Money() * PositionGetDouble(POSITION_VOLUME);                // a trade with no stop: nothing new until it has one
     }
   for(int i = OrdersTotal() - 1; i >= 0; i--)
      if(OrderGetTicket(i) > 0 && OrderGetString(ORDER_SYMBOL) == _Symbol) { if(OrderGetDouble(ORDER_SL) <= 0) return 1e9; r += MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - OrderGetDouble(ORDER_SL)) * Money() * OrderGetDouble(ORDER_VOLUME_CURRENT); }
   return r;
  }

int Count(const int id)                                                                                                // this part's open trades and waiting orders
  {
   int n = 0; for(int i = PositionsTotal() - 1; i >= 0; i--) if(PositionGetTicket(i) > 0 && PositionGetInteger(POSITION_MAGIC) == InpMagicBase + id && PositionGetString(POSITION_SYMBOL) == _Symbol) n++;
   for(int i = OrdersTotal() - 1; i >= 0; i--) if(OrderGetTicket(i) > 0 && OrderGetInteger(ORDER_MAGIC) == InpMagicBase + id && OrderGetString(ORDER_SYMBOL) == _Symbol) n++; return n;
  }

void Today(int &opened, int &lost, const int id)
  {
   opened = 0; lost = 0; ownDay = 0; if(!HistorySelect(dayNow, TimeCurrent() + 60)) return;
   for(int i = HistoryDealsTotal() - 1; i >= 0; i--)
     {
      ulong d = HistoryDealGetTicket(i); long m = HistoryDealGetInteger(d, DEAL_MAGIC), e = HistoryDealGetInteger(d, DEAL_ENTRY); if(m < InpMagicBase || m >= InpMagicBase + ONE_N) continue; if(e == DEAL_ENTRY_IN) opened++; if(e != DEAL_ENTRY_OUT) continue;
      double g = HistoryDealGetDouble(d, DEAL_PROFIT) + HistoryDealGetDouble(d, DEAL_SWAP) + HistoryDealGetDouble(d, DEAL_COMMISSION); ownDay += g; if(m == InpMagicBase + id && g < 0) lost++;
     }
  }

bool OppositeOpen(const int side)
  {
   for(int i = PositionsTotal() - 1; InpNoOpposite && i >= 0; i--) if(PositionGetTicket(i) > 0 && PositionGetString(POSITION_SYMBOL) == _Symbol && (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) != (side > 0)) return true; return false;
  }

// how much may still be lost before a firm's limit if every open trade went to its stop; 2% of the floor and a fifth of the day's limit are kept back for gaps
double Room(const double eq, const double atRisk)
  {
   double r = eq * InpOpenRiskCapPct / 100 - atRisk; if(InpFirmFloor > 0) r = MathMin(r, eq - atRisk - 1.02 * InpFirmFloor); if(InpFirmDayPct > 0) r = MathMin(r, eq - atRisk - dayStart * (1 - 0.8 * InpFirmDayPct / 100)); return r;
  }

// a market order: tried again when the price moved or the line dropped, but never when the first try may have gone through
bool Send(const int id, const int side, const double lot, const double stop, const double tp, const string tag)
  {
   int had = Count(id); string c = "K1 " + PartName(id) + tag; if(StringLen(c) > 31) c = StringSubstr(c, 0, 31); T.SetExpertMagicNumber(InpMagicBase + id);
   for(int k = 0; k < 3; k++)
     {
      bool ok = side > 0 ? T.Buy(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, c) : T.Sell(NormalizeDouble(lot, 2), _Symbol, 0, Norm(stop), tp, c); uint r = (uint)T.ResultRetcode();
      if(ok && (r == TRADE_RETCODE_DONE || r == TRADE_RETCODE_DONE_PARTIAL)) { refused = 0; return true; }
      if(r == 10008 || r == 10012 || r == 10031) { for(int w = 0; w < 10; w++) { Sleep(500); if(Count(id) > had) { refused = 0; Log("LATE ANSWER, the order is in;" + c); return true; } } if(r != 10031) break; continue; }      // placed, timeout, no connection
      if(r != 10004 && r != 10020 && r != 10021 && r != 10024) break; Sleep(300);                                         // requote, price changed, no prices, too many requests
     }
   refused++; Log(StringFormat("REFUSED;%s;%s", c, T.ResultRetcodeDescription())); if(refused >= 5) { refused = 0; pauseTill = TimeCurrent() + 1800; Log("PAUSE: the broker refused five orders in a row, nothing new for 30 minutes"); Alert("KalpaOne: the broker refused five orders in a row, nothing new for 30 minutes"); } return false;
  }

double Affordable(const int side, const double lot, const double price, const double units)                            // cut to the margin that is free
  {
   double need = 0, room = AccountInfoDouble(ACCOUNT_MARGIN_FREE) * InpMaxMarginPct / 100; if(!OrderCalcMargin(side > 0 ? ORDER_TYPE_BUY : ORDER_TYPE_SELL, _Symbol, lot, price, need) || need * units <= room) return lot; return MathFloor(lot * room / (need * units) / 0.01) * 0.01;
  }

SWant Want(const int id, const int side, const double stop, const double dist, const double pct)
  {
   SWant w; w.id = id; w.side = side; w.stop = stop; w.dist = dist; w.budget = AccountInfoDouble(ACCOUNT_EQUITY) * pct / 100; w.size = 0; w.goalR = 0; w.goal = 0; w.orders = 1; w.units = 1; w.until = 0; w.both = false; return w;
  }

#include "OneOrders.mqh"

int CoreInit()
  {
   // right after a start the broker hasn't answered yet and the account reads as empty: wait up to 30 seconds, then refuse
   for(int i = 0; i < 60 && (AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0); i++) Sleep(500);
   if(AccountInfoInteger(ACCOUNT_LOGIN) == 0 || AccountInfoDouble(ACCOUNT_BALANCE) <= 0) { Print("KalpaOne: no answer from the broker yet, start it again"); return INIT_FAILED; }
   if(InpDemoOnly && AccountInfoInteger(ACCOUNT_TRADE_MODE) != ACCOUNT_TRADE_MODE_DEMO) { Alert("KalpaOne is set to demo accounts only"); return INIT_FAILED; }
   if(AccountInfoInteger(ACCOUNT_MARGIN_MODE) != ACCOUNT_MARGIN_MODE_RETAIL_HEDGING) { Alert("KalpaOne needs a hedging account"); return INIT_FAILED; }
   if(StringFind(_Symbol, "XAU") < 0 && StringFind(_Symbol, "GOLD") < 0) { Alert("KalpaOne: not gold"); return INIT_FAILED; }
   if(InpOpenRiskCapPct > 2.0 || InpFixedLot < 0 || InpMaxLot <= 0) { Alert("KalpaOne: limits above Akhil's 2%"); return INIT_PARAMETERS_INCORRECT; }
   T.SetDeviationInPoints(50); T.SetTypeFillingBySymbol(_Symbol); for(int i = 0; i < ONE_N; i++) lastTry[i] = 0; return INIT_SUCCEEDED;
  }

void NewDay(const datetime d)                                                                                          // the day's first balance outlives a restart
  {
   dayNow = d; if(!GlobalVariableCheck(GV("D", InpMagicBase)) || (datetime)GlobalVariableGet(GV("D", InpMagicBase)) != d) { GlobalVariableSet(GV("S", InpMagicBase), AccountInfoDouble(ACCOUNT_EQUITY)); GlobalVariableSet(GV("D", InpMagicBase), (double)d); GlobalVariablesFlush(); }
   dayStart = GlobalVariableGet(GV("S", InpMagicBase));
  }
