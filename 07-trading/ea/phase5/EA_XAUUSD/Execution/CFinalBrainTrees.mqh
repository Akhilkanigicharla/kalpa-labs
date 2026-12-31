//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - final brain, the model reader (A593)   |
//| File: Execution/CFinalBrainTrees.mqh                             |
//| Adds up the LightGBM trees in CFinalBrainModel.mqh (written by   |
//| research/fb_export.py). Model 0 = expected result with Akhil's   |
//| steps, 1 = with the wider steps, 2 = trained on winners only     |
//| (second opinion, logged, never acted on). Compiled with g++ too: |
//| tests check it against LightGBM's own numbers.                   |
//+------------------------------------------------------------------+
#ifndef KALPA_FBTREES_MQH
#define KALPA_FBTREES_MQH

#include "CFinalBrainModel.mqh"

class CFbTrees
{
public:
   //--- LightGBM numerical split (its tree.h): a missing value goes the learned way, or counts as 0 where none was learned
   static double Score(int model, const double &x[])
   {
      double sum = 0.0;
      for(int t = model * FB_NTREES; t < (model + 1) * FB_NTREES; t++)
      {
         int n0 = FB_NODE0[t], node = (FB_NODE0[t + 1] == n0) ? -1 : 0;                    // a tree of one leaf has no splits
         while(node >= 0)
         {
            int q = n0 + node; double v = x[FB_FEAT[q]]; bool na = (v <= -1e299), left = false; int kind = FB_MISS[q] / 2, dl = FB_MISS[q] % 2;
            if(na && kind == 2) left = (dl == 1);
            else { if(na) v = 0.0; left = (kind == 1 && MathAbs(v) <= 1e-35) ? (dl == 1) : (v <= FB_THR[q]); }
            node = left ? FB_LEFT[q] : FB_RIGHT[q];
         }
         sum += FB_LEAF[FB_LEAF0[t] - node - 1];
      }
      return sum;
   }
};

#endif // KALPA_FBTREES_MQH
