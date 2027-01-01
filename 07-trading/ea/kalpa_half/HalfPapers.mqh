// HalfPapers.mqh - Kalpa Labs b7, A657 (1 Jan 2027): the 16 inputs from published research, worked out from closed bars only.
// The same sums as research/high_win_papers.py (features, turned); ea/mql_check/half_check.py compares both on real prices. Clock = server time = New York + 7 hours.
// No terminal calls here except the news list of Gold4Model.mqh. Averages with memory start 9,000 minutes back, which is long enough to match a start in 2009.
#ifndef KALPA_HALFPAPERS_MQH
#define KALPA_HALFPAPERS_MQH

class CPapers
  {
public:
   string nm[]; double x[]; int k;
   void Put(const string name, const double v) { ArrayResize(nm, k + 1); ArrayResize(x, k + 1); nm[k] = name; x[k] = v; k++; }
   double Of(const string name) { for(int i = 0; i < k; i++) if(nm[i] == name) return x[i]; return FB_NA; }

   static int Weekday(const long day) { return (int)((day + 4) % 7); }                     // 0 = Sunday
   static void Civil(const long day, int &y, int &m, int &d)
     {
      long z = day + 719468, era = z / 146097, doe = z - era * 146097, yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365, doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153; d = (int)(doy - (153 * mp + 2) / 5 + 1); m = (int)(mp < 10 ? mp + 3 : mp - 9); y = (int)(yoe + era * 400 + (m <= 2 ? 1 : 0));
     }
   static bool UsSummer(const long ny)                                                     // ny: New York clock seconds
     {
      int y, m, d; Civil(ny / 86400, y, m, d); if(m < 3 || m > 11) return false; if(m > 3 && m < 11) return true; int first = (int)((7 - Weekday(ny / 86400 - d + 1)) % 7) + 1, h = (int)(ny % 86400 / 3600); int at = m == 3 ? first + 7 : first;
      return m == 3 ? d > at || (d == at && h >= 2) : d < at || (d == at && h < 1);          // in the hour that comes twice in November the later one, as in the test
     }
   static bool UkSummer(const long utc)
     {
      int y, m, d; Civil(utc / 86400, y, m, d); if(m < 3 || m > 10) return false; if(m > 3 && m < 10) return true; int last = 31 - Weekday(utc / 86400 - d + 31); int h = (int)(utc % 86400 / 3600); return m == 3 ? d > last || (d == last && h >= 1) : d < last || (d == last && h < 1);
     }
   static long Utc(const long t) { long ny = t - 25200; return ny + (UsSummer(ny) ? 14400 : 18000); }

   // m1: closed minutes, newest last. d1: closed days, newest last. t: the entry minute. vix: the fear index known now, or FB_NA
   bool Build(const SFbBars &m1, const SFbBars &d1, const long t, const double vix)
     {
      k = 0; int n = m1.n; if(n < 7200 || d1.n < 120) return false; double r[]; ArrayResize(r, n); r[0] = 0; for(int i = 1; i < n; i++) r[i] = m1.t[i] - m1.t[i - 1] > 1800 ? 0.0 : MathLog(m1.c[i] / m1.c[i - 1]);
      Put("p_burst_5", Ewm(r, n, 5, false) * MathSqrt(5.0) / MathMax(MathSqrt(Ewm(r, n, 25, true)), 1e-7)); Put("p_burst_30", Ewm(r, n, 30, false) * MathSqrt(30.0) / MathMax(MathSqrt(Ewm(r, n, 150, true)), 1e-7));
      Ou(m1, t); long ny = t - 25200, utc = Utc(t), lo = utc + (UkSummer(utc) ? 3600 : 0); double nm0 = (double)(ny % 86400 / 60), lm = (double)(lo % 86400 / 60); Put("p_fix_am", 630 - lm); Put("p_fix_pm", 900 - lm);
      double fed = FB_NA; for(int i = 0; i < ArraySize(G4_NEWS_UTC); i++) { long e = (long)G4_NEWS_UTC[i], en = e - 14400; if(!UsSummer(en)) en = e - 18000; if(en % 86400 / 3600 != 14 || en < ny) continue; double h = (en - ny) / 3600.0; if(h <= 72.0) fed = h; break; }
      Put("p_fed_hours", fed); Trend(d1);
      double s60 = 0; for(int i = n - 60; i < n; i++) s60 += r[i]; double z = s60 / MathMax(MathSqrt(Ewm(r, n, 1440, true)) * MathSqrt(60.0), 1e-7); Put("p_rev_z", z); Put("p_rev_vix", vix <= -1e299 ? FB_NA : z * vix / 20.0);
      double hi = -1e300, lw = 1e300, q = 0; for(int i = n - 301; i < n - 61; i++) q += MathAbs(r[i]) * MathAbs(r[i - 1]);          // 240 products that end one minute before each of the last 60
      for(int i = n - 60; i < n; i++) { q += MathAbs(r[i - 1]) * MathAbs(r[i - 2]) - MathAbs(r[i - 241]) * MathAbs(r[i - 242]); double J = r[i] / MathMax(MathSqrt(MathMax(q, 0.0) / 240.0 * 3.14159265358979 / 2.0), 1e-7); hi = MathMax(hi, J); lw = MathMin(lw, J); } Put("p_jump", hi > -lw ? hi : lw);
      Skew(m1, r, t); Day(m1, t); Put("p_settle", nm0 < 810 ? 810 - nm0 : 2250 - nm0); return true;
     }

private:
   static double Ewm(const double &r[], const int n, const int span, const bool square)
     {
      double a = 1.0 - 2.0 / (span + 1.0), w = 1, s = 0, d = 0; for(int i = n - 1; i >= 0 && w > 1e-12; i--) { s += w * (square ? r[i] * r[i] : r[i]); d += w; w *= a; } return s / d;
     }
   void Ou(const SFbBars &m1, const long t)                                                // the last 96 closed quarter hours: how far from their mean, and how fast they return to it
     {
      double c[97]; int g = 0; long cur = -1; for(int i = m1.n - 1; i >= 0 && g < 97; i--) { long q = m1.t[i] - m1.t[i] % 900; if(q + 900 > t || q == cur) continue; cur = q; c[g] = MathLog(m1.c[i]); g++; }
      if(g < 97) { Put("p_ou_z", FB_NA); Put("p_ou_half", FB_NA); return; } double sx = 0, sy = 0, xy = 0, xx = 0, yy = 0, b0 = c[0]; for(int i = 0; i < 96; i++) { double y = c[i] - b0, x1 = c[i + 1] - b0; sx += x1; sy += y; xy += x1 * y; xx += x1 * x1; yy += y * y; }
      double cov = xy / 96 - sx / 96 * sy / 96, var = xx / 96 - sx / 96 * sx / 96, b = MathMin(0.9999, MathMax(0.01, cov / MathMax(var, 1e-14))), sd = MathSqrt(MathMax(0.0, (yy - sy * sy / 96) / 95)); Put("p_ou_z", (0.0 - sy / 96) / MathMax(sd, 1e-7)); Put("p_ou_half", MathLog(0.5) / MathLog(b) / 4.0);
     }
   void Trend(const SFbBars &d1)                                                           // Forecast-to-Fill: the slope of a slow average of daily closes, against its own history since 2009 (HF_TREND_*, HalfCuts.mqh)
     {
      int n = d1.n; double e = MathLog(d1.c[0]), was = e; for(int i = 1; i < n; i++) { was = e; e += 0.06 * (MathLog(d1.c[i]) - e); } double v = e - was, z = MathMax(-3.0, MathMin(3.0, (v - HF_TREND_MEAN) / HF_TREND_SD)); Put("p_bull", 0.6 * (z + 3) / 6 + 0.4 * (d1.c[n - 1] > d1.c[n - 51] ? 1.0 : 0.0)); Put("p_slope", (v > 0 ? 1.0 : v < 0 ? -1.0 : 0.0) * MathAbs(z));
     }
   void Skew(const SFbBars &m1, const double &r[], const long t)
     {
      double s2 = 0, s3 = 0, s = 0; int g = 0; long cur = -1; for(int i = m1.n - 1; i >= 0; i--)
        {
         long q = m1.t[i] - m1.t[i] % 300; if(q + 300 > t) continue; if(q != cur) { if(cur >= 0) { s2 += s * s; s3 += s * s * s; g++; if(g == 1380) break; } s = 0; cur = q; } s += r[i];
        }
      Put("p_skew", g < 1380 ? FB_NA : MathSqrt(1380.0) * s3 / MathMax(s2 * MathSqrt(s2), 1e-14));
     }
   void Day(const SFbBars &m1, const long t)                                               // the move since the last settlement (13:30 New York = 20:30 here)
     {
      long today = t - t % 86400, from = today; if(t - today < 73800) from = today - 86400; int i = m1.n - 1; while(i >= 0 && (m1.t[i] - m1.t[i] % 86400 > from || m1.t[i] % 86400 >= 73800)) i--; Put("p_day", i < 0 ? FB_NA : (MathLog(m1.c[m1.n - 1]) - MathLog(m1.c[i])) * 100.0);
     }
  };

// the value as the trade's side sees it
double PaperSide(CPapers &q, const string name, const int side)
  {
   if(name == "p_bull_side") { double b = q.Of("p_bull"); return side > 0 ? b : 1.0 - b; } double v = q.Of(name); if(v <= -1e299 || side > 0) return v;
   return StringFind("|p_burst_5|p_burst_30|p_ou_z|p_slope|p_rev_z|p_rev_vix|p_jump|p_skew|p_day|", "|" + name + "|") >= 0 ? -v : v;
  }
#endif
