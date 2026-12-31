//+------------------------------------------------------------------+
//| XAUUSD Institutional EA - final brain, the full input list (A593)|
//| File: Execution/CFinalBrainInputs.mqh                            |
//| Build() turns closed M1 and H1 bars plus the caller's context    |
//| into the brain's inputs, in the order they are Put(). The same   |
//| file is compiled with g++ for the training (research/fb_core.py).|
//+------------------------------------------------------------------+
#ifndef KALPA_FBINPUTS_MQH
#define KALPA_FBINPUTS_MQH

#include "CFinalBrainCore.mqh"

#define FB_M1  9000       // closed minutes the brain reads (about 6.5 trading days)
#define FB_H1  2000       // closed hours (about 87 trading days)

class CFbInputs : public CFbCore
{
   //--- ctx: 0 setup, 1-2 EURUSD 4h 24h, 3 USDJPY 24h, 4-5 silver 4h 24h, 6-7 VIX level and 5-day change, 8 10-year yield change,
   //    9-10 real yield level and change, 11-12 large-trader net position and 4-week change, 13 news tone, 14-15 hours since and
   //    to big US news, 16 losses in the last 3 trades, 17 this setup's last result, 18-19 average of the last 20 (setup, all)
   void Context(const double &ctx[])
   {
      string names[FB_CTX] = {"setup", "usd_eur4", "usd_eur24", "usd_jpy24", "xag_4", "xag_24", "vix", "vix_chg", "us10_chg", "real_yield", "real_chg",
                              "cot_net", "cot_chg", "news_tone", "news_since", "news_until", "own_loss3", "own_last", "own_setup20", "own_all20"};
      int sg[FB_CTX] = {0, 1, 1, 1, 1, 1, 0, 0, 1, 0, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0};          // 1 = turned to the trade's side
      for(int i = 0; i < FB_CTX; i++) Put(names[i], (ctx[i] <= -1e299) ? FB_NA : ((sg[i] == 1) ? side * ctx[i] : ctx[i]));
   }

   void Sessions(const SFbBars &m, const SFbBars &h, long day0, double ah, double adr)
   {
      int d0 = From(m, day0), n = m.n, dow = (int)((day0 / 86400 + 3) % 7);                    // Monday = 0
      Put("day_open", (d0 < n) ? S(p - m.o[d0], adr) : FB_NA);
      int w0 = From(h, day0 - dow * 86400); Put("week_open", (w0 < h.n) ? S(p - h.o[w0], adr) : FB_NA);
      int a0 = From(m, day0 + 3600), a1 = From(m, day0 + 10 * 3600), l1 = From(m, day0 + 11 * 3600);
      bool asia = (ti >= day0 + 10 * 3600 && a1 - a0 >= 120), lon = (ti >= day0 + 11 * 3600 && l1 - a1 >= 30);
      double hi = asia ? Hi(m, a0, a1) : 0.0, lo = asia ? Lo(m, a0, a1) : 0.0;
      Put("asia_pos", asia ? Pos(lo, hi) : FB_NA); Put("asia_width", asia ? Div(hi - lo, adr) : FB_NA);
      Put("london_hour", lon ? S(m.c[l1 - 1] - m.o[a1], ah) : FB_NA);
   }

   void Days(const SFbBars &d, double a15, const SFbBars &q, double &adr)
   {
      int n = d.n; double r5 = 0.0, r20 = 0.0, r60 = 0.0; int n60 = MathMin(60, n), below = 0;
      for(int i = n - n60; i < n; i++) { double r = d.h[i] - d.l[i]; r60 += r; if(i >= n - 20) r20 += r; if(i >= n - 5) r5 += r; }
      r5 /= 5.0; r20 /= 20.0; r60 /= n60; adr = r20;
      for(int i = n - n60; i < n; i++) if(d.h[i] - d.l[i] < r5) below++;
      Put("vol_day", r20 / p); Put("vol_wild", Div(r5, r60)); Put("vol_rank", (n >= 40) ? (double)below / n60 : FB_NA);
      double s = 0.0; int z = 0; for(int i = MathMax(14, q.n - 480); i < q.n; i++) { s += q.a[i]; z++; }
      Put("vol_expand", (z >= 200) ? a15 / (s / z) : FB_NA);
      Put("turtle20", (n >= 20) ? Pos(Lo(d, n - 20, n), Hi(d, n - 20, n)) : FB_NA); Put("turtle55", (n >= 55) ? Pos(Lo(d, n - 55, n), Hi(d, n - 55, n)) : FB_NA);
      Put("mom_5day", S(p - d.c[n - 5], adr)); Put("mom_20day", (n >= 21) ? S(p - d.c[n - 20], adr) : FB_NA);
      Put("yesterday", S(d.c[n - 1] - d.o[n - 1], d.h[n - 1] - d.l[n - 1])); Put("er_10day", (n >= 12) ? Effic(d, 10) : FB_NA);
   }

public:
   //--- false = not enough price history: the caller trades the normal lot. atr15 is handed back for the log.
   bool Build(const SFbBars &m1, const SFbBars &h1, const double &ctx[], int side_in, double dist, long t_entry)
   {
      k = 0; side = side_in; ti = t_entry;
      if(m1.n < 3000 || h1.n < 700 || dist <= 0.0 || side == 0) return false;
      int n = m1.n; p = m1.c[n - 1]; long day0 = ti - ti % 86400;
      SFbBars m5, q15, h, h4, d1; Resample(m1, 300, ti, m5); Resample(m1, 900, ti, q15); Resample(h1, 3600, ti, h); Resample(h1, 14400, ti, h4); Resample(h1, 86400, day0, d1);
      if(d1.n < 25 || h4.n < 60 || q15.n < 60 || h.n < 500) return false;
      double a15 = q15.a[q15.n - 1], ah = h.a[h.n - 1], adr = 0.0; if(a15 <= 0.0 || ah <= 0.0) return false;
      Context(ctx);
      long days = ti / 86400; int hour = (int)((ti % 86400) / 3600); Put("side", side); Put("hour", hour); Put("wday", (double)((days + 3) % 7)); Put("month", Month(days));
      Put("vol", a15 / p); Put("stopw", dist / a15); Put("cost", 0.20 / dist);
      Put("mom60", S(p - m1.c[n - 61], a15)); Put("mom240", S(p - m1.c[n - 241], a15)); Put("mom1440", S(p - m1.c[n - 1441], a15)); Put("rngpos", Pos(Lo(m1, n - 1440, n), Hi(m1, n - 1440, n)));
      OrderFlow(m1, day0, a15); Profile(m1, 1440, "vp1", ah); Profile(m1, 6900, "vp5", ah); VwapInputs(m1, day0, a15, ah);
      OrderBlocks(h); Gaps(h, 240, "fvg_h1"); Gaps(q15, 192, "fvg_m15"); Liquidity(h); Candle(h, "cd_h1"); Candle(q15, "cd_m15");
      Trend(m5, "ema_m5"); Trend(q15, "ema_m15"); Trend(h, "ema_h1"); Trend(h4, "ema_h4");
      Days(d1, a15, q15, adr); Sessions(m1, h, day0, ah, adr);
      Put("rsi_h1", Rsi(h)); Put("rsi_m5", Rsi(m5)); Put("z_h1", Zscore(h, 20)); Put("z_m15", Zscore(q15, 20)); Put("er_24h", Effic(h, 24)); Put("autocorr", AutoCorr(m5, 288));
      double lvl = MathFloor(p / 50.0) * 50.0; Put("round50", ((side > 0) ? lvl + 50.0 - p : p - lvl) / ah);
      return true;
   }

   static double Month(long days)                        // civil month from days since 1970
   { long z = days + 719468, e = z % 146097, y = (e - e / 1460 + e / 36524 - e / 146096) / 365, d = e - (365 * y + y / 4 - y / 100), q = (5 * d + 2) / 153; return (double)((q < 10) ? q + 3 : q - 9); }

   static double AutoCorr(const SFbBars &b, int len)      // do 5-minute moves carry on (+) or turn back (-)?
   {
      double s = 0.0, a = 0.0, z = 0.0; int f = b.n - len; if(f < 2) return FB_NA;
      for(int i = f; i < b.n; i++) s += MathLog(b.c[i] / b.c[i - 1]);
      s /= len;
      for(int i = f; i < b.n; i++) { double r = MathLog(b.c[i] / b.c[i - 1]) - s, r0 = MathLog(b.c[i - 1] / b.c[i - 2]) - s; a += r * r0; z += r * r; }
      return (z > 0.0) ? a / z : FB_NA;
   }
};

#endif // KALPA_FBINPUTS_MQH
