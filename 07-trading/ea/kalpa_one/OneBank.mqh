// OneBank.mqh - Kalpa Labs b7, A666 (Akhil, 1 Jan 2027: "the brain banks the profit at $10,850 and then restarts the bot by itself, so it never sits stopped").
// When the balance reaches the target, trades in profit after costs are closed, losing trades stay with their stops, the next target is one step higher, and trading goes on.
input group "Profit target"
input double InpTarget      = 0.0;         // balance at which the profit is banked, in dollars (0 = no target)
input double InpTargetStep  = 850.0;       // how much higher the next target is, each time
input bool   InpTargetClose = true;        // true = close this bot's trades that are in profit then; false = close nothing, their stop steps carry on

bool InProfit(const int s, const double px) { double v = PositionGetDouble(POSITION_VOLUME); return s * (px - PositionGetDouble(POSITION_PRICE_OPEN)) >= InpCost && PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) >= 0.5 * InpCost * Money() * v; }      // never a trade in loss

void Bank()
  {
   if(InpTarget <= 0) return; string g = GV("BT", InpMagicBase); double bal = AccountInfoDouble(ACCOUNT_BALANCE), step = MathMax(100.0, InpTargetStep), next = GlobalVariableCheck(g) ? GlobalVariableGet(g) : 0; if(bal <= 0) return;
   if(next < InpTarget) { next = InpTarget; bool past = bal >= next; while(next <= bal) next += step; GlobalVariableSet(g, next); GlobalVariablesFlush(); Log(StringFormat("TARGET;the next one is a balance of %.2f;%s", next, past ? "the account was already past the first, nothing closed" : "profit is banked there and trading goes on")); return; }
   if(bal < next) return; double hit = next; while(next <= bal) next += step; GlobalVariableSet(g, next); GlobalVariablesFlush(); int shut = 0, kept = 0, no = 0;                // the new target first: a stop in between can't bank twice
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; long m = PositionGetInteger(POSITION_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + ONE_N) continue; int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double px = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if(!InpTargetClose || !InProfit(s, px)) { kept++; continue; } T.SetExpertMagicNumber(m); if(T.PositionClose(k)) shut++; else no++;
     }
   Say(StringFormat("TARGET REACHED: balance %.2f, target %.2f. %d trades in profit closed, %d left to their stops, %d closes refused (their stop steps go on). Trading goes on; the next target is %.2f", bal, hit, shut, kept, no, next));
  }
