// OneParts.mqh - Kalpa Labs b7, A659: which parts may trade. Written by research/one_bot.py's rule: on for the month when a part has 30 trades or more in three years, a weekly t of 1.0 and a gain over the last 12 months.
// The list below is January 2027's (run 53151783602). Each weekend's job may write a newer one as kalpa_one_parts.csv: month;part;part;...
input group "Which parts trade"
enum ONE_MODE { ONE_ALL = 0, ONE_BRAIN = 1, ONE_BRAIN_AND_FORMULA = 2, ONE_SWITCHES = 3 };
input ONE_MODE InpMode          = ONE_BRAIN_AND_FORMULA; // 0 everything on, 1 the brain picks the parts each month, 2 the same with the formula always on, 3 only the switches below
input bool   InpFormula         = true;     // the joined formula
input bool   InpGrid            = true;     // its grid
input bool   InpMartingale      = true;     // its martingale: a quarter of the size, doubled after a loser, never above one normal size
input bool   InpHedge           = true;     // its buy and sell hedge with the 4x order
input bool   InpRules           = true;     // the 62 reel, course and public bot rules
input bool   InpHalf            = true;     // the half-hour brain (the 67% version)
input bool   InpSetups          = true;     // the 33 setups of the running bot and 9 more MSNR ones
input string InpOff             = "";       // part numbers to leave out, like ",117,123,"
const int    ONE_JAN[] = {0, 1, 2, 3, 10, 11, 13, 106, 120, 124, 125, 126, 127, 128, 129, 130, 136, 312, 328, 336, 338};      // 312 MSNR fresh_v long H12, 328 volume profile H1, 336 and 338 MSNR fresh_v short H6 and D1
int onList[]; int onMonth = 0;

// the month's list: the newest line of the file that isn't for a later month, else the one above
void PartsNews()
  {
   MqlDateTime x; TimeToStruct(TimeCurrent(), x); int now = x.year * 100 + x.mon; if(now == onMonth) return; onMonth = now; ArrayResize(onList, ArraySize(ONE_JAN)); for(int i = 0; i < ArraySize(ONE_JAN); i++) onList[i] = ONE_JAN[i]; int of = 202701;
   int h = FileOpen("kalpa_one_parts.csv", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(h != INVALID_HANDLE)
     {
      while(!FileIsEnding(h)) { string f[]; int n = StringSplit(FileReadString(h), ';', f), m = n > 0 ? (int)StringToInteger(f[0]) : 0; if(m < of || m > now || n < 2) continue; of = m; ArrayResize(onList, n - 1); for(int i = 1; i < n; i++) onList[i - 1] = (int)StringToInteger(f[i]); } FileClose(h);
     }
   string s = ""; for(int i = 0; i < ArraySize(onList); i++) s += IntegerToString(onList[i]) + " "; Log(StringFormat("PARTS;the list of %d is used in %d;%s", of, now, s));
  }

bool OneOn(const int id)
  {
   bool group = id < 10 ? InpFormula : id < 20 ? InpGrid : id < 30 ? InpMartingale : id < 40 ? InpHedge : id < 200 ? InpRules : id < 300 ? InpHalf : InpSetups; if(!group || StringFind(InpOff, "," + IntegerToString(id) + ",") >= 0) return false; if(InpMode == ONE_ALL || InpMode == ONE_SWITCHES) return true;
   if(InpMode == ONE_BRAIN_AND_FORMULA && id < 10) return true; int k = id >= 200 && id < 300 ? 200 : id; for(int i = 0; i < ArraySize(onList); i++) if(onList[i] == k) return true; return false;
  }
