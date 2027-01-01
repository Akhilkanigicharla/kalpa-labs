//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - final brain, the model reader (A593)   |
//| File: kalpa_half/HalfTrees.mqh  (a copy)                              |
//| Adds up the LightGBM trees in HalfModel.mqh (written by   |
//| research/ten_a_day.py). Models 0 to 4 = the chance to end above  |
//| zero (log odds), 5 to 9 = the expected result in risks.          |
//+------------------------------------------------------------------+
#ifndef KALPA_HALFTREES_MQH
#define KALPA_HALFTREES_MQH

#include "HalfModel.mqh"

class CHfTrees
{
public:
   //--- LightGBM numerical split (its tree.h): a missing value goes the learned way, or counts as 0 where none was learned
   static double Score(int model, const double &x[])
   {
      double sum = 0.0;
      for(int t = model * HF_NTREES; t < (model + 1) * HF_NTREES; t++)
      {
         int n0 = HF_NODE0[t], node = (HF_NODE0[t + 1] == n0) ? -1 : 0;                    // a tree of one leaf has no splits
         while(node >= 0)
         {
            int q = n0 + node; double v = x[HF_FEAT[q]]; bool na = (v <= -1e299), left = false; int kind = HF_MISS[q] / 2, dl = HF_MISS[q] % 2;
            if(na && kind == 2) left = (dl == 1);
            else { if(na) v = 0.0; left = (kind == 1 && MathAbs(v) <= 1e-35) ? (dl == 1) : (v <= HF_THR[q]); }
            node = left ? HF_LEFT[q] : HF_RIGHT[q];
         }
         sum += HF_LEAF[HF_LEAF0[t] - node - 1];
      }
      return sum;
   }
};

#endif // KALPA_HALFTREES_MQH
