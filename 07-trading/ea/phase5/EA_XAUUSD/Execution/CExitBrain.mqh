//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - exit brain (A573, v2.3, 24 Dec 2026)   |
//| File: Execution/CExitBrain.mqh                                   |
//| Akhil, 24 Dec: the pick between his rule and v2.2 "depends on    |
//| the ML brain". For each mix position, the first time the EA sees |
//| it, a LightGBM model (trees in CExitBrainModel.mqh, made by      |
//| research/exit_brain_export.py) scores what was known at entry.   |
//| Score > 0 -> A = Akhil's rule (+0.5R -> entry + costs, steps),   |
//| else B = v2.2 (+1.5R -> +0.5R). The pick is kept per ticket in a |
//| global variable and written to the log once.                     |
//| Features (same as the Python export, all from bars BEFORE entry):|
//| setup code, side, server hour + weekday (Mon=0), ATR(14,M15 last |
//| closed)/entry, stop width in ATRs, momentum over 60/240/1440 M1  |
//| bars in ATRs, place in the last 1440 M1 bars' range.             |
//+------------------------------------------------------------------+
#ifndef KALPA_EXITBRAIN_MQH
#define KALPA_EXITBRAIN_MQH

#include "CExitBrainModel.mqh"
#include "../Core/CClock.mqh"          // A590

input int inp_MixExitBrain = 0;   // A573 (v2.3): 1 = the ML brain picks Akhil's rule or v2.2 for each trade (0 = off)

#define EB_NF 10

class CExitBrain
{
   static bool   m_ready;
   static int    m_tree_node0[], m_tree_leaf0[];
   static int    m_f[], m_dl[], m_mt[], m_l[], m_r[];
   static double m_thr[], m_leaf[];
   static string m_setups[];

public:
   static bool Load()
   {
      if(m_ready) return true;
      StringSplit(EB_SETUPS, StringGetCharacter("|", 0), m_setups);
      ArrayResize(m_tree_node0, EB_NTREES + 1); ArrayResize(m_tree_leaf0, EB_NTREES + 1);
      int nn = 0, nl = 0;
      for(int t = 0; t < EB_NTREES; t++)
      {
         m_tree_node0[t] = nn; m_tree_leaf0[t] = nl;
         string halves[], nodes[], leaves[];
         if(StringSplit(EB_TREES[t], StringGetCharacter("#", 0), halves) != 2) return false;
         int kn = (StringLen(halves[0]) > 0) ? StringSplit(halves[0], StringGetCharacter(";", 0), nodes) : 0;
         int kl = StringSplit(halves[1], StringGetCharacter(";", 0), leaves);
         ArrayResize(m_f, nn + kn); ArrayResize(m_thr, nn + kn); ArrayResize(m_dl, nn + kn);
         ArrayResize(m_mt, nn + kn); ArrayResize(m_l, nn + kn); ArrayResize(m_r, nn + kn); ArrayResize(m_leaf, nl + kl);
         for(int i = 0; i < kn; i++)
         {
            string p[];
            if(StringSplit(nodes[i], StringGetCharacter("|", 0), p) != 6) return false;
            m_f[nn + i] = (int)StringToInteger(p[0]); m_thr[nn + i] = StringToDouble(p[1]); m_dl[nn + i] = (int)StringToInteger(p[2]);
            m_mt[nn + i] = (int)StringToInteger(p[3]); m_l[nn + i] = (int)StringToInteger(p[4]); m_r[nn + i] = (int)StringToInteger(p[5]);
         }
         for(int i = 0; i < kl; i++) m_leaf[nl + i] = StringToDouble(leaves[i]);
         nn += kn; nl += kl;
      }
      m_tree_node0[EB_NTREES] = nn; m_tree_leaf0[EB_NTREES] = nl;
      m_ready = true;
      Logger.Info("MIX", StringFormat("exit brain loaded: %d trees, %d splits, %d setups", EB_NTREES, nn, ArraySize(m_setups)));
      return true;
   }

   //--- LightGBM numerical split, as in its tree.h: NaN goes the default way for "nan", is treated as 0 otherwise
   static double Score(const double &x[], const bool &miss[])
   {
      double sum = 0.0;
      for(int t = 0; t < EB_NTREES; t++)
      {
         int n0 = m_tree_node0[t], l0 = m_tree_leaf0[t];
         if(m_tree_node0[t + 1] == n0) { sum += m_leaf[l0]; continue; }        // a tree that is one leaf
         int node = 0;
         while(node >= 0)
         {
            int k = n0 + node; double v = x[m_f[k]]; bool nan = miss[m_f[k]]; bool left;
            if(m_mt[k] == 2 && nan) left = (m_dl[k] == 1);
            else
            {
               if(nan) v = 0.0;
               if(m_mt[k] == 1 && MathAbs(v) <= 1e-35) left = (m_dl[k] == 1);
               else left = (v <= m_thr[k]);
            }
            node = left ? m_l[k] : m_r[k];
         }
         sum += m_leaf[l0 + (~node)];
      }
      return sum;
   }

   //--- features at entry; false if the setup is not one the brain was trained on
   static bool Features(const string name, int s, datetime t_open, double open, double r_px, double &x[], bool &miss[])
   {
      ArrayResize(x, EB_NF); ArrayResize(miss, EB_NF); ArrayInitialize(x, 0.0); ArrayInitialize(miss, false);
      int code = -1;
      for(int i = 0; i < ArraySize(m_setups); i++) if(m_setups[i] == name) { code = i; break; }
      if(code < 0) return false;
      //--- A590: trained on the research clock, New York + 7 (the trade list's hour 0 is the daily break), not UTC
      MqlDateTime u; TimeToStruct(CClock::ResearchTime(t_open), u);
      x[0] = code; x[1] = s; x[2] = u.hour; x[3] = (u.day_of_week + 6) % 7;
      int k15 = iBarShift(EA_SYMBOL, PERIOD_M15, t_open, false), s0 = iBarShift(EA_SYMBOL, PERIOD_M1, t_open, false);
      double atr = 0.0; int got = 0;
      for(int b = k15 + 1; b <= k15 + 14 && k15 >= 0; b++)
      {
         double h = iHigh(EA_SYMBOL, PERIOD_M15, b), l = iLow(EA_SYMBOL, PERIOD_M15, b), pc = iClose(EA_SYMBOL, PERIOD_M15, b + 1);
         if(h <= 0.0 || pc <= 0.0) continue;
         atr += MathMax(h - l, MathMax(MathAbs(h - pc), MathAbs(l - pc))); got++;
      }
      atr = (got == 14) ? atr / 14.0 : 0.0;
      double c1 = (s0 >= 0) ? iClose(EA_SYMBOL, PERIOD_M1, s0 + 1) : 0.0;
      if(atr <= 0.0 || c1 <= 0.0) { for(int i = 4; i < EB_NF; i++) miss[i] = true; return true; }
      x[4] = atr / open; x[5] = r_px / atr;
      int ks[3] = {60, 240, 1440};
      for(int j = 0; j < 3; j++)
      {
         double ck = iClose(EA_SYMBOL, PERIOD_M1, s0 + 1 + ks[j]);
         if(ck > 0.0) x[6 + j] = s * (c1 - ck) / atr; else miss[6 + j] = true;
      }
      int ih = iHighest(EA_SYMBOL, PERIOD_M1, MODE_HIGH, 1440, s0 + 1), il = iLowest(EA_SYMBOL, PERIOD_M1, MODE_LOW, 1440, s0 + 1);
      double hi = (ih >= 0) ? iHigh(EA_SYMBOL, PERIOD_M1, ih) : 0.0, lo = (il >= 0) ? iLow(EA_SYMBOL, PERIOD_M1, il) : 0.0;
      if(hi > lo && lo > 0.0) { double pos = (c1 - lo) / (hi - lo); x[9] = (s > 0) ? pos : 1.0 - pos; } else miss[9] = true;
      return true;
   }

   //--- 1 = A (Akhil's rule), 0 = B (v2.2). Decided once per ticket, then kept.
   static int Pick(ulong ticket, const string name, int s, datetime t_open, double open, double r_px)
   {
      string gv = StringFormat("kpb_%I64u", ticket);
      if(GlobalVariableCheck(gv)) return (GlobalVariableGet(gv) > 1.5) ? 0 : 1;
      double x[]; bool miss[]; int pick = 0; double sc = 0.0; string why;
      if(!Load()) why = "model did not load, using v2.2";
      else if(!Features(name, s, t_open, open, r_px, x, miss)) why = "setup not in the brain's training, using v2.2";
      else { sc = Score(x, miss); pick = (sc > 0.0) ? 1 : 0; why = StringFormat("score %+.3f", sc); }
      GlobalVariableSet(gv, pick == 1 ? 1.0 : 2.0);
      Logger.Info("MIX", StringFormat("exit brain: ticket %I64u %s picks %s (%s)", ticket, name,
                  pick == 1 ? "A Akhil rule" : "B v2.2", why));
      return pick;
   }
};
bool   CExitBrain::m_ready = false;
int    CExitBrain::m_tree_node0[];
int    CExitBrain::m_tree_leaf0[];
int    CExitBrain::m_f[];
int    CExitBrain::m_dl[];
int    CExitBrain::m_mt[];
int    CExitBrain::m_l[];
int    CExitBrain::m_r[];
double CExitBrain::m_thr[];
double CExitBrain::m_leaf[];
string CExitBrain::m_setups[];

#endif // KALPA_EXITBRAIN_MQH
