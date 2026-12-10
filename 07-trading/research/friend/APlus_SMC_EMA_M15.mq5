//+------------------------------------------------------------------+
//|  A+ SMC/ICT + EMA(9,21)  —  XAUUSD M15                           |
//|  Sequence : H1 EMA bias -> liquidity sweep -> CHoCH -> FVG -> 1:5 |
//|  Window   : 13:00-19:00 UTC (18:30-00:30 IST)                     |
//|  Reference backtest (external M1-resolved data, Jan21-Oct26):     |
//|    308 trades | 37.0% win | +0.348R/trade | PF 1.56 | 6/6 yrs +   |
//|  ATTACH TO AN M15 XAUUSD CHART.                                   |
//+------------------------------------------------------------------+
#property copyright "A+ SMC/ICT EMA"
#property version   "1.00"
#property strict

#include <Trade/Trade.mqh>
CTrade trade;

//--- setup rules
input group           "=== Setup rules (as backtested) ==="
input int    InpPivLen          = 2;      // Swing fractal length
input int    InpMaxWait         = 12;     // Max bars sweep -> CHoCH
input double InpRR              = 5.0;    // Risk:Reward target
input double InpAtrBufMult      = 0.10;   // Stop buffer (x ATR14)

input group           "=== Filters (all true = tested A+ combo) ==="
input bool   InpUseH1Bias       = true;   // H1 EMA9/21 bias
input bool   InpUseEmaAlign     = true;   // M15 EMA9/21 alignment
input bool   InpUseFVG          = true;   // FVG in impulse

input group           "=== Session (UTC) ==="
input bool   InpUseSession      = true;   // Restrict to tested window
input int    InpSessFromUTC     = 13;     // From hour (UTC)
input int    InpSessToUTC       = 19;     // To hour (UTC)
input int    InpBrokerGMTOffset = 2;      // Broker server time - GMT (CHECK THIS!)

input group           "=== Risk ==="
input double InpRiskPct         = 0.5;    // Risk per trade (% of balance)
input int    InpMaxTradesPerDay = 2;      // Daily trade cap
input bool   InpOnePositionOnly = true;   // Only one open position
input long   InpMagic           = 20260109;

//--- handles
int hEma9=INVALID_HANDLE, hEma21=INVALID_HANDLE;
int hH1Ema9=INVALID_HANDLE, hH1Ema21=INVALID_HANDLE, hAtr=INVALID_HANDLE;

//--- state machine
double g_swH=0, g_swL=0;
bool   g_hasSwH=false, g_hasSwL=false;
bool   g_armedL=false, g_armedS=false;
double g_sweepLo=0, g_sweepHi=0, g_tgtH=0, g_tgtL=0;
double g_runLo=0, g_runHi=0;
bool   g_fvgL=false, g_fvgS=false;
int    g_armAgeL=0, g_armAgeS=0;
datetime g_lastBar=0;
int    g_tradesToday=0; int g_curDay=-1;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(Period()!=PERIOD_M15)
      Print("WARNING: designed for M15. Current TF=",EnumToString((ENUM_TIMEFRAMES)Period()));

   hEma9    = iMA(_Symbol, PERIOD_M15, 9,  0, MODE_EMA, PRICE_CLOSE);
   hEma21   = iMA(_Symbol, PERIOD_M15, 21, 0, MODE_EMA, PRICE_CLOSE);
   hH1Ema9  = iMA(_Symbol, PERIOD_H1,  9,  0, MODE_EMA, PRICE_CLOSE);
   hH1Ema21 = iMA(_Symbol, PERIOD_H1,  21, 0, MODE_EMA, PRICE_CLOSE);
   hAtr     = iATR(_Symbol, PERIOD_M15, 14);
   if(hEma9==INVALID_HANDLE||hEma21==INVALID_HANDLE||hH1Ema9==INVALID_HANDLE||
      hH1Ema21==INVALID_HANDLE||hAtr==INVALID_HANDLE)
     { Print("Indicator handle error"); return(INIT_FAILED); }

   trade.SetExpertMagicNumber(InpMagic);
   trade.SetTypeFillingBySymbol(_Symbol);
   trade.SetDeviationInPoints(30);
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   IndicatorRelease(hEma9); IndicatorRelease(hEma21);
   IndicatorRelease(hH1Ema9); IndicatorRelease(hH1Ema21); IndicatorRelease(hAtr);
  }

//+------------------------------------------------------------------+
double Val(int handle, int shift)
  {
   double b[]; ArraySetAsSeries(b,true);
   if(CopyBuffer(handle,0,shift,1,b)<1) return(0.0);
   return(b[0]);
  }

bool HasOpenPosition()
  {
   for(int i=PositionsTotal()-1;i>=0;i--)
     {
      ulong tk=PositionGetTicket(i);
      if(tk==0) continue;
      if(PositionGetString(POSITION_SYMBOL)==_Symbol &&
         PositionGetInteger(POSITION_MAGIC)==InpMagic) return(true);
     }
   return(false);
  }

int UtcHourOfBar(int shift)
  {
   datetime bt = iTime(_Symbol, PERIOD_M15, shift);
   datetime utc = bt - (datetime)InpBrokerGMTOffset*3600;
   MqlDateTime dt; TimeToStruct(utc, dt);
   return(dt.hour);
  }

double CalcLots(double riskDistance)
  {
   if(riskDistance<=0) return(0.0);
   double tickVal  = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_VALUE);
   double tickSize = SymbolInfoDouble(_Symbol, SYMBOL_TRADE_TICK_SIZE);
   if(tickVal<=0 || tickSize<=0) return(0.0);
   double riskMoney = AccountInfoDouble(ACCOUNT_BALANCE) * InpRiskPct / 100.0;
   double lossPerLot = (riskDistance / tickSize) * tickVal;
   if(lossPerLot<=0) return(0.0);
   double lots = riskMoney / lossPerLot;

   double step = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_STEP);
   double mn   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MIN);
   double mx   = SymbolInfoDouble(_Symbol, SYMBOL_VOLUME_MAX);
   if(step>0) lots = MathFloor(lots/step)*step;
   lots = MathMax(mn, MathMin(mx, lots));
   return(NormalizeDouble(lots, 2));
  }

//+------------------------------------------------------------------+
void OnTick()
  {
   datetime bt = iTime(_Symbol, PERIOD_M15, 0);
   if(bt==g_lastBar) return;          // process once per new M15 bar
   g_lastBar = bt;

   MqlDateTime dnow; TimeToStruct(bt,dnow);
   if(dnow.day!=g_curDay){ g_curDay=dnow.day; g_tradesToday=0; }

   int need = 2*InpPivLen + 4;
   if(Bars(_Symbol,PERIOD_M15) < need+60) return;

   //--- confirm a swing that completed InpPivLen bars ago -------------
   int c = 1 + InpPivLen;                       // centre shift
   double cH = iHigh(_Symbol,PERIOD_M15,c);
   double cL = iLow (_Symbol,PERIOD_M15,c);
   bool isH=true, isL=true;
   for(int k=1;k<=2*InpPivLen+1;k++)
     {
      int sh = k;                               // shifts 1..2*piv+1
      if(sh==c) continue;
      if(iHigh(_Symbol,PERIOD_M15,sh) >= cH) isH=false;
      if(iLow (_Symbol,PERIOD_M15,sh) <= cL) isL=false;
     }
   if(isH){ g_swH=cH; g_hasSwH=true; }
   if(isL){ g_swL=cL; g_hasSwL=true; }

   //--- the just-closed bar (shift 1) ---------------------------------
   double o1=iOpen(_Symbol,PERIOD_M15,1), h1=iHigh(_Symbol,PERIOD_M15,1);
   double l1=iLow (_Symbol,PERIOD_M15,1), c1=iClose(_Symbol,PERIOD_M15,1);
   double h3=iHigh(_Symbol,PERIOD_M15,3), l3=iLow(_Symbol,PERIOD_M15,3);
   bool bullFVG = (l1 > h3);
   bool bearFVG = (h1 < l3);

   //--- BULL arm / maintain
   if(!g_armedL && g_hasSwL && l1 < g_swL && c1 > g_swL && g_hasSwH)
     { g_armedL=true; g_sweepLo=l1; g_tgtH=g_swH; g_runLo=l1; g_fvgL=false; g_armAgeL=0; }
   else if(g_armedL)
     {
      g_armAgeL++;
      g_runLo = MathMin(g_runLo, l1);
      if(bullFVG) g_fvgL=true;
      if(l1 < g_sweepLo || g_armAgeL > InpMaxWait) g_armedL=false;
     }
   //--- BEAR arm / maintain
   if(!g_armedS && g_hasSwH && h1 > g_swH && c1 < g_swH && g_hasSwL)
     { g_armedS=true; g_sweepHi=h1; g_tgtL=g_swL; g_runHi=h1; g_fvgS=false; g_armAgeS=0; }
   else if(g_armedS)
     {
      g_armAgeS++;
      g_runHi = MathMax(g_runHi, h1);
      if(bearFVG) g_fvgS=true;
      if(h1 > g_sweepHi || g_armAgeS > InpMaxWait) g_armedS=false;
     }

   //--- filters
   double e9=Val(hEma9,1), e21=Val(hEma21,1);
   double H9=Val(hH1Ema9,1), H21=Val(hH1Ema21,1);
   double atr=Val(hAtr,1);
   if(atr<=0) return;
   bool h1Bull = (H9 > H21);

   int uh = UtcHourOfBar(0);
   bool inSess = !InpUseSession || (uh>=InpSessFromUTC && uh<InpSessToUTC);

   // CHoCH is a ONE-SHOT decision point: the structure break either
   // qualifies on this bar or the sweep is consumed. Never wait for the
   // filters to turn true on a later bar -- that is NOT what was tested.
   bool chochL = g_armedL && c1 > g_tgtH;
   bool chochS = g_armedS && c1 < g_tgtL;

   bool okL = chochL && inSess
              && (!InpUseEmaAlign || e9 > e21)
              && (!InpUseH1Bias   || h1Bull)
              && (!InpUseFVG      || g_fvgL);
   bool okS = chochS && inSess
              && (!InpUseEmaAlign || e9 < e21)
              && (!InpUseH1Bias   || !h1Bull)
              && (!InpUseFVG      || g_fvgS);

   if(chochL) g_armedL = false;        // consumed either way
   if(chochS) g_armedS = false;

   if(!okL && !okS) return;
   if(InpOnePositionOnly && HasOpenPosition()) return;
   if(g_tradesToday >= InpMaxTradesPerDay)     return;

   double ask = SymbolInfoDouble(_Symbol, SYMBOL_ASK);
   double bid = SymbolInfoDouble(_Symbol, SYMBOL_BID);
   int    dg  = (int)SymbolInfoInteger(_Symbol, SYMBOL_DIGITS);
   double pt  = SymbolInfoDouble(_Symbol, SYMBOL_POINT);
   double stopLvl = (double)SymbolInfoInteger(_Symbol, SYMBOL_TRADE_STOPS_LEVEL)*pt;

   if(okL)
     {
      double entry = ask;
      double sl    = NormalizeDouble(g_runLo - InpAtrBufMult*atr, dg);
      double risk  = entry - sl;
      if(risk <= stopLvl || risk <= 0){ return; }
      double tp    = NormalizeDouble(entry + InpRR*risk, dg);
      double lots  = CalcLots(risk);
      if(lots>0 && trade.Buy(lots,_Symbol,0.0,sl,tp,"A+ SMC long"))
        { g_tradesToday++; PrintFormat("LONG %.2f lots  E=%.2f SL=%.2f TP=%.2f risk=%.2f",lots,entry,sl,tp,risk); }
     }
   else if(okS)
     {
      double entry = bid;
      double sl    = NormalizeDouble(g_runHi + InpAtrBufMult*atr, dg);
      double risk  = sl - entry;
      if(risk <= stopLvl || risk <= 0){ return; }
      double tp    = NormalizeDouble(entry - InpRR*risk, dg);
      double lots  = CalcLots(risk);
      if(lots>0 && trade.Sell(lots,_Symbol,0.0,sl,tp,"A+ SMC short"))
        { g_tradesToday++; PrintFormat("SHORT %.2f lots  E=%.2f SL=%.2f TP=%.2f risk=%.2f",lots,entry,sl,tp,risk); }
     }
  }
//+------------------------------------------------------------------+
