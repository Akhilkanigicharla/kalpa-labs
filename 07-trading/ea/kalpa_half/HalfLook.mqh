// HalfLook.mqh - Kalpa Labs b7, A657/A659: the half-hour brain's look at the market, one source for KalpaHalf and KalpaOne. The bot says what HALF_ENTER(slot, side, distance, size) does.
input int InpAsked = 30;                   // trades a day asked of the half-hour brain: 30 comes nearest to 10 real trades a day with the formula and the grid; 10 is the 67% version (about 5 a day)
input bool InpLogInputs = false;             // write every input of the brain in the log (for checks)
input bool InpBrainRests = true;            // A666, Akhil: the brain rests this part by itself when the weekend's test finds no skill, and trades it again when there is; false = half the lot while it has none
CBrainFile halfFile;                       // the brain of the weekend relearn, when there is a good one
int      ask_ = -1;                        // which line of HalfCuts.mqh

// only a good file for this week that says "trade" lets this part trade: no file, a damaged one or last week's means rest. Every start and every switch is in the log with its reason
bool HalfRests()
  {
   static int said = -1; if(!InpBrainRests) { if(said != 2) Log("HALF-HOUR PART TRADES;resting is switched off in the settings"); said = 2; return false; }
   bool old = halfFile.on && TimeCurrent() >= halfFile.monday + 7 * 86400; int now = !halfFile.on ? 3 : old ? 4 : !halfFile.alarm ? 0 : halfFile.skill >= 0.51 ? 5 : 6; if(said == now) return now > 0; said = now; string rank = halfFile.skill > 0 ? StringFormat(" (%.3f)", halfFile.skill) : "", week = halfFile.on ? ";week of " + TimeToString(halfFile.monday, TIME_DATE) : "";
   Log(now == 0 ? "HALF-HOUR PART TRADES;over the last 13 weeks it ranked at 0.51 or more and its picks made money after costs" + week : "HALF-HOUR PART RESTS;" + (now == 3 ? "there is no good file of the weekend's test" : now == 4 ? "the weekend's test is more than a week old" : now == 5 ? "its picks of the last 13 weeks made nothing after costs, ranking" + rank : "no skill: its ranking over the last 13 weeks is under 0.51" + rank) + week + ";open trades keep their stops"); return now > 0;
  }

string SlotName(const int i) { return StringFormat("half hour %02d:%02d", i / 2, i % 2 * 30); }
bool HalfInit() { for(int i = 0; i < ArraySize(HF_ASKED); i++) if(HF_ASKED[i] == InpAsked) ask_ = i; if(ask_ < 0) Alert("InpAsked must be 10, 15, 20 or 30"); BrainNews(halfFile, "kalpa_brain_half.bin", HF_NAMES, 10); HalfRests(); return ask_ >= 0; }

// what the brain knows of other markets, yields, positions and news, as in KalpaBrain.mqh; it has no memory of its own trades
void Outside(const datetime h0, double &ctx[])
  {
   ArrayResize(ctx, FB_CTX); for(int i = 0; i < FB_CTX; i++) ctx[i] = FB_NA; ctx[1] = BMove("EURUSD", h0 - 3600, 4); ctx[2] = BMove("EURUSD", h0 - 3600, 24); ctx[3] = BMove("USDJPY", h0 - 3600, 24); ctx[4] = BMove("XAGUSD", h0 - 3600, 4); ctx[5] = BMove("XAGUSD", h0 - 3600, 24);
   int f = FileOpen("kalpa_market.csv", FILE_READ | FILE_TXT | FILE_ANSI | FILE_SHARE_READ | FILE_SHARE_WRITE);
   if(f != INVALID_HANDLE) { string line = ""; while(!FileIsEnding(f)) { string s = FileReadString(f); if(StringLen(s) > 20) line = s; } FileClose(f); string p[]; if(StringSplit(line, ',', p) == 9) { long age = (long)TimeGMT() - (long)StringToTime(p[0]); if(age > -600 && age < 345600) for(int i = 1; i < 9; i++) if(p[i] != "nan" && p[i] != "") ctx[5 + i] = StringToDouble(p[i]); } }
   long utc = (long)TimeGMT(); utc -= utc % 60; ctx[14] = 720.0; ctx[15] = 720.0; for(int i = 0; i < ArraySize(G4_NEWS_UTC); i++) { if(G4_NEWS_UTC[i] <= utc) ctx[14] = MathMin(720.0, (utc - G4_NEWS_UTC[i]) / 3600.0); else { ctx[15] = MathMin(720.0, (G4_NEWS_UTC[i] - utc) / 3600.0); break; } }
  }

// the hourly range as the test has it: a running average of 14 true ranges that remembers (Wilder)
double HourRange(const SFbBars &h)
  {
   double a = h.h[0] - h.l[0]; for(int i = 1; i < h.n; i++) { double tr = MathMax(h.h[i], h.c[i - 1]) - MathMin(h.l[i], h.c[i - 1]); a += (tr - a) / 14.0; } return a;
  }

// the brain's two answers for one side: the chance to end above zero, and the expected result in risks
bool Ask(const int side, const SFbBars &m1, const SFbBars &h1, const double &ctx[], CPapers &p, const double dist, const datetime t, double &chance, double &gain)
  {
   CFbInputs q; if(!q.Build(m1, h1, ctx, side, dist, (long)t + KSkew(t))) return false; double x[]; ArrayResize(x, HF_NIN); int j = 0;
   for(int i = 0; i < HF_NIN; i++)
     {
      if(StringFind(HF_NAMES[i], "p_") == 0) { x[i] = PaperSide(p, HF_NAMES[i], side); continue; } while(j < q.k && q.nm[j] != HF_NAMES[i]) j++; if(j >= q.k) { Log("the brain's inputs don't match"); return false; } x[i] = q.x[j];
     }
   if(InpLogInputs) { string a = ""; for(int i = 0; i < HF_NIN; i++) a += x[i] <= -1e299 ? "nan," : StringFormat("%.9g,", x[i]); Log("INPUTS;" + IntegerToString((long)t) + ";" + IntegerToString(side) + ";" + a); }
   chance = 0; gain = 0; for(int i = 0; i < 5; i++) { chance += 1.0 / (1.0 + MathExp(-(halfFile.on ? halfFile.Score(i, x) : CHfTrees::Score(i, x)))) / 5.0; gain += (halfFile.on ? halfFile.Score(5 + i, x) : CHfTrees::Score(5 + i, x)) / 5.0; } return true;
  }

void Look(const datetime t)
  {
   BrainNews(halfFile, "kalpa_brain_half.bin", HF_NAMES, 10); long ts = (long)t + KSkew(t); int slot = (int)(ts % 86400 / 1800); datetime h0 = t - t % 3600; SFbBars m1, h1, d1; double ctx[]; if(!BLoad(_Symbol, PERIOD_M1, t - 60, FB_M1, m1) || !BLoad(_Symbol, PERIOD_H1, h0 - 3600, FB_H1, h1) || !BLoad(_Symbol, PERIOD_D1, t - t % 86400 - 86400, 400, d1)) { Log("SEEN;" + SlotName(slot) + ";prices not ready"); return; }
   Outside(h0, ctx); CPapers p; if(!p.Build(m1, d1, ts, ctx[6])) { Log("SEEN;" + SlotName(slot) + ";too little history"); return; } double dist = MathMax(2.0 * HourRange(h1), 1.5), c1, g1, c2, g2; if(!Ask(1, m1, h1, ctx, p, dist, t, c1, g1) || !Ask(-1, m1, h1, ctx, p, dist, t, c2, g2)) { Log("SEEN;" + SlotName(slot) + ";too little history"); return; }
   double v1 = g1 > 0 ? c1 : -1, v2 = g2 > 0 ? c2 : -1; int s = v1 >= v2 ? 1 : -1; double v = MathMax(v1, v2), g = s > 0 ? g1 : g2, size = g < HF_LOW[ask_] ? 0.5 : g < HF_HIGH[ask_] ? 1.0 : 1.5; if(halfFile.on && halfFile.alarm) size *= 0.5; bool go = v >= HF_CUT[ask_] && v > -1 && !HalfRests();
   Log(StringFormat("SEEN;%s;%lld;stop %.4f;buy %.6f %.6f;sell %.6f %.6f;%s", SlotName(slot), (long)t, dist, c1, g1, c2, g2, go ? StringFormat("%s %.1fx", s > 0 ? "BUY" : "SELL", size) : "no trade")); if(go) HALF_ENTER(slot, s, dist, size);
  }
