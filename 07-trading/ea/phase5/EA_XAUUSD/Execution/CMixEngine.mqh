//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - A327 strategy mix engine (Execution/CMixEngine.mqh).
//| Runs the strategy mix next to the EA's own MSNR H1 strategy, ported from research/best_combo_gold.py: MSNR
//| fresh_v / QM levels, EMA9 + MSNR rejection, Donchian, pullbacks and the later A4xx-A5xx members (inputs below).
//| Port rules: src/msnr.py, research/msnr_gold_robust .filt, src/smc.simulate (limit at the level, wait/hold bars,
//| 2R), research/gold_ema9_msnr; shorts = the long logic on the mirrored chart (1/price), converted back with 1/x.
//| Each new closed bar recomputes setups from the last inp_MixBars closed bars and acts only on a setup known at the
//| last closed bar. Risk: inp_MixRiskPct x weight per trade, total open-risk cap, news blackout, pendings cancelled
//| when a blackout starts. Compiled by .github/workflows/ea-compile.yml (MetaEditor on a Windows runner).
//+------------------------------------------------------------------+
#ifndef CMIXENGINE_MQH
#define CMIXENGINE_MQH
#include "../Include/Defines.mqh"
#include <Trade/Trade.mqh>
#include "CBrainModel.mqh"          // A394: generated model arrays + BrainScore()
#include "CMlGate.mqh"              // A443: ML gate (ensemble trees + 23 inputs)
#include "CBrainAll.mqh"            // A491: ML brain check in front of every other entry (research/brain_all.py)
#include "CForecastGate.mqh"        // A562 (v2.0): advisory desk rule, 24-hour forecast skip / half size (also brings A565 CSetupDayStop)

input group    "=== A327 STRATEGY MIX ==="
input bool     inp_MixEnabled        = true;   // Trade the 12 extra mix strategies
input double   inp_MixRiskPct        = 0.40;   // % of equity risked per mix trade x strategy weight (A336 quant re-test scenario G)
input double   inp_MixMaxOpenRiskPct = 2.0;    // Max total risk of open mix trades + pendings (% equity). A335: 2% keeps a 3.7x gap (worst seen) at 7.4%, inside the 10% limit
input double   inp_MixSpikeAtr       = 3.0;    // A335: skip new entries if the last closed M15 bar was wider than this x ATR(M15)
input int      inp_MixBars           = 3000;   // Closed bars used to rebuild setups (port check: exact match from 2,000)
input double   inp_MixMaxLot         = 0.10;   // A336 (#3/#4): hard lot cap per mix order
input double   inp_MinStopUsd        = 1.50;   // A336 (#4): minimum stop distance for a mix order (price units, $ on XAUUSD)
input group    "=== A336 MIX STRATEGY WEIGHTS (risk x weight; 0 = off; quant re-test scenario G) ==="
input double   inp_W_FreshLongH1     = 0.0;    // MSNR fresh_v long H1 (off: A376 lost in EA order)
input double   inp_W_QmLongH1        = 0.0;    // MSNR qm long H1 (off: A376 lost in EA order)
input double   inp_W_QmShortH1       = 0.0;    // MSNR qm short H1 (off: A376 lost in EA order)
input double   inp_W_Ema9H2          = 0.0;    // EMA9 H2 (off)
input double   inp_W_FreshLongH2     = 0.0;    // MSNR fresh_v long H2 (off: A376 lost in EA order)
input double   inp_W_FreshShortH2    = 0.0;    // MSNR fresh_v short H2 (off: A376 lost in EA order)
input double   inp_W_QmLongH2        = 0.0;    // MSNR qm long H2 (off)
input double   inp_W_Ema9H4          = 0.0;    // EMA9 H4 (off)
input double   inp_W_FreshLongH4     = 0.0;    // MSNR fresh_v long H4 (off: A376 lost in EA order)
input double   inp_W_FreshShortH4    = 0.0;    // MSNR fresh_v short H4 (off)
input double   inp_W_QmLongH4        = 0.0;    // MSNR qm long H4 (off: A376 lost in EA order)
input double   inp_W_QmShortH4       = 0.0;    // MSNR qm short H4 (off)
input double   inp_W_FreshLongH12    = 1.0;    // MSNR fresh_v long H12 (A376: the one sleeve that passed the EA-order retest)
input double   inp_W_FreshLongM5     = 0.0;    // MSNR fresh_v long M5 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_FreshShortM5    = 0.0;    // MSNR fresh_v short M5 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_QmLongM5        = 0.0;    // MSNR qm long M5 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_QmShortM5       = 0.0;    // MSNR qm short M5 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_FreshLongM15    = 0.0;    // MSNR fresh_v long M15 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_FreshShortM15   = 0.0;    // MSNR fresh_v short M15 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_QmLongM15       = 0.0;    // MSNR qm long M15 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_QmShortM15      = 0.0;    // MSNR qm short M15 scalp (A395; off: loses about 0.08R a trade after spread in the backtest)
input double   inp_W_DonchH4         = 0.0;    // Donchian 20/10 trend breakout H4 (A401/A403: +0.141R over 753 trades; off unless a preset turns it on)
input double   inp_W_NewsDrift       = 0.0;    // News drift (A410/A419: +0.129R over 334 trades, fading since 2018; off unless a preset turns it on)
input int      inp_DonchLastEntryHour = 24;    // A419: Donchian entries only up to this server hour (15 = Asia + London sessions; 24 = any hour)
input double   inp_W_DonchH1         = 0.0;    // A420: Donchian 20/10 on H1, only with the H4 trend (A413: +0.064R)
input double   inp_W_DonchM30        = 0.0;    // A420: Donchian 20/10 on M30, only with the H4 trend (A413: +0.036R, no margin for a wider spread)
input double   inp_W_PullM15         = 0.0;    // A420: M15 pullback entry with the H4 trend, exit when the H4 trend ends (A414: +0.112R, wins 1 trade in 8)
input double   inp_W_Williams        = 0.0;
input bool     inp_MixMLGate         = false;  // A443: skip a lower-timeframe signal (Donchian H1/M30, pullback M15/M5) when the ML probability is below its member's win rate (A442 I1)
input bool     inp_MixMLNews         = false;  // A471: with inp_MixMLGate, also feed the gate 3 gold-news tone inputs (GDELT file from the server); no fresh file = the 23-input model
input bool     inp_MixLowerOneAtATime = false;  // A438: an H1/M30/M15/M5 trend entry is skipped while another of them is open (any side)    // A434: Larry Williams volatility breakout (A433: +0.099R, 51% wins, 2.4 a week); bailout exit
input int      inp_MixMaxPerSetup = 1;        // A497: Donchian H1/M30 and pullback M15/M5 may hold up to this many trades of the same setup at once (1 = one at a time, as before)
input double   inp_WildGoldCut    = 0.0;      // A517-A519 (v1.9): skip Donchian H1 and pullback M15 when D1 ATR14 / its 100-day median is above this (0 = off, as v1.8)
input double   inp_MixMinLotRiskX = 1.5;      // A499: when 0.01 lot is more than the risk budget, take it only if it risks at most this many times the budget (1.0-3.0)
input double   inp_W_VolumeProfile   = 0.0;    // A450: volume-profile accumulation breakout, H1 (A451: +0.039R, 1.5 a week; off for E8)
input double   inp_W_EMT             = 0.0;    // A461: Exhaustion Mean Theory, M5 (A460 failed: -0.077R; on by Akhil's decision 9 Dec 2026)
input double   inp_W_FriendSMC       = 0.0;    // A468: friend's sweep -> CHoCH -> FVG M15 entry with our 24 h exit (F1: passed the money test on FTMO 2-Step and The5ers High Stakes only)
input double   inp_W_OBStrong        = 0.0;    // A463: strong order-block first retest, H1 zones (A462: +0.211R, last two years -0.037R; on by Akhil's decision 9 Dec 2026)
input double   inp_W_VwapFail        = 0.0;    // A491: VWAP band breakout fail, M5 (research/vwap_breakout_fail.py, trial 603); off unless a preset turns it on
input double   inp_W_Grid            = 0.0;    // A600: grid M15 on (> 0) or off (0); A602: also its risk weight for the dynamic lot (Lot())
input int      inp_GridLevels        = 2;      // A600: limit orders each side of price (1-5)
input double   inp_GridStepAtr       = 1.0;    // A600: gap between levels = this x ATR(14, M15)
input double   inp_GridStopSteps     = 1.5;    // A600: each order's stop, in gaps beyond its entry (at the broker)
input double   inp_GridTpSteps       = 1.0;    // A600: each order's target, in gaps (the grid takes one gap back)
input int      inp_GridMaxOpen       = 2;      // A600: most grid trades open at once (no averaging down past this)
input double   inp_GridLot           = 0.01;   // A600: lot per grid order only when inp_GridDynLot is false
input bool     inp_MixBrainAll       = false;  // A491: the ML brain (CBrainAll) checks every entry outside the A443 gate; it blocks only the setups where its skips made money in the replay, and logs its view on the rest; no price history = no trade
input double   inp_W_PullM5          = 0.0;    // A420: the same on M5 (A414: +0.093R, wins 1 trade in 11, negative at doubled spread)
input bool     inp_MixStreakSizing   = false;  // A376: 1.5x after a win / 0.75x after a loss (off: not part of the EA-order test)
input bool     inp_MixCushionSizing  = false;  // A421: risk x (equity - firm loss limit) / (start size - firm loss limit), never above 1: smaller trades the closer the limit
input double   inp_MixTargetR        = 2.0;    // A387: target of the limit-order strategies in R (2.0 = as tested since A376; 1.0 = more winners, less profit)
input bool     inp_MixKeepSlow       = false;  // A389: true = 12h+ limit orders rest through rollover/news/spike gates (A376). Off: the live-matched backtests (A386, A388) cancel on every gate, and that tested better
input double   inp_BrainMin          = 0.0;    // A394: quant brain filter. Above 0 = place a limit order only when the brain's score is at least this (0 = off)

#define MIX_N 34
#define MIX_FRESH 0
#define MIX_QM    1
#define MIX_EMA9  2
#define MIX_DONCH 3   // A402: Donchian trend breakout (market order, exit on the opposite 10-bar channel)
#define MIX_NEWS  4   // A419: news drift (125 minutes after a scheduled US release, with the move, 24-hour hold)
#define MIX_PULL  5   // A420: small-chart pullback entry with the H4 trend, exit when that H4 trend ends
#define MIX_VP    7   // A450: volume-profile accumulation box breakout (research/volume_profile.py, trial 596)
#define MIX_EMT   8   // A461: Exhaustion Mean Theory (research/exhaustion_mean.py, trial 605)
#define MIX_VWF  11   // A491: VWAP band breakout fail (research/vwap_breakout_fail.py, trial 603)
#define MIX_SMC  10   // A468: friend's A+ SMC entry (research/friend_smc.py + friend_smc_enh.py F1)
#define MIX_OB    9   // A463: strong order-block first retest (research/ob_strength.py, strong tier)
#define MIX_WILL  6   // A434: Williams volatility breakout: day open +/- 0.5 x previous day range, stop 0.5 x range, bailout at the first profitable day open, 6-day cap
#define MIX_GRID 12   // A600: grid M15 (Akhil 1 Jan 2027: "Deploy grid trading"): ladder of 0.01 limits, each with its own stop and target, his steps, inside the 2% cap

struct MixStrat
{
   string          name;
   ENUM_TIMEFRAMES tf;
   int             kind;
   int             side;      // +1 long, -1 short, 0 both (EMA9)
   int             wait;      // bars a limit order may wait
   int             hold;      // bars a trade may run
   datetime        last_bar;  // open time of the last processed closed bar
   double          last_r;    // R of this strategy's last closed trade (streak sizing)
   double          weight;    // A336: risk weight (0 = strategy off)
   datetime        exit_bar;  // A402: last closed bar already checked for a channel exit (MIX_DONCH)
};

struct MixLv { int known; double price; int kind; int origin; };   // kind +1 V (support), -1 A (resistance)

struct MixBars
{
   double o[]; double h[]; double l[]; double c[]; double a[]; double e[];
   int    n;
};

class CMixEngine
{
private:
   MixStrat m_s[MIX_N];
   CTrade   m_trade;
   int      m_atr15;            // A335 spike check
   bool     m_ready;
   datetime m_last_news_check;
   //--- A336 gate cache (#5/#16) and per-ticket retry throttle (#25)
   datetime m_gate_time;
   bool     m_gate_ok;
   bool     m_gate_hard;     // A376: gate closed by a risk rule (session, circuit breaker, daily/account limits)
   bool     m_keep_slow;     // A376: next CancelPendings() keeps the pendings of 12h+ strategies
   string   m_gate_why;
   string   m_gate_logged;
   datetime m_hist_t[];        // A443: close time, strategy and R of the account's closed mix trades (member_last20 / brain_last20)
   int      m_hist_i[];
   double   m_hist_r[];
   datetime m_vp_next;         // A450: no new volume-profile signal before this time (24 h after the last)
   datetime m_smc_day;         // A468: server day of the trade counter below (the friend's 2-trades-a-day cap)
   int      m_smc_n;
   datetime m_emt_busy;        // A461: setups at or before this M5 bar are used
   datetime m_vwf_day;         // A491: server day of the VWAP fail signal counter below (3 a day, as tested)
   int      m_vwf_n;
   datetime m_vwf_last;        // A491: last M5 bar checked
   ulong    m_thr_tk[32];
   datetime m_thr_t[32];
   int      m_thr_i;
   double   m_fcMult; int m_szSide;   // A562: size multiplier from FcPass(), used once by the next Lot(); A580: side for the lot sizer

   long Magic(int i) const { return Config.MagicNumber + MIX_MAGIC_OFFSET + i; }

   void Def(int i, string nm, ENUM_TIMEFRAMES tf, int kind, int side, int wait, int hold, double weight)
   {
      m_s[i].name = nm; m_s[i].tf = tf; m_s[i].kind = kind; m_s[i].side = side;
      m_s[i].wait = wait; m_s[i].hold = hold; m_s[i].last_bar = 0; m_s[i].last_r = 0.0; m_s[i].exit_bar = 0;
      m_s[i].weight = MathMax(0.0, weight);
   }

   //--- closed bars oldest-first; mirror = 1/price (high<->low swap); ATR(14) simple mean; EMA9 span 9
   bool Load(ENUM_TIMEFRAMES tf, bool mirror, MixBars &b)
   {
      MqlRates r[];
      ArraySetAsSeries(r, false);
      int n = CopyRates(EA_SYMBOL, tf, 1, inp_MixBars, r);
      if(n < 60) return false;
      b.n = n;
      ArrayResize(b.o, n); ArrayResize(b.h, n); ArrayResize(b.l, n);
      ArrayResize(b.c, n); ArrayResize(b.a, n); ArrayResize(b.e, n);
      for(int i = 0; i < n; i++)
      {
         if(r[i].low <= 0) return false;
         if(!mirror) { b.o[i] = r[i].open; b.h[i] = r[i].high; b.l[i] = r[i].low; b.c[i] = r[i].close; }
         else        { b.o[i] = 1.0 / r[i].open; b.h[i] = 1.0 / r[i].low; b.l[i] = 1.0 / r[i].high; b.c[i] = 1.0 / r[i].close; }
      }
      double tr[]; ArrayResize(tr, n);
      for(int i = 0; i < n; i++)
      {
         double hl = b.h[i] - b.l[i];
         tr[i] = (i == 0) ? hl : MathMax(hl, MathMax(MathAbs(b.h[i] - b.c[i - 1]), MathAbs(b.l[i] - b.c[i - 1])));
      }
      double sum = 0.0;
      for(int i = 0; i < n; i++)
      {
         sum += tr[i];
         if(i >= 14) sum -= tr[i - 14];
         b.a[i] = (i >= 13) ? sum / 14.0 : -1.0;               // -1 = not available (python NaN)
      }
      // python: row 0's TR = high-low (pandas max skips the missing previous close), first ATR at i = 13
      double al = 2.0 / 10.0;
      b.e[0] = b.c[0];
      for(int i = 1; i < n; i++) b.e[i] = al * b.c[i] + (1.0 - al) * b.e[i - 1];
      return true;
   }

   //--- python src/msnr.levels(d, k=2)
   int Levels(const MixBars &b, MixLv &lv[], int k = 2)
   {
      ArrayResize(lv, 0);
      int m = 0;
      for(int i = 1; i < b.n; i++)
      {
         int ca = (b.c[i - 1] > b.o[i - 1]) ? 1 : (b.c[i - 1] < b.o[i - 1] ? -1 : 0);
         int cb = (b.c[i] > b.o[i]) ? 1 : (b.c[i] < b.o[i] ? -1 : 0);
         int kind = 0;
         if(ca == 1 && cb == -1) kind = -1;
         else if(ca == -1 && cb == 1) kind = 1;
         else continue;
         int p = i - 1, known = i;
         int lo = p - k, hi = p + k + 1;
         if(lo < 0 || hi > b.n) continue;
         bool key = true;
         for(int j = lo; j < hi && key; j++)
            if((kind == -1 && b.c[j] > b.c[p]) || (kind == 1 && b.c[j] < b.c[p])) key = false;
         if(!key) continue;
         known = MathMax(i, p + k);
         ArrayResize(lv, m + 1);
         lv[m].known = known; lv[m].price = b.c[p]; lv[m].kind = kind; lv[m].origin = p;
         m++;
      }
      return m;
   }

   bool EmaOk(const MixBars &b, int t) const { return t >= 1 && b.c[t] > b.e[t] && b.e[t] > b.e[t - 1]; }

   //--- fresh_v zone known at the last bar (first one in python order). Returns false if none.
   bool FreshZone(const MixBars &b, double &top, double &stop)
   {
      MixLv lv[];
      int m = Levels(b, lv);
      int last = b.n - 1;
      if(b.a[last] < 0) return false;
      for(int q = 0; q < m; q++)
      {
         if(lv[q].known > last) continue;
         int role = (lv[q].kind == 1) ? 1 : -1;
         bool fresh_now = (lv[q].known == last && role == 1);
         for(int t = lv[q].known + 1; t <= last; t++)
         {
            if(role == 1) { if(b.c[t] < lv[q].price) role = -1; }
            else          { if(b.c[t] > lv[q].price) { role = 1; if(t == last) fresh_now = true; } }
         }
         if(!fresh_now || b.c[last] <= lv[q].price) continue;
         if(!EmaOk(b, last)) return false;                     // filter applies to the zone's bar
         top  = lv[q].price;
         stop = lv[q].price - 1.0 * b.a[last];
         return true;
      }
      return false;
   }

   //--- qm zone known at the last bar
   bool QmZone(const MixBars &b, double &top, double &stop)
   {
      MixLv lv[];
      int m = Levels(b, lv);
      int last = b.n - 1;
      for(int q = 0; q < m; q++)
      {
         if(lv[q].kind != 1) continue;
         int brk = -1;
         for(int t = lv[q].known + 1; t < b.n; t++)
            if(b.c[t] < b.o[t] && b.c[t] < lv[q].price) { brk = t; break; }
         if(brk < 0) continue;
         int mid = -1;
         for(int r = 0; r < m; r++)
            if(lv[r].kind == -1 && lv[q].origin < lv[r].origin && lv[r].known <= brk) mid = r;
         if(mid < 0) continue;
         int up = -1;
         for(int t = brk + 1; t < b.n; t++)
            if(b.c[t] > b.o[t] && b.c[t] > lv[mid].price) { up = t; break; }
         if(up != last || b.a[up] < 0) continue;
         double head = b.l[brk];
         for(int t = brk; t <= up; t++) head = MathMin(head, b.l[t]);
         if(head >= lv[q].price || b.c[up] <= lv[q].price) continue;
         if(!EmaOk(b, up)) continue;
         top  = lv[q].price;
         stop = head - 0.1 * b.a[up];
         return true;
      }
      return false;
   }

   //--- research/gold_ema9_msnr.setups: signal at the last bar (side, stop). Real prices, both sides.
   //--- A402 Donchian 20/10 (research/new_families.py::donchian): the last closed bar closes beyond the high/low of the
   //    20 bars before it; stop distance = 2 x ATR(20) (mean true range of the last 20 closed bars)
   bool DonchSignal(const MixBars &b, int &side, double &dist)
   {
      int k = b.n - 1;
      side = 0; dist = 0.0;
      if(k < 21) return false;
      double hh = b.h[k - 1], ll = b.l[k - 1], tr = 0.0;
      for(int j = k - 20; j <= k - 1; j++) { hh = MathMax(hh, b.h[j]); ll = MathMin(ll, b.l[j]); }
      for(int j = k - 19; j <= k; j++)
         tr += MathMax(b.h[j] - b.l[j], MathMax(MathAbs(b.h[j] - b.c[j - 1]), MathAbs(b.l[j] - b.c[j - 1])));
      dist = 2.0 * tr / 20.0;
      side = (b.c[k] > hh) ? 1 : ((b.c[k] < ll) ? -1 : 0);
      return (side != 0 && dist > 0.0);
   }

   //--- A402 channel exit: 1 = close the trade (last closed bar closes beyond the opposite 10-bar channel), 0 = keep, -1 = bars not ready
   int DonchExit(int i, int side)
   {
      MixBars b;
      if(!Load(m_s[i].tf, false, b)) return -1;
      int k = b.n - 1;
      if(k < 11) return -1;
      double hh = b.h[k - 1], ll = b.l[k - 1];
      for(int j = k - 10; j <= k - 1; j++) { hh = MathMax(hh, b.h[j]); ll = MathMin(ll, b.l[j]); }
      if(side == 1) return (b.c[k] < ll) ? 1 : 0;
      return (b.c[k] > hh) ? 1 : 0;
   }

   //--- A420 H4 trend state (research/scalp_trend.py::h4_state): +1 / -1 from the close of an H4 20-bar breakout until
   //    the close of the bar that exits it (close beyond the opposite 10-bar channel), else 0. Replayed over the loaded bars.
   int H4State()
   {
      MixBars b;
      if(!Load(PERIOD_H4, false, b)) return 0;
      int s = 0;
      for(int k = 20; k < b.n; k++)
      {
         double hh20 = b.h[k - 1], ll20 = b.l[k - 1], hh10 = b.h[k - 1], ll10 = b.l[k - 1];
         for(int j = k - 20; j <= k - 1; j++)
         {
            hh20 = MathMax(hh20, b.h[j]); ll20 = MathMin(ll20, b.l[j]);
            if(j >= k - 10) { hh10 = MathMax(hh10, b.h[j]); ll10 = MathMin(ll10, b.l[j]); }
         }
         if(s == 1 && b.c[k] < ll10) s = 0;
         else if(s == -1 && b.c[k] > hh10) s = 0;
         if(s == 0) s = (b.c[k] > hh20) ? 1 : ((b.c[k] < ll20) ? -1 : 0);
      }
      return s;
   }

   //--- A420 pullback with the trend (research/brain_v7.py::entry_exit): the last closed bar closes outside the Bollinger
   //    band (20, 2.0) against the H4 trend; stop distance = 2 x ATR(20) of this chart
   bool PullSignal(const MixBars &b, int h4, int &side, double &dist)
   {
      int k = b.n - 1;
      side = 0; dist = 0.0;
      if(k < 20 || h4 == 0) return false;
      double sum = 0.0, sq = 0.0, tr = 0.0;
      for(int j = k - 19; j <= k; j++)
      {
         sum += b.c[j];
         tr  += MathMax(b.h[j] - b.l[j], MathMax(MathAbs(b.h[j] - b.c[j - 1]), MathAbs(b.l[j] - b.c[j - 1])));
      }
      double sma = sum / 20.0;
      for(int j = k - 19; j <= k; j++) sq += (b.c[j] - sma) * (b.c[j] - sma);
      double sd = MathSqrt(sq / 20.0);
      dist = 2.0 * tr / 20.0;
      if(h4 == 1 && b.c[k] < sma - 2.0 * sd) side = 1;
      if(h4 == -1 && b.c[k] > sma + 2.0 * sd) side = -1;
      return (side != 0 && dist > 0.0);
   }

   //--- A420 one market order with a stop and no target, behind the same sizing, risk-room, order and dry-run checks
   //--- A434: research/world_cup.py williams(). The M1 bar that just closed must be today's FIRST bar to trade through
   //    open + 0.5 x yesterday's range (buy) or open - 0.5 x range (sell); both in the same minute = no trade; a day whose
   //    first cross is already past is done (as tested: one candidate a day, lost if the gate was shut).
   bool WillSignal(datetime bar, int &side, double &dist)
   {
      datetime day0 = iTime(EA_SYMBOL, PERIOD_D1, 0);
      if(day0 == 0 || bar < day0) return false;
      double rg = iHigh(EA_SYMBOL, PERIOD_D1, 1) - iLow(EA_SYMBOL, PERIOD_D1, 1), op = iOpen(EA_SYMBOL, PERIOD_D1, 0);
      if(rg <= 0 || op <= 0) return false;
      double up = op + 0.5 * rg, dn = op - 0.5 * rg;
      int s_bar = iBarShift(EA_SYMBOL, PERIOD_M1, bar, true);
      int s_day = iBarShift(EA_SYMBOL, PERIOD_M1, day0, false);
      if(s_bar < 0 || s_day < 0) return false;
      if(iTime(EA_SYMBOL, PERIOD_M1, s_day) < day0) s_day--;                  // the first M1 bar of the day (gold opens after midnight)
      for(int q = s_day; q >= s_bar; q--)
      {
         bool u = iHigh(EA_SYMBOL, PERIOD_M1, q) >= up, d = iLow(EA_SYMBOL, PERIOD_M1, q) <= dn;
         if(!u && !d) continue;
         if(q != s_bar || (u && d)) return false;
         side = u ? 1 : -1; dist = MathMax(0.5 * rg, 1.5);
         return true;
      }
      return false;
   }

   //--- A491: true = trade allowed (check off, not a brain-checked setup, or p >= the setup's cut). No inputs = no trade.
   bool FcPass(int i, int side) { m_szSide = side; return CForecastGate::Pass(m_s[i].name, side, m_fcMult); }   // A562 (v2.0): desk rule, sets m_fcMult

   bool BrainAllPass(int i, int side, double dist)
   {
      if(!inp_MixBrainAll || CBrainAll::Slot(i) < 0) return true;
      double p = 0, cut = 0; bool block = true;
      if(!CBrainAll::Prob(i, TimeCurrent(), side, dist, p, cut, block)) { Logger.Info("MIX", m_s[i].name + " ML brain inputs not ready: skipped"); return false; }
      bool ok = (p >= cut);
      Logger.Info("MIX", StringFormat("%s ML brain %s p=%.3f cut=%.3f -> %s", m_s[i].name, side == 1 ? "BUY" : "SELL", p, cut,
                  ok ? "take" : (block ? "skip" : "would skip, watching only (its skips lost money in the replay)")));
      return ok || !block || CMinTrades::Take(m_s[i].name, "ML brain");   // A596: minimum trades a day
   }

   void SendMarket(int i, datetime bar, int side, double dist)
   {
      string why;
      if(!BrainAllPass(i, side, dist)) return;                                 // A491
      if(!FcPass(i, side)) return;                                             // A562 (v2.0)
      MqlTick tk; if(!SymbolInfoTick(EA_SYMBOL, tk)) return;
      double en = (side == 1) ? tk.ask : tk.bid;
      double st = en - side * dist;
      double r_usd; double lot = Lot(i, dist, r_usd);
      if(lot <= 0 || !RoomFor(r_usd)) return;
      if(!OrderAllowed(side, lot, en, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
      string cm = StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar);
      if(Config.DryRun)
      {
         Logger.Info("MIX", StringFormat("DRY-RUN %s %s market lot=%.2f sl=%.2f no tp (not sent)", m_s[i].name, side == 1 ? "BUY" : "SELL", lot, st));
         return;
      }
      m_trade.SetExpertMagicNumber(Magic(i));
      bool ok = (side == 1) ? m_trade.Buy(lot, EA_SYMBOL, 0, NormalizeDouble(st, _Digits), 0, cm)
                            : m_trade.Sell(lot, EA_SYMBOL, 0, NormalizeDouble(st, _Digits), 0, cm);
      { string al = StringFormat("%s %s market lot=%.2f sl=%.2f no tp ok=%d rc=%d", m_s[i].name, side == 1 ? "BUY" : "SELL", lot, st, (int)ok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
   }



   //--- A443: research member code (ml_meta.MEMBERS) of a gated strategy, -1 = never gated
   int MlMember(int i)
   {
      if(m_s[i].kind == MIX_DONCH && m_s[i].tf == PERIOD_H1)  return 2;
      if(m_s[i].kind == MIX_DONCH && m_s[i].tf == PERIOD_M30) return 3;
      if(m_s[i].kind == MIX_PULL  && m_s[i].tf == PERIOD_M15) return 4;
      if(m_s[i].kind == MIX_PULL  && m_s[i].tf == PERIOD_M5)  return 5;
      return -1;
   }

   void HistPush(datetime t, int i, double r)
   {
      int n = ArraySize(m_hist_t); ArrayResize(m_hist_t, n + 1); ArrayResize(m_hist_i, n + 1); ArrayResize(m_hist_r, n + 1);
      int q = n; while(q > 0 && m_hist_t[q - 1] > t) { m_hist_t[q] = m_hist_t[q - 1]; m_hist_i[q] = m_hist_i[q - 1]; m_hist_r[q] = m_hist_r[q - 1]; q--; }
      m_hist_t[q] = t; m_hist_i[q] = i; m_hist_r[q] = r;
   }
   //--- ml_meta.past_mean: mean R of the last 20 closed trades (of strategy i, or all when i < 0) that closed before ti; 0 when none
   double PastMean(datetime ti, int i)
   {
      double s = 0; int k = 0;
      for(int q = ArraySize(m_hist_t) - 1; q >= 0 && k < 20; q--)
      {
         if(m_hist_t[q] >= ti) continue;
         if(i >= 0 && m_hist_i[q] != i) continue;
         s += m_hist_r[q]; k++;
      }
      return (k > 0) ? s / k : 0.0;
   }
   //--- the account's closed mix trades from history, at start (R = net P&L / risk $ in the entry comment, as OnTransaction)
   void HistRebuild()
   {
      ArrayResize(m_hist_t, 0); ArrayResize(m_hist_i, 0); ArrayResize(m_hist_r, 0);
      if(!HistorySelect(TimeCurrent() - 400 * 86400, TimeCurrent() + 86400)) return;
      long pid[]; double pnl[], risk[]; datetime tout[]; int six[]; int np = 0;
      for(int d = 0; d < HistoryDealsTotal(); d++)
      {
         ulong dt = HistoryDealGetTicket(d); if(dt == 0) continue;
         if(HistoryDealGetString(dt, DEAL_SYMBOL) != EA_SYMBOL) continue;
         int i = (int)(HistoryDealGetInteger(dt, DEAL_MAGIC) - Config.MagicNumber - MIX_MAGIC_OFFSET);
         if(i < 0 || i >= MIX_N) continue;
         long id = HistoryDealGetInteger(dt, DEAL_POSITION_ID); int q = -1;
         for(int j = 0; j < np; j++) if(pid[j] == id) { q = j; break; }
         if(q < 0) { q = np++; ArrayResize(pid, np); ArrayResize(pnl, np); ArrayResize(risk, np); ArrayResize(tout, np); ArrayResize(six, np); pid[q] = id; pnl[q] = 0; risk[q] = 0; tout[q] = 0; six[q] = i; }
         pnl[q] += HistoryDealGetDouble(dt, DEAL_PROFIT) + HistoryDealGetDouble(dt, DEAL_SWAP) + HistoryDealGetDouble(dt, DEAL_COMMISSION);
         long en = HistoryDealGetInteger(dt, DEAL_ENTRY);
         if(en == DEAL_ENTRY_IN)
         {
            string parts[]; if(StringSplit(HistoryDealGetString(dt, DEAL_COMMENT), StringGetCharacter("|", 0), parts) >= 2) risk[q] = StringToDouble(parts[1]);
         }
         else if(en == DEAL_ENTRY_OUT || en == DEAL_ENTRY_OUT_BY) tout[q] = (datetime)HistoryDealGetInteger(dt, DEAL_TIME);
      }
      for(int q = 0; q < np; q++)
      {
         if(tout[q] == 0 || PositionSelectByTicket((ulong)pid[q])) continue;
         HistPush(tout[q], six[q], (risk[q] > 0) ? pnl[q] / risk[q] : (pnl[q] > 0 ? 1.0 : -1.0));
      }
      Logger.Info("MIX", StringFormat("ML gate: %d closed mix trades loaded for the track-record inputs", ArraySize(m_hist_t)));
   }
   //--- A443: research/ml_meta.py features() at entry minute ti (bar close of the signal), member code mc, side, stop distance
   bool MlFeatures(int i, int mc, int side, double dist, datetime ti, double &x[], bool &nan[])
   {
      ArrayResize(x, MLG_NF); ArrayResize(nan, MLG_NF); ArrayInitialize(x, 0.0); ArrayInitialize(nan, false);
      MqlRates c1[]; if(CopyRates(EA_SYMBOL, PERIOD_M1, ti - 60, 1, c1) < 1) return false;
      double c0 = c1[0].close;
      MqlDateTime mt; TimeToStruct(CClock::ResearchTime(ti), mt);   // A590: research clock (New York + 7)
      x[0] = mc; x[1] = side; x[2] = (mt.hour < 10) ? 0 : ((mt.hour < 16) ? 1 : 2); x[3] = mt.hour; x[4] = (mt.day_of_week + 6) % 7;
      x[5] = dist;
      //--- daily inputs from completed days before ti's day
      MqlRates d[]; datetime day0 = ti - (ti % 86400);
      int nd = CopyRates(EA_SYMBOL, PERIOD_D1, day0 - 1, 450, d);
      while(nd > 0 && d[nd - 1].time >= day0) nd--;
      int k = nd - 1;
      double A = (k >= 13) ? CMlGate::DayAtr(d, k) : -1;
      bool hasA = (A > 0);
      x[6] = hasA ? dist / A : 0; nan[6] = !hasA;
      x[7] = hasA ? A / c0 * 100 : 0; nan[7] = !hasA;
      double adx = (k >= 27) ? CMlGate::DayAdx(d, k) : -1; x[8] = adx; nan[8] = (adx < 0);
      for(int w = 0; w < 2; w++)
      {
         int len = (w == 0) ? 50 : 200; int f = 9 + w;
         if(!hasA || k < len - 1) { nan[f] = true; continue; }
         double s = 0; for(int j = k - len + 1; j <= k; j++) s += d[j].close;
         x[f] = side * (c0 - s / len) / A;
      }
      //--- returns: close of the last minute before ti - delta
      int secs[5] = {3600, 4 * 3600, 86400, 5 * 86400, 20 * 86400};
      for(int r = 0; r < 5; r++)
      {
         MqlRates b[];
         if(!hasA || CopyRates(EA_SYMBOL, PERIOD_M1, ti - secs[r] - 60, 1, b) < 1) { nan[11 + r] = true; continue; }
         x[11 + r] = side * (c0 - b[0].close) / A;
      }
      //--- H4 state and age at the last H4 bar that ended by ti (scalp_trend.h4_state, from the loaded history)
      MqlRates h4[]; int n4 = CopyRates(EA_SYMBOL, PERIOD_H4, ti - 4 * 3600, 800, h4);
      int st = 0, age = 0;
      if(n4 > 0)
      {
         int s = 0, prev = 0, start = 0;
         for(int q = 0; q < n4; q++)
         {
            bool up = false, dn = false, xl = false, xs = false;
            if(q >= 20) { double hh = -DBL_MAX, ll = DBL_MAX; for(int j = q - 20; j < q; j++) { hh = MathMax(hh, h4[j].high); ll = MathMin(ll, h4[j].low); } up = h4[q].close > hh; dn = h4[q].close < ll; }
            if(q >= 10) { double hh = -DBL_MAX, ll = DBL_MAX; for(int j = q - 10; j < q; j++) { hh = MathMax(hh, h4[j].high); ll = MathMin(ll, h4[j].low); } xl = h4[q].close < ll; xs = h4[q].close > hh; }
            if(s == 1 && xl) s = 0; else if(s == -1 && xs) s = 0;
            if(s == 0) s = up ? 1 : (dn ? -1 : 0);
            if(q > 0 && s != prev) start = q;
            prev = s;
         }
         st = s; age = n4 - 1 - start;
      }
      x[16] = side * st; x[17] = age;
      //--- vol ratio: std of 5-minute log returns, last 288 / last 5760 (pandas std, ddof 1)
      double cl[]; int n5 = CopyClose(EA_SYMBOL, PERIOD_M5, ti - 300, 5761, cl);
      if(n5 == 5761)
      {
         double s1 = 0, q1 = 0, s2 = 0, q2 = 0;
         for(int j = 1; j < n5; j++)
         {
            double lr = MathLog(cl[j] / cl[j - 1]); s2 += lr; q2 += lr * lr;
            if(j >= n5 - 288) { s1 += lr; q1 += lr * lr; }
         }
         double v1 = MathSqrt(MathMax((q1 - s1 * s1 / 288.0) / 287.0, 0)), v20 = MathSqrt(MathMax((q2 - s2 * s2 / 5760.0) / 5759.0, 0));
         if(v20 > 0) x[18] = v1 / v20; else nan[18] = true;
      }
      else nan[18] = true;
      //--- hours since / to the research news list (UTC -> server time)
      long noff = (long)MathRound((double)((long)TimeTradeServer() - (long)TimeGMT()) / 1800.0) * 1800;
      double since = 720.0, until = 720.0;
      for(int q = 0; q < ArraySize(MLG_NEWS_UTC); q++)
      {
         long ev = MLG_NEWS_UTC[q] + noff;
         if(ev <= (long)ti) since = MathMin(since, (double)((long)ti - ev) / 3600.0);
         else { until = MathMin(until, (double)(ev - (long)ti) / 3600.0); break; }
      }
      x[19] = since; x[20] = until;
      x[21] = PastMean(ti, i); x[22] = PastMean(ti, -1);
      return true;
   }
   //--- A517-A519 (v1.9): wild-gold skip. Donchian H1 (member 2) and pullback M15 (member 4) lost money on days when
   //    gold's daily range runs far above normal. Ratio = ATR14 of the last completed day / median of that ATR over the
   //    last 100 completed days (research/brain_findings.py vol_ratio). Not enough history = trade as v1.8.
   bool WildPass(int i)
   {
      if(inp_WildGoldCut <= 0.0) return true;
      int mc = MlMember(i); if(mc != 2 && mc != 4) return true;
      datetime day0 = iTime(EA_SYMBOL, PERIOD_D1, 0);
      MqlRates d[]; int nd = CopyRates(EA_SYMBOL, PERIOD_D1, day0 - 1, 130, d);   // completed days only, oldest first
      if(nd < 13 + 60) return true;
      double a[]; int na = 0; ArrayResize(a, nd);
      for(int k = 13; k < nd; k++) a[na++] = CMlGate::DayAtr(d, k);
      if(na < 60) return true;
      double now = a[na - 1]; int m = MathMin(100, na); double w[]; ArrayResize(w, m);
      for(int k = 0; k < m; k++) w[k] = a[na - m + k];
      ArraySort(w);
      double med = (m % 2 == 1) ? w[m / 2] : 0.5 * (w[m / 2 - 1] + w[m / 2]);
      if(med <= 0.0) return true;
      double ratio = now / med; bool ok = (ratio <= inp_WildGoldCut);
      if(!ok) Logger.Info("MIX", StringFormat("%s wild-gold skip: day ATR %.2f / 100-day median %.2f = %.2f > %.2f", m_s[i].name, now, med, ratio, inp_WildGoldCut));
      return ok;
   }
   //--- A443: true = trade allowed (gate off, not a gated member, or p >= base)
   bool MlPass(int i, int side, double dist, datetime bar)
   {
      if(!inp_MixMLGate) return true;
      int mc = MlMember(i); if(mc < 0) return true;
      datetime ti = bar + PeriodSeconds(m_s[i].tf);
      double x[]; bool nan[];
      if(!MlFeatures(i, mc, side, dist, ti, x, nan)) { Logger.Info("MIX", m_s[i].name + " ML inputs not ready: skipped"); return false; }
      double p = CMlGate::Prob(x, nan), b = CMlGate::Base(mc);
      string src = "";
      double n1, n5, nv;
      if(inp_MixMLNews && CMlGate::NewsInputs(ti - (TimeTradeServer() - TimeGMT()), side, n1, n5, nv))   // A471: the trade's UTC day
      {
         double x2[MLN_NF]; bool nan2[MLN_NF];
         for(int f = 0; f < MLG_NF; f++) { x2[f] = x[f]; nan2[f] = nan[f]; }
         x2[23] = n1; x2[24] = n5; x2[25] = nv; nan2[23] = false; nan2[24] = false; nan2[25] = false;
         p = CMlGate::ProbNews(x2, nan2); src = StringFormat(" news(%.2f %.2f %.2f)", n1, n5, nv);
      }
      else if(inp_MixMLNews) src = " news file not ready: 23 inputs";
      bool ok = (p >= b);
      Logger.Info("MIX", StringFormat("%s ML p=%.3f base=%.3f%s -> %s", m_s[i].name, p, b, src, ok ? "take" : "skip"));
      return ok || CMinTrades::Take(m_s[i].name, "ML gate");   // A596: minimum trades a day
   }
   //--- A450/A461/A463: market order with stop AND target, behind the same sizing, risk-room, order and dry-run checks
   void SendBracket(int i, datetime bar, int side, double stop_px, double tp_px, double min_dist = 1.5)
   {
      string why;
      MqlTick tk; if(!SymbolInfoTick(EA_SYMBOL, tk)) return;
      double en = (side == 1) ? tk.ask : tk.bid;
      double dist = side * (en - stop_px);
      if(dist < min_dist) return;                                              // as tested: stop under $1.50 is skipped (A468: $0.05)
      if(side * (tp_px - en) <= 0) return;                                     // target must be beyond the entry
      if(!BrainAllPass(i, side, dist)) return;                                 // A491
      if(!FcPass(i, side)) return;                                             // A562 (v2.0)
      double r_usd; double lot = Lot(i, dist, r_usd);
      if(lot <= 0 || !RoomFor(r_usd)) return;
      if(!OrderAllowed(side, lot, en, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
      string cm = StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar);
      if(Config.DryRun)
      {
         Logger.Info("MIX", StringFormat("DRY-RUN %s %s market lot=%.2f sl=%.2f tp=%.2f (not sent)", m_s[i].name, side == 1 ? "BUY" : "SELL", lot, stop_px, tp_px));
         return;
      }
      m_trade.SetExpertMagicNumber(Magic(i));
      bool ok = (side == 1) ? m_trade.Buy(lot, EA_SYMBOL, 0, NormalizeDouble(stop_px, _Digits), NormalizeDouble(tp_px, _Digits), cm)
                            : m_trade.Sell(lot, EA_SYMBOL, 0, NormalizeDouble(stop_px, _Digits), NormalizeDouble(tp_px, _Digits), cm);
      { string al = StringFormat("%s %s market lot=%.2f sl=%.2f tp=%.2f ok=%d rc=%d", m_s[i].name, side == 1 ? "BUY" : "SELL", lot, stop_px, tp_px, (int)ok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
   }
   //--- Wilder ATR(14) (pandas ewm alpha 1/14, adjust False, from the oldest bar loaded) of rates[] oldest-first, value at index k
   double WilderAtr(const MqlRates &r[], int k)
   {
      if(k < 13) return -1.0;
      double a = r[0].high - r[0].low;                                          // pandas: first true range = high - low
      for(int j = 1; j <= k; j++)
      {
         double pc = r[j - 1].close;
         double tr = MathMax(r[j].high - r[j].low, MathMax(MathAbs(r[j].high - pc), MathAbs(r[j].low - pc)));
         a += (tr - a) / 14.0;
      }
      return a;
   }
   //--- A450: research/volume_profile.py signals(), trial 596 (time at price). The H1 bar that just closed is k.
   bool VpSignal(datetime bar, int &side, double &stop, double &tp)
   {
      datetime t_close = bar + 3600;
      if(t_close < m_vp_next) return false;
      MqlRates h[]; ArraySetAsSeries(h, false);
      int nh = CopyRates(EA_SYMBOL, PERIOD_H1, bar, 25, h);
      if(nh < 25 || h[nh - 1].time != bar) return false;
      int k = nh - 1;
      double hi = -DBL_MAX, lo = DBL_MAX;
      for(int j = k - 24; j < k; j++) { hi = MathMax(hi, h[j].high); lo = MathMin(lo, h[j].low); }
      //--- D1 ATR(14) of completed days before bar k's day
      MqlRates d[]; ArraySetAsSeries(d, false);
      datetime day0 = bar - (bar % 86400);
      int nd = CopyRates(EA_SYMBOL, PERIOD_D1, day0 - 1, 400, d);              // days strictly before bar k's day
      if(nd < 15) return false;
      while(nd > 0 && d[nd - 1].time >= day0) nd--;
      double atr = WilderAtr(d, nd - 1);
      if(atr <= 0 || hi - lo > 1.0 * atr) return false;
      double c = h[k].close;
      side = (c > hi) ? 1 : (c < lo) ? -1 : 0;
      if(side == 0) return false;
      //--- time-at-price profile of the box's M1 closes, $0.50 bins
      MqlRates m[]; ArraySetAsSeries(m, false);
      int nm = CopyRates(EA_SYMBOL, PERIOD_M1, h[k - 24].time, bar - 1, m);
      if(nm < 60) return false;
      long b0 = LONG_MAX, b1 = LONG_MIN;
      for(int j = 0; j < nm; j++) { long bb = (long)MathFloor(m[j].close / 0.5); b0 = MathMin(b0, bb); b1 = MathMax(b1, bb); }
      int nb = (int)(b1 - b0 + 1); if(nb <= 0 || nb > 100000) return false;
      int cnt[]; ArrayResize(cnt, nb); ArrayInitialize(cnt, 0);
      for(int j = 0; j < nm; j++) cnt[(int)((long)MathFloor(m[j].close / 0.5) - b0)]++;
      int best = 0; for(int j = 1; j < nb; j++) if(cnt[j] > cnt[best]) best = j;
      double poc = ((double)(b0 + best) + 0.5) * 0.5, rg = hi - lo;
      if(!(lo + rg / 3.0 <= poc && poc < lo + 2.0 * rg / 3.0) || MathAbs(c - poc) < 1.5) return false;
      m_vp_next = t_close + 24 * 3600;                                          // as tested: cooldown starts at the signal, traded or not
      stop = poc; tp = c + side * rg;
      return true;
   }

   //--- A468: research/friend_smc.py signals(): the friend's M15 state machine replayed over the last 400 bars; q = the bar that just closed
   bool SmcSignal(datetime bar, int &side, double &stop)
   {
      MqlRates f[]; ArraySetAsSeries(f, false);
      int n = CopyRates(EA_SYMBOL, PERIOD_M15, bar, 400, f);
      if(n < 120 || f[n - 1].time != bar) return false;
      double e9 = f[0].close, e21 = f[0].close;
      bool hasH = false, hasL = false, armL = false, armS = false, fvgL = false, fvgS = false, chL = false, chS = false;
      double swH = 0, swL = 0, sweepLo = 0, sweepHi = 0, tgtH = 0, tgtL = 0, runLo = 0, runHi = 0; int ageL = 0, ageS = 0;
      for(int i = 1; i < n; i++)
      {
         e9 += (f[i].close - e9) * 2.0 / 10.0; e21 += (f[i].close - e21) * 2.0 / 22.0;
         if(i < 6) continue;
         int cc = i - 2; bool isH = true, isL = true;                      // 2-bar fractal confirmed on bar i
         for(int j = i - 4; j <= i; j++)
         {
            if(j == cc) continue;
            if(f[j].high >= f[cc].high) isH = false;
            if(f[j].low  <= f[cc].low)  isL = false;
         }
         if(isH) { swH = f[cc].high; hasH = true; }
         if(isL) { swL = f[cc].low;  hasL = true; }
         bool bullF = f[i].low > f[i - 2].high, bearF = f[i].high < f[i - 2].low;
         if(!armL && hasL && f[i].low < swL && f[i].close > swL && hasH)
         { armL = true; sweepLo = f[i].low; tgtH = swH; runLo = f[i].low; fvgL = false; ageL = 0; }
         else if(armL)
         {
            ageL++; runLo = MathMin(runLo, f[i].low); if(bullF) fvgL = true;
            if(f[i].low < sweepLo || ageL > 12) armL = false;
         }
         if(!armS && hasH && f[i].high > swH && f[i].close < swH && hasL)
         { armS = true; sweepHi = f[i].high; tgtL = swL; runHi = f[i].high; fvgS = false; ageS = 0; }
         else if(armS)
         {
            ageS++; runHi = MathMax(runHi, f[i].high); if(bearF) fvgS = true;
            if(f[i].high > sweepHi || ageS > 12) armS = false;
         }
         chL = armL && f[i].close > tgtH; chS = armS && f[i].close < tgtL;
         if(i < n - 1) { if(chL) armL = false; if(chS) armS = false; }   // CHoCH is one shot
      }
      if(!chL && !chS) return false;
      double a = 0;                                                        // ATR(14), simple mean of the true range
      for(int j = n - 14; j < n; j++) a += MathMax(f[j].high - f[j].low, MathMax(MathAbs(f[j].high - f[j - 1].close), MathAbs(f[j].low - f[j - 1].close)));
      a /= 14.0; if(a <= 0) return false;
      datetime b0 = bar + 900, h0 = b0 - (b0 % 3600);
      MqlRates h[]; ArraySetAsSeries(h, false);
      int nh = CopyRates(EA_SYMBOL, PERIOD_H1, h0 - 1, 300, h);            // H1 bars that closed before bar 0's hour
      while(nh > 0 && h[nh - 1].time >= h0) nh--;
      if(nh < 60) return false;
      double H9 = h[0].close, H21 = h[0].close;
      for(int j = 1; j < nh; j++) { H9 += (h[j].close - H9) * 2.0 / 10.0; H21 += (h[j].close - H21) * 2.0 / 22.0; }
      bool h1Bull = (H9 > H21);
      long off = (long)MathRound((double)((long)TimeTradeServer() - (long)TimeGMT()) / 1800.0) * 1800;
      int uh = (int)((((long)b0 - off) % 86400) / 3600);
      if(uh < 13 || uh >= 19) return false;                                // 13:00-19:00 UTC
      if(chL && e9 > e21 && h1Bull && fvgL)  { side = 1;  stop = runLo - 0.10 * a; return true; }
      if(chS && e9 < e21 && !h1Bull && fvgS) { side = -1; stop = runHi + 0.10 * a; return true; }
      return false;
   }
   //--- A491: session VWAP of the typical price and +/- 2 standard deviations (equal weight per M1 bar) from the
   //--- server day's first minute through the M1 bar starting at `last` (research/vwap_wave.py bands)
   bool VwapBands(datetime day, datetime last, double &vw, double &up, double &dn)
   {
      MqlRates m[]; ArraySetAsSeries(m, false);
      int nm = CopyRates(EA_SYMBOL, PERIOD_M1, day, last, m);
      if(nm < 1) return false;
      double s1 = 0, s2 = 0;
      for(int j = 0; j < nm; j++) { double tp = (m[j].high + m[j].low + m[j].close) / 3.0; s1 += tp; s2 += tp * tp; }
      vw = s1 / nm; double sd = MathSqrt(MathMax(s2 / nm - vw * vw, 0.0));
      up = vw + 2.0 * sd; dn = vw - 2.0 * sd;
      return true;
   }
   //--- A491: research/vwap_breakout_fail.py, trial 603. q = the M5 bar that just closed, k = the one before it.
   bool VwfSignal(datetime bar, int &side, double &stop, double &tp)
   {
      if(bar <= m_vwf_last) return false;
      m_vwf_last = bar;
      MqlRates f[]; ArraySetAsSeries(f, false);
      int n = CopyRates(EA_SYMBOL, PERIOD_M5, bar, 2, f);
      if(n < 2 || f[1].time != bar) return false;
      datetime day = bar - (bar % 86400);
      if(f[0].time < day) return false;                                        // both bars on the same server day
      double mins = (double)(bar + 300 - day) / 60.0;
      if(mins < 60 || mins > 22 * 60) return false;                            // WARM .. LAST
      double vk, uk, dk, vq, uq, dq;
      if(!VwapBands(day, f[0].time + 240, vk, uk, dk) || !VwapBands(day, f[1].time + 240, vq, uq, dq)) return false;
      int s = (f[0].close > uk && f[1].close < uq) ? -1 : (f[0].close < dk && f[1].close > dq) ? 1 : 0;
      if(s == 0) return false;
      if(day != m_vwf_day) { m_vwf_day = day; m_vwf_n = 0; }
      if(m_vwf_n >= 3) return false;                                           // MAX_DAY
      if(TimeCurrent() >= day + 23 * 3600 + 45 * 60) return false;             // entry before the 23:45 day cut
      if((s == -1 && vq >= f[1].close) || (s == 1 && vq <= f[1].close)) return false;
      m_vwf_n++;                                                               // research counts every signal, traded or not
      side = s; tp = vq;
      stop = (s == -1) ? MathMax(f[0].high, f[1].high) + 0.10 : MathMin(f[0].low, f[1].low) - 0.10;
      return true;
   }
   //--- A461: research/exhaustion_mean.py, trial 605. q = the M5 bar that just closed.
   bool EmtSignal(datetime bar, int &side, double &stop, double &tp)
   {
      MqlRates f[]; ArraySetAsSeries(f, false);
      int n = CopyRates(EA_SYMBOL, PERIOD_M5, bar, 400, f);
      if(n < 40 || f[n - 1].time != bar) return false;
      int q = n - 1;
      //--- ATR(14) and EMA(9) series (pandas ewm, adjust False, from the first loaded bar)
      double atr[], ema[]; ArrayResize(atr, n); ArrayResize(ema, n);
      double a = f[0].high - f[0].low; ema[0] = f[0].close; atr[0] = -1;
      for(int j = 1; j < n; j++)
      {
         double pc = f[j - 1].close;
         double tr = MathMax(f[j].high - f[j].low, MathMax(MathAbs(f[j].high - pc), MathAbs(f[j].low - pc)));
         a += (tr - a) / 14.0; atr[j] = (j >= 13) ? a : -1;
         ema[j] = ema[j - 1] + (f[j].close - ema[j - 1]) * 2.0 / 10.0;
      }
      datetime day = bar - (bar % 86400);
      for(int k = MathMax(q - 3, 13); k < q; k++)
      {
         if(f[k].time <= m_emt_busy || f[k].time < day) continue;
         int s = EmtSetup(f, atr, k);
         if(s == 0) continue;
         bool earlier = false;                                                  // research: the FIRST close beyond within 3 bars decides
         for(int j = k + 1; j < q; j++) if((s == -1 && f[j].close < f[k].low) || (s == 1 && f[j].close > f[k].high)) { earlier = true; break; }
         if(earlier) continue;
         if(!((s == -1 && f[q].close < f[k].low) || (s == 1 && f[q].close > f[k].high))) continue;
         if(!((s == -1 && ema[q] < f[q].close) || (s == 1 && ema[q] > f[q].close))) continue;
         side = s; stop = (s == -1) ? f[k].high + 0.10 : f[k].low - 0.10; tp = ema[q];
         m_emt_busy = f[q].time;
         return true;
      }
      return false;
   }
   int EmtSetup(const MqlRates &f[], const double &atr[], int k)
   {
      if(atr[k] <= 0) return 0;
      datetime day = f[k].time - (f[k].time % 86400);
      double mins = (double)(f[k].time + 300 - day) / 60.0;
      if(mins < 60 || mins > 22 * 60) return 0;
      //--- session VWAP (time-weighted typical price of the day's M1 bars) up to the end of bar k
      MqlRates m[]; ArraySetAsSeries(m, false);
      int nm = CopyRates(EA_SYMBOL, PERIOD_M1, day, f[k].time + 240, m);
      if(nm < 1) return 0;
      double sw = 0; for(int j = 0; j < nm; j++) sw += (m[j].high + m[j].low + m[j].close) / 3.0;
      double vw = sw / nm;
      int ups = 0, dns = 0;
      for(int j = k - 7; j <= k; j++) { if(f[j].close > f[j - 1].close) ups++; if(f[j].close < f[j - 1].close) dns++; }
      double hh = -DBL_MAX, ll = DBL_MAX;
      for(int j = k - 11; j <= k; j++) { hh = MathMax(hh, f[j].high); ll = MathMin(ll, f[j].low); }
      double rg = MathMax(f[k].high - f[k].low, 1e-9);
      double upw = f[k].high - MathMax(f[k].open, f[k].close), low_w = MathMin(f[k].open, f[k].close) - f[k].low;
      if(ups >= 6 && f[k].close >= vw + 2.0 * atr[k] && f[k].high >= hh && upw >= 0.5 * rg) return -1;
      if(dns >= 6 && f[k].close <= vw - 2.0 * atr[k] && f[k].low <= ll && low_w >= 0.5 * rg) return 1;
      return 0;
   }
   //--- A463: research/ob_strength.py strong tier. Called on each closed M1 bar: does it make the FIRST touch of a live strong zone?
   bool ObSignal(datetime bar, int &side, double &stop, double &tp_r)
   {
      MqlRates h[]; ArraySetAsSeries(h, false);
      int n = CopyRates(EA_SYMBOL, PERIOD_H1, bar, 400, h);
      if(n < 70) return false;
      int jb = -1; for(int j = n - 1; j >= 0; j--) if(h[j].time <= bar) { jb = j; break; }   // H1 bar holding this minute
      if(jb < 0) return false;
      double atr[]; ArrayResize(atr, n); double a = 0; atr[0] = -1;                // research/ob_strength.py: the first true range is NaN, so the ATR starts at bar 1
      for(int j = 1; j < n; j++)
      {
         double pc = h[j - 1].close;
         double tr = MathMax(h[j].high - h[j].low, MathMax(MathAbs(h[j].high - pc), MathAbs(h[j].low - pc)));
         a = (j == 1) ? tr : a + (tr - a) / 14.0; atr[j] = (j >= 14) ? a : -1;
      }
      for(int k = MathMax(jb - 51, 14); k <= jb - 4; k++)
      {
         for(int s = 1; s >= -1; s -= 2)
         {
            if(!ObStrong(h, atr, k, s)) continue;
            double edge = (s == 1) ? h[k].high : h[k].low, far = (s == 1) ? h[k].low : h[k].high;
            bool dead = false;
            for(int j = k + 4; j < jb; j++) if((s == 1 && h[j].close < far) || (s == -1 && h[j].close > far)) { dead = true; break; }
            if(dead) continue;
            double now_x = (s == 1) ? iLow(EA_SYMBOL, PERIOD_M1, 1) : iHigh(EA_SYMBOL, PERIOD_M1, 1);
            if(!((s == 1 && now_x <= edge) || (s == -1 && now_x >= edge))) continue;
            //--- first touch: no earlier minute since the zone's window opened (bar k+4) touched the edge
            MqlRates m[]; ArraySetAsSeries(m, false);
            int nm = CopyRates(EA_SYMBOL, PERIOD_M1, h[k + 4].time, bar - 60, m);
            bool before = false;
            for(int j = 0; j < nm; j++) if((s == 1 && m[j].low <= edge) || (s == -1 && m[j].high >= edge)) { before = true; break; }
            if(before) continue;
            side = s; stop = far - s * 0.10; tp_r = 2.0;
            return true;
         }
      }
      return false;
   }
   bool ObStrong(const MqlRates &h[], const double &atr[], int k, int s)
   {
      if(atr[k] <= 0) return false;
      double mv; bool allc = true;
      if(s == 1)
      {
         if(!(h[k].close < h[k].open && h[k + 1].close > h[k + 1].open && h[k + 1].close > h[k].high)) return false;
         double mx = MathMax(h[k + 1].close, MathMax(h[k + 2].close, h[k + 3].close)); mv = mx - h[k].high;
         for(int j = k + 1; j <= k + 3; j++) if(!(h[j].close > h[j].open)) allc = false;
      }
      else
      {
         if(!(h[k].close > h[k].open && h[k + 1].close < h[k + 1].open && h[k + 1].close < h[k].low)) return false;
         double mn = MathMin(h[k + 1].close, MathMin(h[k + 2].close, h[k + 3].close)); mv = h[k].low - mn;
         for(int j = k + 1; j <= k + 3; j++) if(!(h[j].close < h[j].open)) allc = false;
      }
      return (mv >= 2.0 * atr[k] && allc);
   }
   bool Ema9Signal(const MixBars &b, int &side, double &stop)
   {
      MixLv lv[];
      int m = Levels(b, lv);
      double ap[]; int ar[]; bool af[];
      int na = 0, j = 0;
      int last = b.n - 1;
      // levels sorted by known (python sorts); Levels() emits by pair index, so sort
      for(int x = 1; x < m; x++)
      {
         MixLv key = lv[x]; int y = x - 1;
         while(y >= 0 && lv[y].known > key.known) { lv[y + 1] = lv[y]; y--; }
         lv[y + 1] = key;
      }
      for(int t = 15; t <= last; t++)
      {
         while(j < m && lv[j].known < t)
         {
            ArrayResize(ap, na + 1); ArrayResize(ar, na + 1); ArrayResize(af, na + 1);
            ap[na] = lv[j].price; ar[na] = (lv[j].kind == 1) ? 1 : -1; af[na] = true; na++; j++;
         }
         if(b.a[t] < 0) continue;
         bool got = false; int s = 0; double st = 0;
         for(int q = 0; q < na; q++)
         {
            double p = ap[q];
            if(ar[q] == -1)
            {
               if(b.c[t] > p) { ar[q] = 1; af[q] = true; continue; }
               if(b.h[t] >= p)
               {
                  if(af[q] && !got && b.c[t] < b.e[t] && b.e[t] < b.e[t - 1])
                  { got = true; s = -1; st = MathMax(b.h[t], p) + 0.25 * b.a[t]; }
                  af[q] = false;
               }
            }
            else
            {
               if(b.c[t] < p) { ar[q] = -1; af[q] = true; continue; }
               if(b.l[t] <= p)
               {
                  if(af[q] && !got && b.c[t] > b.e[t] && b.e[t] > b.e[t - 1])
                  { got = true; s = 1; st = MathMin(b.l[t], p) - 0.25 * b.a[t]; }
                  af[q] = false;
               }
            }
         }
         if(na > 400)                                         // python keeps the newest 400
         {
            int drop = na - 400;
            for(int q = 0; q < 400; q++) { ap[q] = ap[q + drop]; ar[q] = ar[q + drop]; af[q] = af[q + drop]; }
            na = 400;
            ArrayResize(ap, na); ArrayResize(ar, na); ArrayResize(af, na);
         }
         if(t == last && got) { side = s; stop = st; return true; }
      }
      return false;
   }
   //--- open positions / pendings of strategy i
   //--- A438: is any lower-timeframe trend trade open (Donchian H1/M30, pullback M15/M5)?
   bool LowerBusy()
   {
      for(int q = 0; q < MIX_N; q++)
      {
         bool low = (m_s[q].kind == MIX_DONCH && m_s[q].tf != PERIOD_H4) || m_s[q].kind == MIX_PULL || m_s[q].kind == MIX_EMT || m_s[q].kind == MIX_SMC || m_s[q].kind == MIX_VWF;   // A461/A468/A491: EMT, the friend's entry and VWAP fail are lower-timeframe members
         if(low && Positions(q) > 0) return true;
      }
      return false;
   }
   //--- A497: how many trades of setup i may be open at once (only the four lower trend setups may stack)
   int MaxPerSetup(int i)
   {
      bool stack = (m_s[i].kind == MIX_DONCH && (m_s[i].tf == PERIOD_H1 || m_s[i].tf == PERIOD_M30)) ||
                   (m_s[i].kind == MIX_PULL  && (m_s[i].tf == PERIOD_M15 || m_s[i].tf == PERIOD_M5));
      return stack ? MathMax(1, MathMin(5, inp_MixMaxPerSetup)) : 1;
   }
   int Positions(int i)
   {
      int k = 0;
      for(int p = PositionsTotal() - 1; p >= 0; p--)
      {
         ulong tk = PositionGetTicket(p);
         if(tk && PositionGetString(POSITION_SYMBOL) == EA_SYMBOL && PositionGetInteger(POSITION_MAGIC) == Magic(i)) k++;
      }
      return k;
   }
   int Pendings(int i)
   {
      int k = 0;
      for(int p = OrdersTotal() - 1; p >= 0; p--)
      {
         ulong tk = OrderGetTicket(p);
         if(tk && OrderGetString(ORDER_SYMBOL) == EA_SYMBOL && OrderGetInteger(ORDER_MAGIC) == Magic(i)) k++;
      }
      return k;
   }
   double ValuePerPriceLot() const
   {
      double tv = SymbolInfoDouble(EA_SYMBOL, SYMBOL_TRADE_TICK_VALUE);
      double ts = SymbolInfoDouble(EA_SYMBOL, SYMBOL_TRADE_TICK_SIZE);
      return (ts > 0) ? tv / ts : 0.0;
   }
   //--- risk $ of all open mix positions + pendings
   double OpenRisk()
   {
      double vpp = ValuePerPriceLot(), risk = 0.0;
      for(int p = PositionsTotal() - 1; p >= 0; p--)
      {
         ulong tk = PositionGetTicket(p);
         if(!tk || PositionGetString(POSITION_SYMBOL) != EA_SYMBOL) continue;
         long mg = PositionGetInteger(POSITION_MAGIC);
         if(!inp_MixCapAll && (mg < Config.MagicNumber + MIX_MAGIC_OFFSET || mg >= Config.MagicNumber + MIX_MAGIC_OFFSET + MIX_N)) continue;   // A601
         double sl = PositionGetDouble(POSITION_SL), op = PositionGetDouble(POSITION_PRICE_OPEN);
         if(sl <= 0)                                                         // A336 (#24): no SL = big risk
         {
            risk += AccountInfoDouble(ACCOUNT_EQUITY) * 0.01;
            Logger.Warn("MIX", StringFormat("open mix position %I64u has NO stop - counted as 1%% equity risk", tk));
            continue;
         }
         bool lng = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY);
         double d = lng ? op - sl : sl - op;
         if(d > 0) risk += d * PositionGetDouble(POSITION_VOLUME) * vpp;    // stop past entry = no risk left
      }
      for(int p = OrdersTotal() - 1; p >= 0; p--)
      {
         ulong tk = OrderGetTicket(p);
         if(!tk || OrderGetString(ORDER_SYMBOL) != EA_SYMBOL) continue;
         long mg = OrderGetInteger(ORDER_MAGIC);
         if(!inp_MixCapAll && (mg < Config.MagicNumber + MIX_MAGIC_OFFSET || mg >= Config.MagicNumber + MIX_MAGIC_OFFSET + MIX_N)) continue;   // A601
         double osl = OrderGetDouble(ORDER_SL);
         if(osl <= 0) { risk += AccountInfoDouble(ACCOUNT_EQUITY) * 0.01; continue; }   // A336 (#24)
         risk += MathAbs(OrderGetDouble(ORDER_PRICE_OPEN) - osl) * OrderGetDouble(ORDER_VOLUME_CURRENT) * vpp;
      }
      return risk;
   }
   //--- lot for a stop distance; min lot used only if real risk stays <= 1.5x target, else 0 (skip)
   //    A336 (#3/#4): spread added to the stop distance, minimum stop distance, hard lot cap
   // A421 cushion sizing (CPPI): 1.0 at or above the start size, 0 at the firm's loss limit, straight line between.
   double CushionMult()
   {
      if(!inp_MixCushionSizing) return 1.0;
      double room = inp_AccountSize * inp_FirmMaxLossPct / 100.0;
      if(room <= 0) return 1.0;
      double left = AccountInfoDouble(ACCOUNT_EQUITY) - (inp_AccountSize - room);
      return MathMax(0.0, MathMin(1.0, left / room));
   }
   double Lot(int i, double dist, double &risk_usd)
   {
      double eq = AccountInfoDouble(ACCOUNT_EQUITY);
      double mult = !inp_MixStreakSizing ? 1.0 : ((m_s[i].last_r > 0.05) ? 1.5 : ((m_s[i].last_r < -0.05) ? 0.75 : 1.0));
      risk_usd = eq * inp_MixRiskPct / 100.0 * m_s[i].weight * mult * StageRiskMult() * CushionMult();  // A335 A421
      risk_usd *= m_fcMult; m_fcMult = 1.0; risk_usd *= CSizeBrain::Mult(m_s[i].name, m_szSide, dist); m_szSide = 0;
      if(risk_usd <= 0 || CMinTrades::AtMax(m_s[i].name)) return 0.0;   // A596 max/day
      double target = risk_usd * CFinalBrain::KeepMin();  // A593
      double vpp = ValuePerPriceLot();
      if(dist <= 0 || vpp <= 0) return 0.0;
      MqlTick tk;
      if(!SymbolInfoTick(EA_SYMBOL, tk)) return 0.0;
      double spread = MathMax(0.0, tk.ask - tk.bid);
      double min_dist = MathMax(inp_MinStopUsd, 3.0 * spread);
      if(dist < min_dist)
      {
         Logger.Info("MIX", StringFormat("%s skipped: stop %.2f < min %.2f", m_s[i].name, dist, min_dist));
         return 0.0;
      }
      double eff = dist + spread;
      double step = SymbolInfoDouble(EA_SYMBOL, SYMBOL_VOLUME_STEP);
      double vmin = SymbolInfoDouble(EA_SYMBOL, SYMBOL_VOLUME_MIN);
      double vmax = SymbolInfoDouble(EA_SYMBOL, SYMBOL_VOLUME_MAX);
      if(step <= 0) step = 0.01;
      double lot = MathFloor(risk_usd / (eff * vpp) / step + 1e-9) * step;
      if(lot < vmin)
      {
         if(vmin * eff * vpp <= MathMax(1.0, MathMin(3.0, inp_MixMinLotRiskX)) * target) lot = vmin;   // A499: was 1.5 fixed
         else
         {
            //--- A481: say why, so a quiet demo is not mistaken for a dead bot (11 Dec: 10 ML "take" setups, 0 orders, no reason logged)
            Logger.Info("MIX", StringFormat("%s skipped: min lot %.2f risks %.2f > %.1f x budget %.2f (stop %.2f)",
                        m_s[i].name, vmin, vmin * eff * vpp, MathMax(1.0, MathMin(3.0, inp_MixMinLotRiskX)), target, dist));
            return 0.0;
         }
      }
      lot = MathMin(lot, inp_MixMaxLot);
      if(vmax > 0) lot = MathMin(lot, vmax);
      lot = MathFloor(lot / step + 1e-9) * step;
      if(lot < vmin) return 0.0;                                   // cap below the broker minimum
      risk_usd = lot * eff * vpp;
      return NormalizeDouble(lot, 2);
   }
   //--- A336 (#25): retry a failed delete/close of the same ticket at most every 10 s
   bool Throttled(ulong tk)
   {
      for(int k = 0; k < 32; k++)
         if(m_thr_tk[k] == tk) return (TimeCurrent() - m_thr_t[k] < 10);
      return false;
   }
   void MarkTry(ulong tk)
   {
      for(int k = 0; k < 32; k++)
         if(m_thr_tk[k] == tk) { m_thr_t[k] = TimeCurrent(); return; }
      m_thr_tk[m_thr_i] = tk; m_thr_t[m_thr_i] = TimeCurrent();
      m_thr_i = (m_thr_i + 1) % 32;
   }
   //--- A336 (#7): a pending of strategy i placed for this bar already exists (bar time in comment)
   bool PendingForBar(int i, datetime bar)
   {
      string tag = "|" + IntegerToString((long)bar);
      for(int p = OrdersTotal() - 1; p >= 0; p--)
      {
         ulong tk = OrderGetTicket(p);
         if(!tk || OrderGetString(ORDER_SYMBOL) != EA_SYMBOL || OrderGetInteger(ORDER_MAGIC) != Magic(i)) continue;
         if(StringFind(OrderGetString(ORDER_COMMENT), tag) >= 0) return true;
      }
      return false;
   }
   //--- A336 (#5/#6/#16): the mix passes the same guards as the main entry. Cached 1 s.
   //    Rollover, session hard rules (weekend / Monday grace / Friday cutoff), spread,
   //    circuit breaker, news guard (post-news buffer), cooldown, daily limits, calendar
   //    blackout (fail closed), spike/spread calm, weekend cut, account-size check.
   bool GateOk(string &why)
   {
      if(m_gate_time == TimeCurrent()) { why = m_gate_why; return m_gate_ok; }
      m_gate_time = TimeCurrent();
      bool ok = true;
      bool hard = false;
      why = "";
      GuardContext c;
      PopulateGuardContext(c, Config.MagicNumber, PriceUtils.PipSize());
      GuardEvalResult r;
      if(ok) { r = GuardRollover.Evaluate(c);   if(r.status != GUARD_PASS) { ok = false; why = "rollover"; } }
      if(ok && GuardSession.IsHardClosed(c))   { ok = false; why = "session_closed"; hard = true; }
      if(ok) { r = SpreadGuard.Evaluate(c);     if(r.status != GUARD_PASS) { ok = false; why = "spread"; } }
      if(ok) { r = GuardCircuitBrk.Evaluate(c); if(r.status != GUARD_PASS) { ok = false; why = "circuit_breaker"; hard = true; } }
      if(ok) { r = GuardNews.Evaluate(c);       if(r.status != GUARD_PASS) { ok = false; why = "news_guard"; } }
      //--- A347: no cooldown / 3-loss pause for the mix (never in its backtests; they cut tested trades)
      string w2;
      if(ok && NewEntryBlocked(w2))            { ok = false; why = w2; hard = true; }
      if(ok && NewsBlackout(w2))               { ok = false; why = w2; }
      if(ok && !MarketCalm(w2))                { ok = false; why = "not_calm:" + w2; }
      m_gate_ok = ok; m_gate_why = why; m_gate_hard = hard;
      return ok;
   }
   bool RoomFor(double risk_usd)
   {
      double cap = AccountInfoDouble(ACCOUNT_EQUITY) * inp_MixMaxOpenRiskPct / 100.0;
      double open = OpenRisk();
      if(open + risk_usd > cap) return false;
      //--- A480: if every open stop, every pending and this new stop are hit (x inp_EntryRoomSlipMult for slippage),
      //    the balance must stay above (a) the firm's daily line, kept 10% inside it (E8: day start balance - $250
      //    on $10K, breached on balance OR equity), and (b) the EA's equity floor (E8: 8% static loss, EA floor 7%).
      double at_stops = AccountInfoDouble(ACCOUNT_BALANCE) - (open + risk_usd) * MathMax(1.0, inp_EntryRoomSlipMult);
      double sb = DailyStats.GetStartBalance();
      if(inp_FirmDailyLossPct > 0.0 && sb > 0.0 &&
         at_stops < sb - 0.9 * inp_FirmDailyLossPct / 100.0 * inp_AccountSize)
      {
         Logger.Info("MIX", StringFormat("skip: day room (balance %.2f, open risk %.2f, new %.2f, day start %.2f)",
                     AccountInfoDouble(ACCOUNT_BALANCE), open, risk_usd, sb));
         return false;
      }
      if(at_stops < FloorNow())
      {
         Logger.Info("MIX", StringFormat("skip: floor room (at all stops %.2f < floor %.2f)", at_stops, FloorNow()));
         return false;
      }
      return true;
   }
   //--- A335: no new entries while the spread is too wide or right after a spike bar
   bool MarketCalm(string &why)
   {
      why = "";
      MqlTick tk;
      if(!SymbolInfoTick(EA_SYMBOL, tk)) { why = "no_tick"; return false; }
      double spread = tk.ask - tk.bid;
      if(spread > Config.SpreadHardCap * PriceUtils.PipSize()) { why = StringFormat("spread %.2f", spread); return false; }
      double a[1];
      if(m_atr15 != INVALID_HANDLE && CopyBuffer(m_atr15, 0, 2, 1, a) == 1 && a[0] > 0)
      {
         double rng = iHigh(EA_SYMBOL, PERIOD_M15, 1) - iLow(EA_SYMBOL, PERIOD_M15, 1);
         if(rng > inp_MixSpikeAtr * a[0]) { why = StringFormat("spike bar %.2f > %.1fxATR", rng, inp_MixSpikeAtr); return false; }
      }
      else { why = "atr_unavailable"; return false; }          // A336 (#16): fail closed
      return true;
   }
   //--- A336 (#26): a limit order rejected for its filling mode is retried once with RETURN
   bool SendLimit(bool buy, double lot, double en, double sl, double tp, string cm)
   {
      bool ok = buy
         ? m_trade.BuyLimit(lot, NormalizeDouble(en, _Digits), EA_SYMBOL, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), ORDER_TIME_GTC, 0, cm)
         : m_trade.SellLimit(lot, NormalizeDouble(en, _Digits), EA_SYMBOL, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), ORDER_TIME_GTC, 0, cm);
      if(!ok && m_trade.ResultRetcode() == TRADE_RETCODE_INVALID_FILL)
      {
         m_trade.SetTypeFilling(ORDER_FILLING_RETURN);
         ok = buy
            ? m_trade.BuyLimit(lot, NormalizeDouble(en, _Digits), EA_SYMBOL, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), ORDER_TIME_GTC, 0, cm)
            : m_trade.SellLimit(lot, NormalizeDouble(en, _Digits), EA_SYMBOL, NormalizeDouble(sl, _Digits), NormalizeDouble(tp, _Digits), ORDER_TIME_GTC, 0, cm);
         m_trade.SetTypeFillingBySymbol(EA_SYMBOL);
      }
      return ok;
   }
   //--- A394: the brain's 15 inputs for the setup found on the last closed bar, then its score (0..1).
   //    Mirrors research/brain_mt5.py inputs() line by line; -1 = not enough bars (the setup is then skipped).
   double BrainScoreOf(const MixBars &b, int i, datetime bar, double top, double stop)
   {
      int k = b.n - 1;
      if(k < 100) return -1.0;
      double tr14 = 0.0, tr100 = 0.0;
      for(int j = k - 99; j <= k; j++)
      {
         double hl = b.h[j] - b.l[j];
         double t  = MathMax(hl, MathMax(MathAbs(b.h[j] - b.c[j - 1]), MathAbs(b.l[j] - b.c[j - 1])));
         tr100 += t;
         if(j >= k - 13) tr14 += t;
      }
      double a = tr14 / 14.0, a100 = tr100 / 100.0;
      if(a <= 0.0 || top <= 0.0) return -1.0;
      double e50 = b.c[0];
      for(int j = 1; j <= k; j++) e50 = (2.0 / 51.0) * b.c[j] + (1.0 - 2.0 / 51.0) * e50;
      double lo50 = b.l[k], hi50 = b.h[k];
      for(int j = k - 49; j <= k; j++) { lo50 = MathMin(lo50, b.l[j]); hi50 = MathMax(hi50, b.h[j]); }
      double rng = b.h[k] - b.l[k];
      MqlDateTime dt;
      TimeToStruct(bar + PeriodSeconds(m_s[i].tf), dt);        // the bar's close = when the setup is decided
      double x[BRAIN_INPUTS];
      x[0]  = PeriodSeconds(m_s[i].tf) / 60.0;                 // tf_min
      x[1]  = (m_s[i].kind == MIX_FRESH) ? 0.0 : 1.0;          // setup
      x[2]  = (m_s[i].side == -1) ? -1.0 : 1.0;                // side
      x[3]  = (double)dt.hour;                                 // hour (server)
      x[4]  = (double)((dt.day_of_week + 6) % 7);              // dow, Monday = 0 as in python
      x[5]  = (top - stop) / a;                                // stop_atr
      x[6]  = (b.c[k] - top) / a;                              // pull
      x[7]  = (rng > 0.0) ? MathAbs(b.c[k] - b.o[k]) / rng : 0.0;   // body
      x[8]  = rng / a;                                         // range
      x[9]  = (b.c[k] - b.c[k - 10]) / a;                      // run10
      x[10] = (hi50 > lo50) ? (b.c[k] - lo50) / (hi50 - lo50) : 0.5;   // pos50
      x[11] = (a100 > 0.0) ? a / a100 : 1.0;                   // comp
      x[12] = (b.c[k] - e50) / a;                              // ema50
      x[13] = (b.e[k] - b.e[k - 3]) / a;                       // slope
      x[14] = (top - stop) / top;                              // stop_pct
      return BrainScore(x);
   }
   //--- A600: grid M15. Each new M15 bar with no grid order waiting: buy limits k gaps below and sell limits k gaps above the
   //    price (k = 1..inp_GridLevels), gap = inp_GridStepAtr x ATR(14, M15), lot from Lot() (A602, Sir: dynamic). Every order carries its stop
   //    (inp_GridStopSteps gaps) and target (inp_GridTpSteps gaps) at the broker; his steps (CProfitLock) and the no-loss-close
   //    rule apply as to every mix trade; each order passes the daily maximum, the 2% open-risk cap (RoomFor) and OrderAllowed.
   //    No averaging down: at most inp_GridMaxOpen grid trades open, and never a second order within half a gap of an open one.
   void ActGrid(int i, datetime bar)
   {
      if(Pendings(i) > 0 || Positions(i) >= MathMax(1, MathMin(5, inp_GridMaxOpen))) return;
      string why; if(!GateOk(why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
      double a[1]; MqlTick tk;
      if(m_atr15 == INVALID_HANDLE || CopyBuffer(m_atr15, 0, 1, 1, a) != 1 || a[0] <= 0 || !SymbolInfoTick(EA_SYMBOL, tk)) return;
      double gap = MathMax(0.5, MathMin(3.0, inp_GridStepAtr)) * a[0], vpp = ValuePerPriceLot(), spread = MathMax(0.0, tk.ask - tk.bid);
      double dist = MathMax(0.5, inp_GridStopSteps) * gap, tpd = MathMax(0.25, inp_GridTpSteps) * gap, lot = MathMax(0.01, inp_GridLot), mid = (tk.ask + tk.bid) / 2.0;
      if(dist < MathMax(inp_MinStopUsd, 3.0 * spread)) { Logger.Info("MIX", StringFormat("%s skipped: stop %.2f < min", m_s[i].name, dist)); return; }
      for(int k = 1; k <= MathMax(1, MathMin(5, inp_GridLevels)); k++)
         for(int s = 1; s >= -1; s -= 2)
         {
            double en = mid - s * k * gap, sl = en - s * dist, tp = en + s * tpd, r_usd = lot * (dist + spread) * vpp, lt = lot; bool near = false;
            for(int p = PositionsTotal() - 1; p >= 0; p--)
               if(PositionGetTicket(p) && PositionGetInteger(POSITION_MAGIC) == Magic(i) && MathAbs(PositionGetDouble(POSITION_PRICE_OPEN) - en) < 0.5 * gap) near = true;
            if(near || CMinTrades::AtMax(m_s[i].name) || (inp_GridDynLot && (!FcPass(i, s) || (lt = Lot(i, dist, r_usd)) <= 0.0)) || !RoomFor(r_usd)) continue;   // A602 dynamic lot
            if(!OrderAllowed(s, lt, en, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); continue; }
            string cm = StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar);
            if(Config.DryRun) { Logger.Info("MIX", StringFormat("DRY-RUN %s %s limit %.2f (not sent)", m_s[i].name, s > 0 ? "BUY" : "SELL", en)); continue; }
            m_trade.SetExpertMagicNumber(Magic(i));
            bool ok = SendLimit(s > 0, lt, en, sl, tp, cm);
            string al = StringFormat("%s %s limit %.2f lot=%.2f sl=%.2f tp=%.2f gap=%.2f ok=%d rc=%d", m_s[i].name, s > 0 ? "BUY" : "SELL", en, lt, sl, tp, gap, (int)ok, m_trade.ResultRetcode());
            Logger.Info("MIX", al); CForecastGate::TradeAlert(al);
         }
   }
   void Act(int i, datetime bar)
   {
      if(m_s[i].kind == MIX_GRID) { ActGrid(i, bar); return; }   // A600
      if(Positions(i) >= MaxPerSetup(i) || Pendings(i) > 0) return;   // A336 (#7): one trade OR one pending per strategy; A497: the four lower trend setups may stack
      if(PendingForBar(i, bar) || CSetupDayStop::Off(i, m_s[i].name)) return;   // A336 (#7): never twice for the same bar; A565: setup day stop
      string why;
      if(!GateOk(why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
      MixBars b;
      double top = 0, stop = 0;
      bool mirror = (m_s[i].side == -1);
      if(m_s[i].kind == MIX_DONCH)                              // A402: market order, stop 2 x ATR(20), no target
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;   // as tested: a breakout whose bar closed while the gate was shut is skipped
         MqlDateTime dnow; TimeToStruct(TimeCurrent(), dnow);
         if(dnow.hour > inp_DonchLastEntryHour) return;                       // A419: session switch (15 = no New York entries)
         if(inp_MixLowerOneAtATime && m_s[i].tf != PERIOD_H4 && LowerBusy()) return;   // A438: one lower-timeframe trade at a time
         if(!Load(m_s[i].tf, false, b)) return;
         int dside = 0; double ddist = 0;
         if(!DonchSignal(b, dside, ddist)) return;
         if(m_s[i].tf != PERIOD_H4 && H4State() != dside) return;             // A420: H1 and M30 breakouts only with the H4 trend
         if(!WildPass(i)) return;                                              // A519 (v1.9)
         if(!MlPass(i, dside, ddist, bar)) return;                             // A443: ML gate (H1/M30 only; H4 is never gated)
         if(!BrainAllPass(i, dside, ddist)) return;                            // A491: Donchian H4 is checked by the brain instead
         if(!FcPass(i, dside)) return;                                         // A562 (v2.0)
         MqlTick dtk; if(!SymbolInfoTick(EA_SYMBOL, dtk)) return;
         double den = (dside == 1) ? dtk.ask : dtk.bid;
         double dst = den - dside * ddist;
         double dr_usd; double dlot = Lot(i, ddist, dr_usd);
         if(dlot <= 0 || !RoomFor(dr_usd)) return;
         if(!OrderAllowed(dside, dlot, den, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
         string dcm = StringFormat("m%d|%.2f|%I64d", i, dr_usd, (long)bar);
         if(Config.DryRun)
         {
            Logger.Info("MIX", StringFormat("DRY-RUN %s %s market lot=%.2f sl=%.2f no tp (not sent)", m_s[i].name, dside == 1 ? "BUY" : "SELL", dlot, dst));
            return;
         }
         m_trade.SetExpertMagicNumber(Magic(i));
         bool dok = (dside == 1) ? m_trade.Buy(dlot, EA_SYMBOL, 0, NormalizeDouble(dst, _Digits), 0, dcm)
                                 : m_trade.Sell(dlot, EA_SYMBOL, 0, NormalizeDouble(dst, _Digits), 0, dcm);
         { string al = StringFormat("%s %s market lot=%.2f sl=%.2f no tp ok=%d rc=%d", m_s[i].name, dside == 1 ? "BUY" : "SELL", dlot, dst, (int)dok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
         return;
      }
      if(m_s[i].kind == MIX_PULL)                               // A420: small-chart entry, H4-trend exit
      {
         if(inp_MixLowerOneAtATime && LowerBusy()) return;         // A438: one lower-timeframe trade at a time
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;   // as tested: an entry minute with the gate shut is lost
         MqlDateTime pnow; TimeToStruct(TimeCurrent(), pnow);
         if(pnow.hour > inp_DonchLastEntryHour) return;                       // the same session switch as the Donchian entries
         if(!Load(m_s[i].tf, false, b)) return;
         int pside = 0; double pdist = 0;
         if(!PullSignal(b, H4State(), pside, pdist)) return;
         if(!WildPass(i)) return;                                              // A519 (v1.9)
         if(!MlPass(i, pside, pdist, bar)) return;                             // A443: ML gate
         SendMarket(i, bar, pside, pdist);
         return;
      }
      if(m_s[i].kind == MIX_VP)                                 // A450: volume-profile breakout at the H1 close, stop POC, target box height
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         int vs = 0; double vst = 0, vtp = 0;
         if(!VpSignal(bar, vs, vst, vtp)) return;
         SendBracket(i, bar, vs, vst, vtp);
         return;
      }
      if(m_s[i].kind == MIX_SMC)                                // A468: friend's entry, 5R target, 24 h exit, lower-timeframe member, 2 a day
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         int ss = 0; double sst = 0;
         if(!SmcSignal(bar, ss, sst)) return;
         datetime sd = (bar + 900) - ((bar + 900) % 86400);
         if(sd != m_smc_day) { m_smc_day = sd; m_smc_n = 0; }
         if(m_smc_n >= 2) return;
         if(inp_MixLowerOneAtATime && LowerBusy()) return;
         MqlTick stk; if(!SymbolInfoTick(EA_SYMBOL, stk)) return;
         double sen = (ss == 1) ? stk.ask : stk.bid;
         m_smc_n++;
         SendBracket(i, bar, ss, sst, sen + ss * 5.0 * MathAbs(sen - sst), 0.05);
         return;
      }
      if(m_s[i].kind == MIX_VWF)                                // A491: VWAP fail, 5-minute, target the session VWAP, one lower-timeframe trade at a time
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         int vs = 0; double vst = 0, vtp = 0;
         if(!VwfSignal(bar, vs, vst, vtp)) return;
         if(inp_MixLowerOneAtATime && LowerBusy()) return;
         SendBracket(i, bar, vs, vst, vtp);
         return;
      }
      if(m_s[i].kind == MIX_EMT)                                // A461: EMT, 5-minute, one lower-timeframe trade at a time
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         if(inp_MixLowerOneAtATime && LowerBusy()) return;
         int es = 0; double est = 0, etp = 0;
         if(!EmtSignal(bar, es, est, etp)) return;
         SendBracket(i, bar, es, est, etp);
         return;
      }
      if(m_s[i].kind == MIX_OB)                                 // A463: strong order-block first retest, stop past the zone, 2R
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         int os = 0; double ost = 0, orr = 0;
         if(!ObSignal(bar, os, ost, orr)) return;
         MqlTick otk; if(!SymbolInfoTick(EA_SYMBOL, otk)) return;
         double oen = (os == 1) ? otk.ask : otk.bid;
         SendBracket(i, bar, os, ost, oen + os * orr * MathAbs(oen - ost));
         return;
      }
      if(m_s[i].kind == MIX_WILL)                               // A434: Williams volatility breakout, market order at the next minute's open
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;
         int wside = 0; double wdist = 0;
         if(!WillSignal(bar, wside, wdist)) return;
         SendMarket(i, bar, wside, wdist);
         return;
      }
      if(m_s[i].kind == MIX_NEWS)                               // A419: research/brain_v5.py news_moves + news_signals (drift)
      {
         if(TimeCurrent() - (bar + PeriodSeconds(m_s[i].tf)) > 300) return;   // as tested: an entry minute with the gate shut is lost
         long noff = (long)MathRound((double)((long)TimeTradeServer() - (long)TimeGMT()) / 1800.0) * 1800;   // server time - UTC
         datetime nev = 0;
         for(int q = 0; q < ArraySize(KALPA_US_EVENTS_UTC); q++)
            if((datetime)((long)KALPA_US_EVENTS_UTC[q] + noff + 120 * 60) == bar) { nev = (datetime)((long)KALPA_US_EVENTS_UTC[q] + noff); break; }
         if(nev == 0) return;                                   // the bar that just closed is not the one ending 125 minutes after a release
         MqlDateTime nnow; TimeToStruct(TimeCurrent(), nnow);
         if(nnow.hour < 16) return;                             // New York session only, as tested
         int s_pre = iBarShift(EA_SYMBOL, PERIOD_M5, nev - 600, true), s_post = iBarShift(EA_SYMBOL, PERIOD_M5, nev + 115 * 60, true);
         int h0 = iBarShift(EA_SYMBOL, PERIOD_H1, nev - 300, false);
         if(s_pre < 0 || s_post < 0 || h0 < 0) return;
         double npre = iClose(EA_SYMBOL, PERIOD_M5, s_pre), npost = iClose(EA_SYMBOL, PERIOD_M5, s_post), ntr = 0.0;
         for(int q = h0 + 1; q <= h0 + 14; q++)                 // ATR(14) of the H1 bars closed before the release
         {
            double nh = iHigh(EA_SYMBOL, PERIOD_H1, q), nl = iLow(EA_SYMBOL, PERIOD_H1, q), npc = iClose(EA_SYMBOL, PERIOD_H1, q + 1);
            if(nh <= 0 || nl <= 0 || npc <= 0) return;
            ntr += MathMax(nh - nl, MathMax(MathAbs(nh - npc), MathAbs(nl - npc)));
         }
         double natr = ntr / 14.0;
         if(natr <= 0 || npre <= 0 || npost <= 0) return;
         double nmove = (npost - npre) / natr;
         if(MathAbs(nmove) < 1.0) { Logger.Info("MIX", StringFormat("%s: news move %.2f ATR, under 1.00: no trade", m_s[i].name, nmove)); return; }
         int nside = (nmove > 0) ? 1 : -1; double ndist = 2.0 * natr;
         if(!BrainAllPass(i, nside, ndist)) return;                            // A491
         if(!FcPass(i, nside)) return;                                         // A562 (v2.0)
         MqlTick ntk; if(!SymbolInfoTick(EA_SYMBOL, ntk)) return;
         double nen = (nside == 1) ? ntk.ask : ntk.bid;
         double nst = nen - nside * ndist;
         double nr_usd; double nlot = Lot(i, ndist, nr_usd);
         if(nlot <= 0 || !RoomFor(nr_usd)) return;
         if(!OrderAllowed(nside, nlot, nen, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }
         string ncm = StringFormat("m%d|%.2f|%I64d", i, nr_usd, (long)bar);
         if(Config.DryRun)
         {
            Logger.Info("MIX", StringFormat("DRY-RUN %s %s market lot=%.2f sl=%.2f move=%.2f ATR (not sent)", m_s[i].name, nside == 1 ? "BUY" : "SELL", nlot, nst, nmove));
            return;
         }
         m_trade.SetExpertMagicNumber(Magic(i));
         bool nok = (nside == 1) ? m_trade.Buy(nlot, EA_SYMBOL, 0, NormalizeDouble(nst, _Digits), 0, ncm)
                                 : m_trade.Sell(nlot, EA_SYMBOL, 0, NormalizeDouble(nst, _Digits), 0, ncm);
         { string al = StringFormat("%s %s market lot=%.2f sl=%.2f move=%.2f ATR ok=%d rc=%d", m_s[i].name, nside == 1 ? "BUY" : "SELL", nlot, nst, nmove, (int)nok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
         return;
      }
      if(m_s[i].kind == MIX_EMA9)
      {
         if(!Load(m_s[i].tf, false, b)) return;
         int side = 0; double st = 0;
         if(!Ema9Signal(b, side, st)) return;
         MqlTick tk; if(!SymbolInfoTick(EA_SYMBOL, tk)) return;
         double en = (side == 1) ? tk.ask : tk.bid;
         double risk = (en - st) * side;
         if(risk <= 0.05 * b.a[b.n - 1]) return;               // python: gapped through the stop -> skip
         double tp = en + side * 2.0 * risk;
         if(!FcPass(i, side)) return;                                          // A562 (v2.0)
         double r_usd; double lot = Lot(i, risk, r_usd);
         if(lot <= 0 || !RoomFor(r_usd)) return;
         if(!OrderAllowed(side, lot, en, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }   // A336 (#11/#15)
         string cm = StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar);
         if(Config.DryRun)                                                 // A336 (#12 / G15)
         {
            Logger.Info("MIX", StringFormat("DRY-RUN %s %s market lot=%.2f sl=%.2f tp=%.2f (not sent)", m_s[i].name,
                        side == 1 ? "BUY" : "SELL", lot, st, tp));
            return;
         }
         m_trade.SetExpertMagicNumber(Magic(i));
         bool ok = (side == 1) ? m_trade.Buy(lot, EA_SYMBOL, 0, NormalizeDouble(st, _Digits), NormalizeDouble(tp, _Digits), cm)
                               : m_trade.Sell(lot, EA_SYMBOL, 0, NormalizeDouble(st, _Digits), NormalizeDouble(tp, _Digits), cm);
         { string al = StringFormat("%s %s market lot=%.2f sl=%.2f tp=%.2f ok=%d rc=%d", m_s[i].name,
                     side == 1 ? "BUY" : "SELL", lot, st, tp, (int)ok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
         return;
      }
      if(!Load(m_s[i].tf, mirror, b)) return;
      bool got = (m_s[i].kind == MIX_FRESH) ? FreshZone(b, top, stop) : QmZone(b, top, stop);
      if(!got) return;
      if(inp_BrainMin > 0.0)                                   // A394: the quant brain decides trade / skip
      {
         double sc = BrainScoreOf(b, i, bar, top, stop);
         if(sc < inp_BrainMin)
         {
            Logger.Info("MIX", StringFormat("%s skipped by brain: score %.4f < %.4f", m_s[i].name, sc, inp_BrainMin));
            return;
         }
         Logger.Info("MIX", StringFormat("%s passed brain: score %.4f", m_s[i].name, sc));
      }
      double en, sl, tp;
      double rr_t = MathMax(0.25, MathMin(5.0, inp_MixTargetR));  // A387: bad input cannot give a zero or absurd target
      double tp_m = top + rr_t * (top - stop);                  // python: target = px + rr (px - stop)
      if(!mirror) { en = top; sl = stop; tp = tp_m; }
      else        { en = 1.0 / top; sl = 1.0 / stop; tp = 1.0 / tp_m; }
      double dist = MathAbs(en - sl);
      int lside = (!mirror) ? 1 : -1;
      if(!BrainAllPass(i, lside, dist)) return;                                // A491: limit orders are checked when placed
      if(!FcPass(i, lside)) return;                                            // A562 (v2.0)
      double r_usd; double lot = Lot(i, dist, r_usd);
      if(lot <= 0 || !RoomFor(r_usd)) return;
      if(!OrderAllowed(lside, lot, en, why)) { Logger.Info("MIX", m_s[i].name + " skipped: " + why); return; }   // A336 (#11/#15)
      datetime exp = TimeCurrent() + m_s[i].wait * PeriodSeconds(m_s[i].tf);
      string cm = StringFormat("m%d|%.2f|%I64d", i, r_usd, (long)bar);
      if(Config.DryRun)                                                    // A336 (#12 / G15)
      {
         Logger.Info("MIX", StringFormat("DRY-RUN %s %s limit %.2f lot=%.2f sl=%.2f tp=%.2f (not sent)", m_s[i].name,
                     mirror ? "SELL" : "BUY", en, lot, sl, tp));
         return;
      }
      m_trade.SetExpertMagicNumber(Magic(i));
      bool ok = SendLimit(!mirror, lot, en, sl, tp, cm);
      { string al = StringFormat("%s %s limit %.2f lot=%.2f sl=%.2f tp=%.2f until %s ok=%d rc=%d", m_s[i].name,
                  mirror ? "SELL" : "BUY", en, lot, sl, tp, TimeToString(exp), (int)ok, m_trade.ResultRetcode()); Logger.Info("MIX", al); CForecastGate::TradeAlert(al); }
   }
   //--- expire pendings after `wait` bars, close trades after `hold` bars, first fill cancels other pendings
   void Housekeep()
   {
      for(int p = OrdersTotal() - 1; p >= 0; p--)
      {
         ulong tk = OrderGetTicket(p);
         if(!tk || OrderGetString(ORDER_SYMBOL) != EA_SYMBOL) continue;
         int i = (int)(OrderGetInteger(ORDER_MAGIC) - Config.MagicNumber - MIX_MAGIC_OFFSET);
         if(i < 0 || i >= MIX_N) continue;
         datetime placed = (datetime)OrderGetInteger(ORDER_TIME_SETUP);
         if(TimeCurrent() - placed >= m_s[i].wait * PeriodSeconds(m_s[i].tf) || (Positions(i) > 0 && m_s[i].kind != MIX_GRID))   // A600: a grid fill keeps its other levels
         {
            if(Throttled(tk)) continue;                               // A336 (#25)
            MarkTry(tk);
            if(!m_trade.OrderDelete(tk) || m_trade.ResultRetcode() != TRADE_RETCODE_DONE)
               Logger.Error("MIX", StringFormat("expire delete failed ticket=%I64u rc=%d (retry in 10 s)", tk, m_trade.ResultRetcode()));
         }
      }
      for(int p = PositionsTotal() - 1; p >= 0; p--)
      {
         ulong tk = PositionGetTicket(p);
         if(!tk || PositionGetString(POSITION_SYMBOL) != EA_SYMBOL) continue;
         int i = (int)(PositionGetInteger(POSITION_MAGIC) - Config.MagicNumber - MIX_MAGIC_OFFSET);
         if(i < 0 || i >= MIX_N) continue; CProfitLock::Manage(m_trade, tk, Magic(i), m_s[i].name); if(!PositionSelectByTicket(tk)) continue;   // A566 profit lock
         if(m_s[i].kind == MIX_DONCH)                              // A402: channel exit, checked once per new closed bar
         {
            datetime xbar = iTime(EA_SYMBOL, m_s[i].tf, 1);
            if(xbar == 0 || xbar == m_s[i].exit_bar) continue;
            int xside = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
            int want = DonchExit(i, xside);
            if(want == 0) m_s[i].exit_bar = xbar;
            if(want != 1) continue;
            if(Throttled(tk) || CNoLossClose::Keep(tk, m_s[i].name + " channel exit")) continue;
            MarkTry(tk);
            m_trade.SetExpertMagicNumber(Magic(i));
            bool xok = m_trade.PositionClose(tk);
            uint xrc = m_trade.ResultRetcode();
            if(xok && (xrc == TRADE_RETCODE_DONE || xrc == TRADE_RETCODE_DONE_PARTIAL))
            {
               if(Positions(i) == 0) m_s[i].exit_bar = xbar;     // A497: a stacked trade of the same setup still needs this exit
               Logger.Info("MIX", m_s[i].name + " channel exit (close beyond the 10-bar channel)");
            }
            else
               Logger.Error("MIX", StringFormat("%s channel exit FAILED ticket=%I64u rc=%d (retry in 10 s)", m_s[i].name, tk, xrc));
            continue;
         }
         if(m_s[i].kind == MIX_PULL)                               // A420: closed when the H4 trend that allowed it ends; checked once per new H4 bar
         {
            datetime hbar = iTime(EA_SYMBOL, PERIOD_H4, 1);
            if(hbar == 0 || hbar == m_s[i].exit_bar) continue;
            int pos_side = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
            if(H4State() == pos_side) { m_s[i].exit_bar = hbar; continue; }
            if(Throttled(tk) || CNoLossClose::Keep(tk, m_s[i].name + " trend exit")) continue;
            MarkTry(tk);
            m_trade.SetExpertMagicNumber(Magic(i));
            bool pok = m_trade.PositionClose(tk);
            uint prc = m_trade.ResultRetcode();
            if(pok && (prc == TRADE_RETCODE_DONE || prc == TRADE_RETCODE_DONE_PARTIAL))
            {
               if(Positions(i) == 0) m_s[i].exit_bar = hbar;     // A497: a stacked trade of the same setup still needs this exit
               Logger.Info("MIX", m_s[i].name + " trend exit (the H4 trend ended)");
            }
            else
               Logger.Error("MIX", StringFormat("%s trend exit FAILED ticket=%I64u rc=%d (retry in 10 s)", m_s[i].name, tk, prc));
            continue;
         }
         if(m_s[i].kind == MIX_EMT || m_s[i].kind == MIX_VWF)      // A461/A491: exit at 23:45 server on the entry day (research day_cut)
         {
            datetime eo = (datetime)PositionGetInteger(POSITION_TIME);
            datetime ecut = eo - (eo % 86400) + 23 * 3600 + 45 * 60;
            if(TimeCurrent() < ecut) continue;
            if(Throttled(tk) || CNoLossClose::Keep(tk, m_s[i].name + " day-end exit")) continue;
            MarkTry(tk);
            m_trade.SetExpertMagicNumber(Magic(i));
            bool eok = m_trade.PositionClose(tk);
            uint erc = m_trade.ResultRetcode();
            if(eok && (erc == TRADE_RETCODE_DONE || erc == TRADE_RETCODE_DONE_PARTIAL)) Logger.Info("MIX", m_s[i].name + " day-end exit (23:45)");
            else Logger.Error("MIX", StringFormat("%s day-end exit FAILED ticket=%I64u rc=%d (retry in 10 s)", m_s[i].name, tk, erc));
            continue;
         }
         if(m_s[i].kind == MIX_WILL)                               // A434: bailout at the first profitable day open, or the 6th day's open
         {
            datetime dbar = iTime(EA_SYMBOL, PERIOD_D1, 0);
            if(dbar == 0 || dbar == m_s[i].exit_bar) continue;
            int wk = iBarShift(EA_SYMBOL, PERIOD_D1, (datetime)PositionGetInteger(POSITION_TIME), false);   // trading days since the entry day
            if(wk < 1) { m_s[i].exit_bar = dbar; continue; }
            int wpos = (PositionGetInteger(POSITION_TYPE) == POSITION_TYPE_BUY) ? 1 : -1;
            double wop = iOpen(EA_SYMBOL, PERIOD_D1, 0), wen = PositionGetDouble(POSITION_PRICE_OPEN);
            MqlTick wtk; if(!SymbolInfoTick(EA_SYMBOL, wtk)) continue;
            bool bail = (wpos == 1) ? (wop > wen) : (wop + (wtk.ask - wtk.bid) < wen);
            if(!bail && wk < 6) { m_s[i].exit_bar = dbar; continue; }
            if(Throttled(tk) || CNoLossClose::Keep(tk, m_s[i].name + " exit")) continue;
            MarkTry(tk);
            m_trade.SetExpertMagicNumber(Magic(i));
            bool wok = m_trade.PositionClose(tk);
            uint wrc = m_trade.ResultRetcode();
            if(wok && (wrc == TRADE_RETCODE_DONE || wrc == TRADE_RETCODE_DONE_PARTIAL))
            {
               m_s[i].exit_bar = dbar;
               Logger.Info("MIX", StringFormat("%s %s exit (day %d)", m_s[i].name, bail ? "bailout" : "6-day", wk));
            }
            else
               Logger.Error("MIX", StringFormat("%s exit FAILED ticket=%I64u rc=%d (retry in 10 s)", m_s[i].name, tk, wrc));
            continue;
         }
         datetime opened = (datetime)PositionGetInteger(POSITION_TIME);
         if(TimeCurrent() - opened >= m_s[i].hold * PeriodSeconds(m_s[i].tf))
         {
            if(Throttled(tk) || CNoLossClose::Keep(tk, m_s[i].name + " time exit")) continue;                               // A336 (#25)
            MarkTry(tk);
            m_trade.SetExpertMagicNumber(Magic(i));
            bool ok = m_trade.PositionClose(tk);
            uint rc = m_trade.ResultRetcode();
            if(ok && (rc == TRADE_RETCODE_DONE || rc == TRADE_RETCODE_DONE_PARTIAL))
               Logger.Info("MIX", StringFormat("%s time exit after %d bars", m_s[i].name, m_s[i].hold));
            else
               Logger.Error("MIX", StringFormat("%s time exit FAILED ticket=%I64u rc=%d (retry in 10 s)", m_s[i].name, tk, rc));
         }
      }
   }
public:
   CMixEngine() : m_atr15(INVALID_HANDLE), m_ready(false), m_last_news_check(0),
                  m_gate_time(0), m_gate_ok(false), m_gate_hard(true), m_keep_slow(false), m_gate_why(""), m_gate_logged(""), m_thr_i(0), m_vp_next(0), m_emt_busy(0), m_vwf_day(0), m_vwf_n(0), m_vwf_last(0), m_smc_day(0), m_smc_n(0)
   {
      ArrayInitialize(m_thr_tk, 0);
      ArrayInitialize(m_thr_t, 0);
   }
   //--- A336 (#28)
   void Shutdown()
   {
      if(m_atr15 != INVALID_HANDLE) { IndicatorRelease(m_atr15); m_atr15 = INVALID_HANDLE; }
      m_ready = false;
   }
   //--- A336 (#7): bar times known? (iTime returns 0 until history is loaded)
   bool TryReady()
   {
      if(m_ready) return true;
      for(int i = 0; i < MIX_N; i++)
      {
         datetime b = iTime(EA_SYMBOL, m_s[i].tf, 1);
         if(b == 0) return false;
         m_s[i].last_bar = b;                                     // act on NEW bars only
      }
      m_ready = true;
      if(inp_MixMLGate) HistRebuild();                            // A443
      Logger.Info("MIX", "Mix engine ready (bar history loaded)");
      return true;
   }
   //--- A336 (#29): streak sizing survives a restart (sign of each strategy's last closed trade)
   void RebuildStreaks()
   {
      if(!HistorySelect(TimeCurrent() - 60 * 86400, TimeCurrent() + 60)) return;
      datetime last_t[MIX_N];
      ArrayInitialize(last_t, 0);
      int total = HistoryDealsTotal();
      for(int d = 0; d < total; d++)
      {
         ulong dt = HistoryDealGetTicket(d);
         if(dt == 0) continue;
         long mg = HistoryDealGetInteger(dt, DEAL_MAGIC);
         int i = (int)(mg - Config.MagicNumber - MIX_MAGIC_OFFSET);
         if(i < 0 || i >= MIX_N) continue;
         long en = HistoryDealGetInteger(dt, DEAL_ENTRY);
         if(en != DEAL_ENTRY_OUT && en != DEAL_ENTRY_OUT_BY) continue;
         datetime t = (datetime)HistoryDealGetInteger(dt, DEAL_TIME);
         if(t < last_t[i]) continue;
         last_t[i] = t;
         double pnl = HistoryDealGetDouble(dt, DEAL_PROFIT) + HistoryDealGetDouble(dt, DEAL_SWAP) + HistoryDealGetDouble(dt, DEAL_COMMISSION);
         m_s[i].last_r = (pnl > 0) ? 1.0 : -1.0;
      }
   }
   bool Init()
   {
      m_fcMult = 1.0; m_szSide = 0; CForecastGate::LogBrokerCosts(); CFinalBrain::Start(); CMinTrades::Start();                         // A562: broker swap / spread for the real-money check                               // A562: swap, spread, contract for the real-money check
      // name, timeframe, kind, side, wait bars, hold bars  (best_combo_gold.py msnr_trades / ema9_trades)
      Def(0,  "MSNR fresh_v long H1",  PERIOD_H1, MIX_FRESH,  1, 20, 48, inp_W_FreshLongH1);
      Def(1,  "MSNR qm long H1",       PERIOD_H1, MIX_QM,     1, 20, 48, inp_W_QmLongH1);
      Def(2,  "MSNR qm short H1",      PERIOD_H1, MIX_QM,    -1, 20, 48, inp_W_QmShortH1);
      Def(3,  "EMA9 H2",               PERIOD_H2, MIX_EMA9,   0,  1, 24, inp_W_Ema9H2);
      Def(4,  "MSNR fresh_v long H2",  PERIOD_H2, MIX_FRESH,  1, 10, 24, inp_W_FreshLongH2);
      Def(5,  "MSNR fresh_v short H2", PERIOD_H2, MIX_FRESH, -1, 10, 24, inp_W_FreshShortH2);
      Def(6,  "MSNR qm long H2",       PERIOD_H2, MIX_QM,     1, 10, 24, inp_W_QmLongH2);
      Def(7,  "EMA9 H4",               PERIOD_H4, MIX_EMA9,   0,  1, 12, inp_W_Ema9H4);
      Def(8,  "MSNR fresh_v long H4",  PERIOD_H4, MIX_FRESH,  1, 10, 20, inp_W_FreshLongH4);
      Def(9,  "MSNR fresh_v short H4", PERIOD_H4, MIX_FRESH, -1, 10, 20, inp_W_FreshShortH4);
      Def(10, "MSNR qm long H4",       PERIOD_H4, MIX_QM,     1, 10, 20, inp_W_QmLongH4);
      Def(11, "MSNR qm short H4",      PERIOD_H4, MIX_QM,    -1, 10, 20, inp_W_QmShortH4);
      Def(12, "MSNR fresh_v long H12", PERIOD_H12, MIX_FRESH, 1, 10, 20, inp_W_FreshLongH12);   // A376
      Def(13, "MSNR fresh_v long M5",   PERIOD_M5,  MIX_FRESH,  1, 20, 48, inp_W_FreshLongM5);   // A395: scalping, the 1h strategies' wait and hold in bars
      Def(14, "MSNR fresh_v short M5",  PERIOD_M5,  MIX_FRESH, -1, 20, 48, inp_W_FreshShortM5);
      Def(15, "MSNR qm long M5",        PERIOD_M5,  MIX_QM,     1, 20, 48, inp_W_QmLongM5);
      Def(16, "MSNR qm short M5",       PERIOD_M5,  MIX_QM,    -1, 20, 48, inp_W_QmShortM5);
      Def(17, "MSNR fresh_v long M15",  PERIOD_M15, MIX_FRESH,  1, 20, 48, inp_W_FreshLongM15);
      Def(18, "MSNR fresh_v short M15", PERIOD_M15, MIX_FRESH, -1, 20, 48, inp_W_FreshShortM15);
      Def(19, "MSNR qm long M15",       PERIOD_M15, MIX_QM,     1, 20, 48, inp_W_QmLongM15);
      Def(20, "MSNR qm short M15",      PERIOD_M15, MIX_QM,    -1, 20, 48, inp_W_QmShortM15);
      Def(21, "Donchian H4",            PERIOD_H4,  MIX_DONCH,  0,  1, 20000, inp_W_DonchH4);   // A402: no time exit (20,000 bars); the channel exit closes it
      Def(22, "News drift",             PERIOD_M5,  MIX_NEWS,   0,  1, 288,   inp_W_NewsDrift); // A419: time exit after 288 M5 bars = 24 hours
      Def(23, "Donchian H1",            PERIOD_H1,  MIX_DONCH,  0,  1, 20000, inp_W_DonchH1);   // A420: needs the H4 trend on its side
      Def(24, "Donchian M30",           PERIOD_M30, MIX_DONCH,  0,  1, 20000, inp_W_DonchM30);
      Def(25, "Pullback M15",           PERIOD_M15, MIX_PULL,   0,  1, 20000, inp_W_PullM15);   // A420: closed by the H4 trend's end or its stop
      Def(26, "Pullback M5",            PERIOD_M5,  MIX_PULL,   0,  1, 20000, inp_W_PullM5);
      Def(27, "Williams breakout",      PERIOD_M1,  MIX_WILL,   0,  1, 0,     inp_W_Williams);   // A434: exits in Housekeep (bailout), never by bar count
      Def(28, "Volume profile H1",      PERIOD_H1,  MIX_VP,     0,  1, 24,    inp_W_VolumeProfile); // A450: 24 h time exit
      Def(29, "EMT M5",                 PERIOD_M5,  MIX_EMT,    0,  1, 0,     inp_W_EMT);           // A461: exit at 23:45 in Housekeep
      Def(30, "Order block strong",     PERIOD_M1,  MIX_OB,     0,  1, 1440,  inp_W_OBStrong);      // A463: 24 h time exit
      Def(31, "Friend SMC M15",         PERIOD_M15, MIX_SMC,    0,  1, 96,    inp_W_FriendSMC);     // A468: 24 h time exit (96 M15 bars)
      Def(32, "VWAP fail M5",           PERIOD_M5,  MIX_VWF,    0,  1, 0,     inp_W_VwapFail);      // A491: exit at 23:45 in Housekeep
      Def(33, "Grid M15",               PERIOD_M15, MIX_GRID,   0,  4, 96,    inp_W_Grid);          // A600: orders live 1 hour, 24 h time exit (in profit only)
      m_atr15 = iATR(EA_SYMBOL, PERIOD_M15, 14);
      m_trade.SetTypeFillingBySymbol(EA_SYMBOL);
      m_trade.SetDeviationInPoints((ulong)MathMax(1.0, MathRound(Config.PipsToPoints(Config.SlippageMax))));
      m_trade.LogLevel(0);
      RebuildStreaks();
      m_ready = false;
      TryReady();                                                  // A336 (#7): retried every tick until history loads
      Logger.Info("MIX", StringFormat("Mix engine init: %d strategies, risk %.2f%%, open-risk cap %.1f%%, lot cap %.2f, min stop %.2f, dry_run=%d, ready=%d",
                  MIX_N, inp_MixRiskPct, inp_MixMaxOpenRiskPct, inp_MixMaxLot, inp_MinStopUsd, (int)Config.DryRun, (int)m_ready));
      return true;
   }
   //--- every tick while trading is allowed
   void OnTick()
   {
      if(!inp_MixEnabled) return;
      if(!TryReady()) return; CMinTrades::Tick();   // A596: day line
      Housekeep();
      //--- A336 (#5/#16): resting limit orders are cancelled the moment the gate closes
      //    (rollover, news, spike, spread, circuit breaker, weekend cut ...), checked each second
      string why;
      bool gate = GateOk(why);
      if(!gate)
      {
         if(why != m_gate_logged) { Logger.Info("MIX", "gate closed: " + why); m_gate_logged = why; }
         m_keep_slow = inp_MixKeepSlow && !m_gate_hard;                          // A376: a 12h+ limit order rests through rollover, spread, news and spike gates (as tested)
         CancelPendings("gate:" + why);
      }
      else m_gate_logged = "";
      for(int i = 0; i < MIX_N; i++)
      {
         datetime bar = iTime(EA_SYMBOL, m_s[i].tf, 1);
         if(bar == 0 || bar == m_s[i].last_bar) continue;
         if(!gate) continue;                                   // A336 (#6): bar kept until the gate opens
         m_s[i].last_bar = bar;
         if(m_s[i].weight <= 0) continue;                      // A336: strategy switched off by its weight
         Act(i, bar);
      }
   }
   //--- while suspended: keep time exits, no new orders
   void Manage() { if(m_ready) Housekeep(); }

   void CancelPendings(string why)
   {
      bool keep = m_keep_slow;                                  // A376: set only by the soft-gate path in OnTick
      m_keep_slow = false;
      for(int p = OrdersTotal() - 1; p >= 0; p--)
      {
         ulong tk = OrderGetTicket(p);
         if(!tk || OrderGetString(ORDER_SYMBOL) != EA_SYMBOL) continue;
         long mg = OrderGetInteger(ORDER_MAGIC);
         if(mg >= Config.MagicNumber + MIX_MAGIC_OFFSET && mg < Config.MagicNumber + MIX_MAGIC_OFFSET + MIX_N)
         {
            if(keep && PeriodSeconds(m_s[(int)(mg - Config.MagicNumber - MIX_MAGIC_OFFSET)].tf) >= 43200) continue;   // A376
            if(Throttled(tk)) continue;                               // A336 (#25)
            MarkTry(tk);
            if(m_trade.OrderDelete(tk) && m_trade.ResultRetcode() == TRADE_RETCODE_DONE)
               Logger.Info("MIX", "pending cancelled: " + why);
            else
               Logger.Error("MIX", StringFormat("pending cancel FAILED ticket=%I64u rc=%d: %s (retry in 10 s)", tk, m_trade.ResultRetcode(), why));
         }
      }
   }
   //--- streak sizing: R of a strategy's closed trade = net P&L / risk $ stored in the entry comment
   void OnTransaction(const MqlTradeTransaction &trans)
   {
      if(trans.type != TRADE_TRANSACTION_DEAL_ADD || trans.deal == 0 || !HistoryDealSelect(trans.deal)) return;
      long mg = HistoryDealGetInteger(trans.deal, DEAL_MAGIC);
      int i = (int)(mg - Config.MagicNumber - MIX_MAGIC_OFFSET);
      if(i < 0 || i >= MIX_N) return;
      long entry = HistoryDealGetInteger(trans.deal, DEAL_ENTRY);
      if(entry != DEAL_ENTRY_OUT && entry != DEAL_ENTRY_OUT_BY) return;
      ulong pos = (ulong)HistoryDealGetInteger(trans.deal, DEAL_POSITION_ID);
      if(PositionSelectByTicket(pos)) return;                 // partial: wait for the full close
      if(!HistorySelectByPosition(pos)) return;
      double pnl = 0.0, risk = 0.0;
      for(int d = 0; d < HistoryDealsTotal(); d++)
      {
         ulong dt = HistoryDealGetTicket(d);
         pnl += HistoryDealGetDouble(dt, DEAL_PROFIT) + HistoryDealGetDouble(dt, DEAL_SWAP) + HistoryDealGetDouble(dt, DEAL_COMMISSION);
         if(HistoryDealGetInteger(dt, DEAL_ENTRY) == DEAL_ENTRY_IN)
         {
            string cm = HistoryDealGetString(dt, DEAL_COMMENT);
            string parts[];
            if(StringSplit(cm, StringGetCharacter("|", 0), parts) >= 2) risk = StringToDouble(parts[1]);
         }
      }
      m_s[i].last_r = (risk > 0) ? pnl / risk : (pnl > 0 ? 1.0 : -1.0);
      HistPush((datetime)HistoryDealGetInteger(trans.deal, DEAL_TIME), i, m_s[i].last_r); CSetupDayStop::OnClose(i, pnl);   // A443 track record; A565 setup day stop
      Logger.Info("MIX", StringFormat("%s closed pnl=%.2f R=%.2f", m_s[i].name, pnl, m_s[i].last_r));
      CForecastGate::TradeAlert(StringFormat("trade closed: %s pnl %.2f (%.2f R)", m_s[i].name, pnl, m_s[i].last_r), true);   // A562
   }
};

CMixEngine MixEngine;

#endif // CMIXENGINE_MQH
