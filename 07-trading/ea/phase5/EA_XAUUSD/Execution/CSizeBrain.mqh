//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - lot sizer (A580, v2.4, 24 Dec 2026)    |
//| File: Execution/CSizeBrain.mqh                                   |
//| Akhil, 24 Dec: keep 5 trades a day and "use ml model ... make it |
//| profit". Every mix trade is still taken; a LightGBM model (trees |
//| in CSizeBrainModel.mqh, made by research/size_brain_export.py)   |
//| scores what is known at entry. Score > 0 (p(win) > 0.5) -> lot   |
//| x inp_MixSizeUp, else x inp_MixSizeDown. Same features as the    |
//| exit brain (CExitBrain::Features), so the setup codes match.     |
//+------------------------------------------------------------------+
#ifndef KALPA_SIZEBRAIN_MQH
#define KALPA_SIZEBRAIN_MQH

#include "CExitBrain.mqh"
#include "CSizeBrainModel.mqh"
#include "CFinalBrain.mqh"            // A593 (v2.7)

input int    inp_MixSizeBrain = 0;     // A580 (v2.4): 1 = the ML lot sizer scales each mix trade's risk (0 = off)
input double inp_MixSizeUp    = 1.5;   // A580: risk multiplier when the sizer expects a winner (1.0-2.0)
input double inp_MixSizeDown  = 0.5;   // A580: risk multiplier when it expects a loser (0.25-1.0)

class CSizeBrain
{
   static bool   m_ready;
   static int    m_n0[], m_l0[];
   static int    m_f[], m_dl[], m_mt[], m_l[], m_r[];
   static double m_thr[], m_leaf[];

   static bool Load()
   {
      if(m_ready) return true;
      ArrayResize(m_n0, SZ_NTREES + 1); ArrayResize(m_l0, SZ_NTREES + 1);
      int nn = 0, nl = 0;
      for(int t = 0; t < SZ_NTREES; t++)
      {
         m_n0[t] = nn; m_l0[t] = nl;
         string halves[], nodes[], leaves[];
         if(StringSplit(SZ_TREES[t], StringGetCharacter("#", 0), halves) != 2) return false;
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
      m_n0[SZ_NTREES] = nn; m_l0[SZ_NTREES] = nl;
      if(SZ_SETUPS != EB_SETUPS) return false;                                  // setup codes must match the exit brain's
      m_ready = true;
      Logger.Info("MIX", StringFormat("lot sizer loaded: %d trees, %d splits", SZ_NTREES, nn));
      return true;
   }

public:
   //--- LightGBM numerical split, as CExitBrain::Score
   static double Score(const double &x[], const bool &miss[])
   {
      double sum = 0.0;
      for(int t = 0; t < SZ_NTREES; t++)
      {
         int n0 = m_n0[t], l0 = m_l0[t];
         if(m_n0[t + 1] == n0) { sum += m_leaf[l0]; continue; }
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

   //--- risk multiplier for a new mix trade (side +1 buy, -1 sell; dist = stop distance in price). 1.0 when off.
   static double Mult(const string name, int side, double dist)
   {
      if(inp_FinalBrain == 1) return CFinalBrain::Mult(name, side, dist);        // A593: the final brain sets the lot
      if(inp_MixSizeBrain != 1 || side == 0 || dist <= 0.0) return 1.0;
      double up = MathMax(1.0, MathMin(2.0, inp_MixSizeUp)), dn = MathMax(0.25, MathMin(1.0, inp_MixSizeDown));
      double x[]; bool miss[]; string why; double m = 1.0, sc = 0.0;
      double px = SymbolInfoDouble(EA_SYMBOL, side > 0 ? SYMBOL_ASK : SYMBOL_BID);
      if(!CExitBrain::Load() || !Load()) why = "model did not load, normal lot";
      else if(!CExitBrain::Features(name, side, TimeCurrent(), px, dist, x, miss)) why = "setup not in the training, normal lot";
      else { sc = Score(x, miss); m = (sc > 0.0) ? up : dn; why = StringFormat("score %+.3f", sc); }
      Logger.Info("MIX", StringFormat("lot sizer: %s %s x%.2f (%s)", name, side > 0 ? "BUY" : "SELL", m, why));
      return m;
   }
};
bool   CSizeBrain::m_ready = false;
int    CSizeBrain::m_n0[];
int    CSizeBrain::m_l0[];
int    CSizeBrain::m_f[];
int    CSizeBrain::m_dl[];
int    CSizeBrain::m_mt[];
int    CSizeBrain::m_l[];
int    CSizeBrain::m_r[];
double CSizeBrain::m_thr[];
double CSizeBrain::m_leaf[];

#endif // KALPA_SIZEBRAIN_MQH
