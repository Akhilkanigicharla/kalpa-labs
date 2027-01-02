// OneBank.mqh - Kalpa Labs b7, A666 (Akhil, 1 Jan 2027: "the brain banks the profit at $10,850 and then restarts the bot by itself, so it never sits stopped").
// When the balance reaches the target, trades in profit after costs are closed, losing trades stay with their stops, the next target is one step higher, and trading goes on.
input group "Profit target"
input double InpTarget      = 0.0;         // balance at which the profit is banked, in dollars (0 = no target)
input double InpTargetStep  = 850.0;       // how much higher the next target is, each time
input bool   InpTargetClose = true;        // true = close this bot's trades that are in profit then; false = close nothing, their stop steps carry on

input bool   InpTargetNet   = false;       // true = the target counts only when the balance less open losses has reached it
ulong bankAgain[]; datetime bankTill = 0;         // closes that the broker refused: tried again for an hour, while still in profit

bool InProfit(const int s, const double px) { double v = PositionGetDouble(POSITION_VOLUME); return s * (px - PositionGetDouble(POSITION_PRICE_OPEN)) >= InpCost && PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP) >= 0.5 * InpCost * Money() * v; }      // never a trade in loss

void BankAgain()
  {
   static datetime last = 0; if(ArraySize(bankAgain) == 0 || TimeCurrent() - last < 10) return; last = TimeCurrent(); ulong left[]; int n = 0;
   for(int i = 0; i < ArraySize(bankAgain) && TimeCurrent() < bankTill; i++)
     {
      if(!PositionSelectByTicket(bankAgain[i])) continue; int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; T.SetExpertMagicNumber(PositionGetInteger(POSITION_MAGIC)); if(InProfit(s, s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK)) && T.PositionClose(bankAgain[i])) { Log("TARGET;a close that was refused before is done now"); continue; } ArrayResize(left, n + 1); left[n++] = bankAgain[i];
     }
   ArrayResize(bankAgain, n); for(int i = 0; i < n; i++) bankAgain[i] = left[i];
  }

void Bank()
  {
   BankAgain();
   if(InpTarget <= 0) return; string g = GV("BT", InpMagicBase); double bal = AccountInfoDouble(ACCOUNT_BALANCE), step = MathMax(100.0, InpTargetStep), next = GlobalVariableCheck(g) ? GlobalVariableGet(g) : 0; if(bal <= 0) return;
   if(next < InpTarget) { next = InpTarget; bool past = bal >= next; while(next <= bal) next += step; GlobalVariableSet(g, next); GlobalVariablesFlush(); Log(StringFormat("TARGET;the next one is a balance of %.2f;%s", next, past ? "the account was already past the first, nothing closed" : "profit is banked there and trading goes on")); return; }
   if((InpTargetNet ? MathMin(bal, AccountInfoDouble(ACCOUNT_EQUITY)) : bal) < next) return; double hit = next, down = 0; ArrayResize(bankAgain, 0); bankTill = TimeCurrent() + 3600; while(next <= bal) next += step; GlobalVariableSet(g, next); GlobalVariablesFlush(); int shut = 0, kept = 0, no = 0;                // the new target first: a stop in between can't bank twice
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong k = PositionGetTicket(i); if(k == 0 || PositionGetString(POSITION_SYMBOL) != _Symbol) continue; long m = PositionGetInteger(POSITION_MAGIC); if(m < InpMagicBase || m >= InpMagicBase + ONE_N) continue; int s = PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY ? 1 : -1; double px = s > 0 ? SymbolInfoDouble(_Symbol, SYMBOL_BID) : SymbolInfoDouble(_Symbol, SYMBOL_ASK);
      if(!InpTargetClose || !InProfit(s, px)) { kept++; down += MathMin(0, PositionGetDouble(POSITION_PROFIT) + PositionGetDouble(POSITION_SWAP)); continue; } T.SetExpertMagicNumber(m); if(T.PositionClose(k)) shut++; else { no++; ArrayResize(bankAgain, no); bankAgain[no - 1] = k; }
     }
   Say(StringFormat("TARGET REACHED: balance %.2f, target %.2f. %d trades in profit closed, %d left to their stops (the losing ones stand at %.2f now), %d closes refused and tried again. Trading goes on; the next target is %.2f", bal, hit, shut, kept, down, no, next));
  }
