// KalpaBrainFile.mqh - Kalpa Labs b7, A661 (Akhil, 5 Dec 2026: "it will update itself to market when market is closed"): reads the brain that the weekend relearn wrote.
// The bot works out the file's three check rows itself before it trusts it. A file that is missing, cut off, for other inputs or wrong in one answer is left alone and the brain compiled into the bot goes on.
// A665: before that the file's length, its seal over every byte and every link of every tree are checked, so a damaged file can't make the bot read past the end or go round for ever.
// Layout and maker: research/brain_file.py. The reading rule is the one of Gold4Trees.mqh and HalfTrees.mqh.
#ifndef KALPA_BRAINFILE_MQH
#define KALPA_BRAINFILE_MQH
#define KB_MARK 1262571569                 // 0x4B415031

class CBrainFile
  {
private:
   int node0[]; int leaf0[]; int feat[]; int lft[]; int rgt[]; int mis[]; double thr[]; double leaf[]; int trees; datetime seen; long seenSize;
   bool     Ints(const int h, int &a[], const int n) { ArrayResize(a, n); for(int i = 0; i < n; i++) a[i] = FileReadInteger(h, INT_VALUE); return !FileIsEnding(h); }
   bool     Reals(const int h, double &a[], const int n) { ArrayResize(a, n); for(int i = 0; i < n; i++) a[i] = FileReadDouble(h); return !FileIsEnding(h); }
public:
   bool     on, alarm; double skill; int models; datetime monday; string why;
   CBrainFile() { on = false; alarm = false; skill = 0; models = 0; monday = 0; why = "no file"; trees = 0; seen = 0; seenSize = 0; }

   static int Hash(const string &names[])
     {
      uint h = 2166136261; for(int i = 0; i < ArraySize(names); i++) { string s = (i > 0 ? "|" : "") + names[i]; for(int k = 0; k < StringLen(s); k++) h = (h ^ (uint)StringGetCharacter(s, k)) * 16777619; } return (int)h;
     }

   double   Score(const int model, const double &x[]) const
     {
      double sum = 0.0;
      for(int t = model * trees; t < (model + 1) * trees; t++)
        {
         int n0 = node0[t], node = node0[t + 1] == n0 ? -1 : 0;
         while(node >= 0)
           {
            int q = n0 + node; double v = x[feat[q]]; bool na = v <= -1e299, left = false; int kind = mis[q] / 2, dl = mis[q] % 2;
            if(na && kind == 2) left = dl == 1; else { if(na) v = 0.0; left = (kind == 1 && MathAbs(v) <= 1e-35) ? dl == 1 : v <= thr[q]; } node = left ? lft[q] : rgt[q];
           }
         sum += leaf[leaf0[t] - node - 1];
        }
      return sum;
     }

   // true when a file was read now; on says whether its brain is in use. Looks again only when the file is a new one
   bool     Load(const string file, const string &names[], const int want)
     {
      if(!FileIsExist(file)) { why = "no file"; return false; } datetime made = (datetime)FileGetInteger(file, FILE_MODIFY_DATE); long size = FileGetInteger(file, FILE_SIZE); if(made == seen && size == seenSize) return false; seen = made; seenSize = size;
      int h = FileOpen(file, FILE_READ | FILE_BIN | FILE_SHARE_READ | FILE_SHARE_WRITE); if(h == INVALID_HANDLE) { seen = 0; return false; } CBrainFile b; why = b.Take(h, names, want); FileClose(h); if(why != "") return true;      // what was in use stays in use
      on = true; alarm = b.alarm; skill = b.skill; models = b.models; monday = b.monday; trees = b.trees; b.Give(node0, leaf0, feat, lft, rgt, mis, thr, leaf); return true;
     }

   void     Give(int &a[], int &b[], int &c[], int &d[], int &e[], int &f[], double &g[], double &h[])
     {
      ArrayCopy(a, node0); ArrayCopy(b, leaf0); ArrayCopy(c, feat); ArrayCopy(d, lft); ArrayCopy(e, rgt); ArrayCopy(f, mis); ArrayCopy(g, thr); ArrayCopy(h, leaf);
     }

   // every tree keeps to its own splits and leaves, and a link only ever goes forward, so Score always ends at a leaf
   bool     Sound(const int n, const int splits, const int leaves) const
     {
      if(node0[0] != 0 || node0[n] != splits || leaf0[0] != 0) return false; for(int i = 0; i < leaves; i++) if(!MathIsValidNumber(leaf[i])) return false;
      for(int t = 0; t < n; t++)
        {
         int a = node0[t], b = node0[t + 1], la = leaf0[t], lb = t + 1 < n ? leaf0[t + 1] : leaves; if(a < 0 || b < a || b > splits || la < 0 || lb <= la || lb > leaves || lb - la != b - a + 1) return false;
         for(int q = a; q < b; q++) { if(mis[q] < 0 || mis[q] > 5) return false; for(int s = 0; s < 2; s++) { int c = s == 0 ? lft[q] : rgt[q]; if(c >= 0 ? (c <= q - a || c >= b - a) : -(c + 1) >= lb - la) return false; } }
        }
      return true;
     }

   string   Take(const int h, const string &names[], const int want)
     {
      long size = (long)FileSize(h); if(size < 52 || size > 100000000 || size % 4 != 0) return "cut off"; uint seal = 2166136261; for(long i = 0; i < size / 4 - 2; i++) seal = (seal ^ (uint)FileReadInteger(h, INT_VALUE)) * 16777619;
      if((uint)FileReadInteger(h, INT_VALUE) != seal || FileReadInteger(h, INT_VALUE) != KB_MARK) return "damaged, or made before files had a seal"; FileSeek(h, 0, SEEK_SET);
      if(FileReadInteger(h, INT_VALUE) != KB_MARK || FileReadInteger(h, INT_VALUE) != 1) return "not a brain file"; int nin = FileReadInteger(h, INT_VALUE); models = FileReadInteger(h, INT_VALUE); trees = FileReadInteger(h, INT_VALUE); int splits = FileReadInteger(h, INT_VALUE), leaves = FileReadInteger(h, INT_VALUE), hash = FileReadInteger(h, INT_VALUE); int al = FileReadInteger(h, INT_VALUE); alarm = al > 0; skill = al > 1 ? al / 10000.0 : 0;      // the alarm's number is the ranking of the last 13 weeks x 10,000 (A666)
      monday = (datetime)FileReadLong(h);
      if(nin != ArraySize(names) || hash != Hash(names) || models != want) return "made for other inputs"; if(trees < 1 || trees > 5000 || splits < 1 || splits > 2000000 || leaves < 1 || leaves > 2000000) return "sizes make no sense"; int n = models * trees;
      if(size != 44 + 4 * (2 * (long)n + 1) + 24 * (long)splits + 8 * (long)leaves + 24 * (long)(nin + models) + 12) return "cut off";
      if(!Ints(h, node0, n + 1) || !Ints(h, leaf0, n) || !Ints(h, feat, splits) || !Reals(h, thr, splits) || !Ints(h, lft, splits) || !Ints(h, rgt, splits) || !Ints(h, mis, splits) || !Reals(h, leaf, leaves)) return "cut off";
      for(int i = 0; i < splits; i++) if(feat[i] < 0 || feat[i] >= nin || !MathIsValidNumber(thr[i])) return "a split makes no sense"; if(!Sound(n, splits, leaves)) return "a tree's links make no sense";
      double x[]; double y[]; if(!Reals(h, x, 3 * nin) || !Reals(h, y, 3 * models) || FileReadInteger(h, INT_VALUE) != KB_MARK) return "cut off"; double r[]; ArrayResize(r, nin);
      for(int k = 0; k < 3; k++) { for(int i = 0; i < nin; i++) r[i] = x[k * nin + i]; for(int m = 0; m < models; m++) if(!(MathAbs(Score(m, r) - y[k * models + m]) < 1e-9)) return "its check rows come out wrong"; } return "";
     }
  };
#endif
