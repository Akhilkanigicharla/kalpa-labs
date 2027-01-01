// A651 (1 Jan 2027): just enough of MetaTrader 5 in C++ to run KalpaGold4 and KalpaExtra, unchanged, over 1-minute prices: bars, orders, stops, history, global variables.
// Each minute is played as open, then low and high (the nearer end of the move last), then close. Stops and waiting orders fill at their own price, or at the open when gold jumped over them.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <map>
#include <string>
#include <unordered_map>
#include <vector>
typedef long long datetime;
#define ulong unsigned long long

 typedef unsigned int uint; typedef unsigned char uchar;
struct string : std::string { string() {} string(const char* s) : std::string(s) {} string(const std::string& s) : std::string(s) {} template <class N, class = typename std::enable_if<std::is_arithmetic<N>::value>::type> explicit string(N v) : std::string(std::to_string(v)) {} };
inline string operator+(const string& a, const string& b) { std::string r(a); r += b; return string(r); }
inline string operator+(const string& a, const char* b) { std::string r(a); r += b; return string(r); }
inline string operator+(const char* a, const string& b) { std::string r(a); r += b; return string(r); }
enum ENUM_TIMEFRAMES { PERIOD_M1, PERIOD_M5, PERIOD_M15, PERIOD_M30, PERIOD_H1, PERIOD_H4, PERIOD_D1, PERIOD_W1, NTF };
enum { MODE_HIGH, MODE_LOW, INIT_SUCCEEDED = 0, INIT_FAILED, INIT_PARAMETERS_INCORRECT, ACCOUNT_TRADE_MODE, ACCOUNT_MARGIN_MODE, ACCOUNT_TRADE_MODE_DEMO = 0, ACCOUNT_MARGIN_MODE_RETAIL_HEDGING = 2, ACCOUNT_EQUITY, ACCOUNT_LOGIN, ACCOUNT_BALANCE, SYMBOL_ASK, SYMBOL_BID, SYMBOL_TRADE_TICK_SIZE, SYMBOL_TRADE_TICK_VALUE, SYMBOL_TRADE_TICK_VALUE_LOSS, SYMBOL_VOLUME_STEP, SYMBOL_VOLUME_MIN, SYMBOL_TRADE_STOPS_LEVEL,
       POSITION_SYMBOL, POSITION_MAGIC, POSITION_TYPE, POSITION_TYPE_BUY = 0, POSITION_TYPE_SELL = 1, POSITION_PRICE_OPEN = 100, POSITION_SL, POSITION_TP, POSITION_VOLUME, POSITION_PROFIT, POSITION_SWAP, POSITION_TIME, POSITION_COMMENT, ORDER_SYMBOL, ORDER_MAGIC, ORDER_PRICE_OPEN, ORDER_SL, ORDER_VOLUME_CURRENT, ORDER_TIME_GTC,
       DEAL_MAGIC, DEAL_ENTRY, DEAL_ENTRY_IN = 0, DEAL_ENTRY_OUT = 1, DEAL_PROFIT = 200, DEAL_SWAP, DEAL_COMMISSION, DEAL_POSITION_ID, TRADE_RETCODE_DONE = 10009, TRADE_RETCODE_DONE_PARTIAL = 10010, FILE_READ = 1, FILE_WRITE = 2, FILE_TXT = 4, FILE_ANSI = 8, FILE_SHARE_READ = 16, FILE_SHARE_WRITE = 32, INVALID_HANDLE = -1, TIME_DATE = 1, TIME_MINUTES = 2, TIME_SECONDS = 4 };
template <class X> struct Arr : std::vector<X> { Arr() {} template <size_t N> Arr(const X (&a)[N]) : std::vector<X>(a, a + N) {} }; template <class X> inline int ArrayResize(Arr<X>& a, int n) { a.resize(n); return n; } template <class X> inline int ArraySize(const Arr<X>& a) { return (int)a.size(); } template <class X, size_t N> inline int ArraySize(const X (&)[N]) { return (int)N; }
struct MqlRates { datetime time; double open, high, low, close; long long tick_volume; int spread = 0; };
struct MqlDateTime { int year, mon, day, hour, min, sec, day_of_week, day_of_year; };
static const string _Symbol = "XAUUSD"; static const int _Digits = 2; static const double _Point = 0.01;

inline void TimeToStruct(datetime t, MqlDateTime& x) { long long z = t / 86400, r = t % 86400; x.hour = r / 3600; x.min = r / 60 % 60; x.sec = r % 60; x.day_of_week = (z + 4) % 7; z += 719468; long long era = z / 146097; unsigned doe = z - era * 146097, yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365, doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153; x.day = doy - (153 * mp + 2) / 5 + 1; x.mon = mp < 10 ? mp + 3 : mp - 9; x.year = yoe + era * 400 + (x.mon <= 2); }

namespace sh {
struct Bar { datetime t; double o, h, l, c, v = 0; };
struct Pos { ulong k; long long m; int side; double e, sl, tp, v, sl0, cost; datetime t; string c; };
struct Deal { datetime t; long long m; int entry; double p, sw; ulong k; };
static std::vector<Bar> B[NTF]; static std::vector<double> spv; static size_t cur[NTF]; static Bar run_[NTF]; static double bid, ask, bal = 9777; static datetime now; static ulong next = 1;
static std::vector<Pos> P, W; static std::vector<Deal> D; static size_t d0, d1; static Pos* sel; static FILE* out; static std::vector<std::pair<datetime, string>> gate; static bool read_; static long long nlog; static double SWL = 12.60, SWS = 4.60, EXTRA = 0.20; static std::map<string, long long> why, said; static std::vector<std::pair<datetime, string>> slow; static std::map<std::string, std::vector<std::pair<datetime, double>>> fx; static std::map<int, std::vector<double>> years; static int file;
static const int SEC[NTF] = {60, 300, 900, 1800, 3600, 14400, 86400, 604800};
inline datetime st(int t, datetime x) { if(t == PERIOD_W1) { long long n = x / 86400; return (n - (n + 4) % 7) * 86400; } return x - x % SEC[t]; }
inline const Bar& b(int t, int i) { static Bar z{0, 0, 0, 0, 0}; if(i == 0) return run_[t]; if(i < 0 || (size_t)i > cur[t]) return z; return B[t][cur[t] - i]; }
inline double fees(const Pos& p, datetime x) { long long a = p.t / 86400, z = x / 86400; int n = 0; for(long long q = a; q < z; q++) { int w = (int)((q + 4) % 7); n += w == 0 || w == 6 ? 0 : w == 3 ? 3 : 1; } return -n * (p.side > 0 ? SWL : SWS) * p.v; }
inline double prof(const Pos& p, double px) { return p.side * (px - p.e) * p.v * 100; }
inline double eq() { double e = bal; for(auto& p : P) e += prof(p, p.side > 0 ? bid : ask) + fees(p, now); return e; }
inline void shut(size_t i, double px, const char* how) { Pos p = P[i]; double g = prof(p, px), f = fees(p, now), x = -EXTRA * p.v * 100; bal += g + f + x; D.push_back({now, p.m, DEAL_ENTRY_OUT, g, f, p.k}); fprintf(out, "%lld,%lld,%lld,%d,%.2f,%.2f,%.2f,%.2f,%s,%s,%.2f\n", p.m, (long long)p.t, (long long)now, p.side, p.e, p.sl0, px, g + f + x, how, p.c.c_str(), p.v); P.erase(P.begin() + i); sel = nullptr; }
inline ulong in(long long m, int side, double px, double sl, double tp, double v, const string& c) { P.push_back({next, m, side, px, sl, tp, v, sl, 0, now, c}); D.push_back({now, m, DEAL_ENTRY_IN, 0, 0, next}); sel = nullptr; return next++; }
// the price walks from where it is to x; whatever lies on the way happens first, nearest first
inline void walk(double x, double sp, bool jump)
  {
   while(true)
     {
      double bst = 1e18; int kind = 0; size_t at = 0; double px = 0;
      for(size_t i = 0; i < P.size(); i++) { Pos& p = P[i]; double off = p.side > 0 ? 0 : sp, n = x + off, o = bid + off; if(p.sl > 0 && p.side * (n - p.sl) <= 0) { double d = std::fabs(o - p.sl); if(p.side * (o - p.sl) <= 0) d = 0; if(d < bst) { bst = d; kind = 1; at = i; px = jump || d == 0 ? (p.side > 0 ? std::min(n, p.sl) : std::max(n, p.sl)) : p.sl; } } else if(p.tp > 0 && p.side * (n - p.tp) >= 0) { double d = std::fabs(o - p.tp); if(d < bst) { bst = d; kind = 2; at = i; px = p.tp; } } }
      for(size_t i = 0; i < W.size(); i++) { Pos& p = W[i]; double off = p.side > 0 ? sp : 0, n = x + off; bool stop = p.cost > 0; if(stop ? p.side * (n - p.e) >= 0 : p.side * (n - p.e) <= 0) { double d = std::fabs(bid + off - p.e); if(d < bst) { bst = d; kind = 3; at = i; px = jump && stop ? n : p.e; } } }
      if(!kind) break; if(kind == 3) { Pos p = W[at]; W.erase(W.begin() + at); if(!jump) bid = px - (p.side > 0 ? sp : 0); in(p.m, p.side, px, p.sl, p.tp, p.v, p.c); } else { Pos& p = P[at]; if(!jump) bid = px - (p.side > 0 ? 0 : sp); shut(at, px, kind == 1 ? "stop" : "goal"); }
     }
   bid = x; ask = x + sp;
  }
template <class X> inline X arg(X v) { return v; } inline const char* arg(const string& s) { return s.c_str(); }
}
inline datetime iTime(const string&, int t, int i) { return sh::b(t, i).t; } inline double iOpen(const string&, int t, int i) { return sh::b(t, i).o; } inline double iHigh(const string&, int t, int i) { return sh::b(t, i).h; } inline double iLow(const string&, int t, int i) { return sh::b(t, i).l; } inline double iClose(const string&, int t, int i) { return sh::b(t, i).c; }
inline int Bars(const string&, int t) { return (int)sh::cur[t] + 1; } inline int PeriodSeconds(int t) { return sh::SEC[t]; }
inline int iHighest(const string&, int t, int, int n, int f) { int k = f; for(int i = f + 1; i < f + n; i++) if(sh::b(t, i).h > sh::b(t, k).h) k = i; return k; }
inline int iLowest(const string&, int t, int, int n, int f) { int k = f; for(int i = f + 1; i < f + n; i++) { double z = sh::b(t, i).l; if(z > 0 && z < sh::b(t, k).l) k = i; } return k; }
inline int iBarShift(const string&, int t, datetime x, bool) { if(x >= sh::run_[t].t) return 0; auto& v = sh::B[t]; size_t lo = 0, hi = sh::cur[t], back = std::max<long long>(0, (sh::run_[t].t - x) / sh::SEC[t] + 2); if(hi > back) lo = hi - back; auto it = std::upper_bound(v.begin() + lo, v.begin() + hi, x, [](datetime a, const sh::Bar& b) { return a < b.t; }); if(it == v.begin()) return (int)sh::cur[t]; return (int)(sh::cur[t] - (it - v.begin() - 1)); }
inline datetime TimeCurrent() { return sh::now; }
inline double MathMax(double a, double b) { return a > b ? a : b; } inline double MathMin(double a, double b) { return a < b ? a : b; } inline int MathMax(int a, int b) { return a > b ? a : b; } inline int MathMin(int a, int b) { return a < b ? a : b; } template <class A, class B> inline double MathMax(A a, B b) { return a > b ? a : b; } template <class A, class B> inline double MathMin(A a, B b) { return a < b ? a : b; } inline double MathAbs(double a) { return std::fabs(a); } inline double MathFloor(double a) { return std::floor(a); } inline double MathRound(double a) { return std::round(a); } inline double MathSqrt(double a) { return std::sqrt(a); } inline double MathLog(double a) { return std::log(a); } inline double MathExp(double a) { return std::exp(a); } inline long long MathMax(long long a, long long b) { return a > b ? a : b; }
inline double NormalizeDouble(double x, int n) { double q = std::pow(10, n); return std::round(x * q) / q; }
inline double SymbolInfoDouble(const string&, int w) { switch(w) { case SYMBOL_ASK: return sh::ask; case SYMBOL_BID: return sh::bid; case SYMBOL_TRADE_TICK_SIZE: return .01; case SYMBOL_TRADE_TICK_VALUE: case SYMBOL_TRADE_TICK_VALUE_LOSS: return 1; default: return .01; } } inline long long SymbolInfoInteger(const string&, int) { return 0; }
inline void Sleep(int) {}
inline double AccountInfoDouble(int w) { return w == ACCOUNT_BALANCE ? sh::bal : sh::eq(); } inline long long AccountInfoInteger(int w) { return w == ACCOUNT_TRADE_MODE ? 0 : 2; }
inline int PositionsTotal() { return (int)sh::P.size(); } inline ulong PositionGetTicket(int i) { sh::sel = &sh::P[i]; return sh::sel->k; } inline bool PositionSelectByTicket(ulong k) { for(auto& p : sh::P) if(p.k == k) { sh::sel = &p; return true; } return false; }
inline string PositionGetString(int w) { return w == POSITION_COMMENT ? sh::sel->c : _Symbol; } inline long long PositionGetInteger(int w) { return w == POSITION_MAGIC ? sh::sel->m : w == POSITION_TYPE ? (sh::sel->side > 0 ? 0 : 1) : sh::sel->t; }
inline double PositionGetDouble(int w) { auto& p = *sh::sel; switch(w) { case POSITION_PRICE_OPEN: return p.e; case POSITION_SL: return p.sl; case POSITION_TP: return p.tp; case POSITION_VOLUME: return p.v; case POSITION_PROFIT: return sh::prof(p, p.side > 0 ? sh::bid : sh::ask); default: return sh::fees(p, sh::now); } }
static sh::Pos* osel; inline int OrdersTotal() { return (int)sh::W.size(); } inline ulong OrderGetTicket(int i) { osel = &sh::W[i]; return osel->k; } inline string OrderGetString(int) { return _Symbol; } inline long long OrderGetInteger(int) { return osel->m; } inline double OrderGetDouble(int w) { return w == ORDER_SL ? osel->sl : w == ORDER_PRICE_OPEN ? osel->e : osel->v; }
inline bool HistorySelect(datetime a, datetime b) { auto& D = sh::D; sh::d0 = std::lower_bound(D.begin(), D.end(), a, [](const sh::Deal& x, datetime t) { return x.t < t; }) - D.begin(); sh::d1 = D.size(); return true; } inline int HistoryDealsTotal() { return (int)(sh::d1 - sh::d0); } inline ulong HistoryDealGetTicket(int i) { return sh::d0 + i + 1; }
inline long long HistoryDealGetInteger(ulong k, int w) { auto& d = sh::D[k - 1]; return w == DEAL_MAGIC ? d.m : w == DEAL_POSITION_ID ? (long long)d.k : d.entry; } inline double HistoryDealGetDouble(ulong k, int w) { auto& d = sh::D[k - 1]; return w == DEAL_PROFIT ? d.p : w == DEAL_SWAP ? d.sw : 0; }
static std::unordered_map<std::string, size_t> gvi; static std::vector<std::pair<string, double>> gvv;
inline bool GlobalVariableCheck(const string& n) { return gvi.count(n) > 0; } inline double GlobalVariableGet(const string& n) { auto i = gvi.find(n); return i == gvi.end() ? 0 : gvv[i->second].second; } inline bool GlobalVariableSet(const string& n, double v) { auto i = gvi.find(n); if(i == gvi.end()) { gvi[n] = gvv.size(); gvv.push_back({n, v}); } else gvv[i->second].second = v; return true; }
inline bool GlobalVariableDel(const string& n) { auto i = gvi.find(n); if(i == gvi.end()) return false; size_t k = i->second; gvi.erase(i); if(k + 1 < gvv.size()) { gvv[k] = gvv.back(); gvi[gvv[k].first] = k; } gvv.pop_back(); return true; } inline int GlobalVariablesTotal() { return (int)gvv.size(); } inline string GlobalVariableName(int i) { return gvv[i].first; } inline void GlobalVariablesFlush() {}
static FILE* bf_ = nullptr; static long bl_ = 0; enum { FILE_BIN = 64, INT_VALUE = 4, FILE_MODIFY_DATE = 7, FILE_SIZE = 8 };
// brain files of the weekend relearn, in the folder KALPA_FILES
inline std::string binf(const string& n) { const char* d = getenv("KALPA_FILES"); if(!d || n.find(".bin") == std::string::npos) return ""; std::string p = std::string(d) + "/" + n; FILE* f = fopen(p.c_str(), "rb"); if(!f) return ""; fclose(f); return p; }
inline long long FileGetInteger(const string&, int) { return 1; } inline int FileReadInteger(int, int) { int v = 0; if(bf_ && fread(&v, 4, 1, bf_) != 1) v = 0; return v; } inline long long FileReadLong(int) { long long v = 0; if(fread(&v, 8, 1, bf_) != 1) v = 0; return v; } inline double FileReadDouble(int) { double v = 0; if(fread(&v, 8, 1, bf_) != 1) v = NAN; return v; }
inline int StringGetCharacter(const string& s, int i) { return (unsigned char)s[i]; } inline bool MathIsValidNumber(double x) { return std::isfinite(x); } template <class X> inline void ArrayCopy(Arr<X>& a, const Arr<X>& b) { a = b; }
inline int FileOpen(const string& n, int) { std::string bn = binf(n); if(!bn.empty()) { bf_ = fopen(bn.c_str(), "rb"); fseek(bf_, 0, SEEK_END); bl_ = ftell(bf_); fseek(bf_, 0, SEEK_SET); return 9; } sh::file = n.find("gate") != std::string::npos ? 1 : n.find("market") != std::string::npos ? 3 : 2; sh::read_ = false; return sh::file == 2 ? 2 : (sh::file == 1 ? sh::gate : sh::slow).empty() ? -1 : sh::file; } inline void FileClose(int h) { if(h == 9 && bf_) { fclose(bf_); bf_ = nullptr; } } inline bool FileIsExist(const string& n) { return !binf(n).empty(); } inline bool FileIsEnding(int h) { if(h == 9) return ftell(bf_) >= bl_; return sh::read_; } inline void FileSeek(int h, int at, int from) { if(h == 9) fseek(bf_, at, from); } inline unsigned long long FileSize(int h) { return h == 9 ? bl_ : 0; } static const int SEEK_END_ = 2;
inline datetime TimeGMT() { long long y = sh::now / 86400, n = y; MqlDateTime x; TimeToStruct(sh::now, x); int w = x.day_of_week, first = ((w - (x.day - 1)) % 7 + 7) % 7, sun1 = 1 + (7 - first) % 7; bool dst = x.mon > 3 && x.mon < 11; if(x.mon == 3) dst = x.day > sun1 + 7 || (x.day == sun1 + 7 && x.hour >= 9); if(x.mon == 11) dst = x.day < sun1 || (x.day == sun1 && x.hour < 9); return sh::now - (dst ? 3 : 2) * 3600; }
inline string FileReadString(int h) { sh::read_ = true; auto& g = h == 1 ? sh::gate : sh::slow; datetime t = sh::now; auto it = std::upper_bound(g.begin(), g.end(), t, [](datetime a, const std::pair<datetime, string>& b) { return a < b.first; }); return it == g.begin() ? string("") : (--it)->second; }
inline int CopyRates(const string& sym, int t, datetime last, int n, Arr<MqlRates>& r)
  {
   r.clear(); if(sym == _Symbol) { int i = 0; while(sh::b(t, i).t > last) i++; int a = std::min<long long>(n, (long long)sh::cur[t] - i + 1); r.resize(a); for(int k = 0; k < a; k++) { const sh::Bar& q = i + k == 0 ? sh::run_[t] : sh::B[t][sh::cur[t] - i - k]; r[a - 1 - k] = {q.t, q.o, q.h, q.l, q.c, (long long)q.v}; } return a; }
   auto& v = sh::fx[sym]; auto it = std::upper_bound(v.begin(), v.end(), last, [](datetime a, const std::pair<datetime, double>& b) { return a < b.first; }); int a = std::min<long long>(n, it - v.begin()); r.resize(a); for(int k = 0; k < a; k++) { auto& q = *(it - a + k); r[k] = {q.first, q.second, q.second, q.second, q.second, 0}; } return a;
  }
inline bool SymbolSelect(const string&, bool) { return true; } inline double year_value(int k) { MqlDateTime x; TimeToStruct(sh::now, x); auto i = sh::years.find(x.year); return i == sh::years.end() ? (k == 4 ? 0.01 : k == 5 ? -1e9 : k == 6 ? 1e9 : 0) : i->second[k]; } inline int year_model() { MqlDateTime x; TimeToStruct(sh::now, x); return std::max(0, x.year - 2013); }
inline void FileWriteString(int, const string& s) { sh::nlog++; static FILE* lg = getenv("KALPA_LOG") ? fopen(getenv("KALPA_LOG"), "w") : nullptr; if(lg) fputs(s.c_str(), lg); { size_t q = s.find("brain"); if(q != std::string::npos) sh::said[string(s.substr(q, 10))]++; } if(s.find("NOT TAKEN") != std::string::npos) { size_t k = s.rfind(';'); sh::why[string(s.substr(k + 1, 24))]++; } }
inline int StringFind(const string& a, const string& b) { size_t k = a.find(b); return k == std::string::npos ? -1 : (int)k; } inline int StringLen(const string& s) { return (int)s.size(); } inline string StringSubstr(const string& s, int a, int n = -1) { return string(s.substr(a, n < 0 ? std::string::npos : n)); } inline long long StringToInteger(const string& s) { return atoll(s.c_str()); } inline double StringToDouble(const string& s) { return atof(s.c_str()); } inline string IntegerToString(long long v) { return string(std::to_string(v)); }
inline int StringSplit(const string& s, char c, Arr<string>& f) { f.clear(); size_t a = 0, k; while((k = s.find(c, a)) != std::string::npos) { f.push_back(string(s.substr(a, k - a))); a = k + 1; } f.push_back(string(s.substr(a))); return (int)f.size(); }
inline datetime StringToTime(const string& s) { int y = 0, m = 0, d = 0, H = 0, M = 0; sscanf(s.c_str(), "%d.%d.%d %d:%d", &y, &m, &d, &H, &M); y -= m <= 2; long long era = y / 400; unsigned yoe = y - era * 400, doy = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1, doe = yoe * 365 + yoe / 4 - yoe / 100 + doy; return (era * 146097 + (long long)doe - 719468) * 86400 + H * 3600 + M * 60; } inline string TimeToString(datetime, int = 0) { return "t"; }
template <class... A> inline string StringFormat(const char* f, A... a) { char z[512]; snprintf(z, sizeof z, f, sh::arg(a)...); return string(z); } template <class... A> inline void Print(A...) {} template <class... A> inline void PrintFormat(A...) {} template <class... A> inline void Alert(A...) {}
template <class X, size_t N> inline void ArrayInitialize(X (&a)[N], X v) { for(auto& z : a) z = v; } template <size_t N> inline void ArrayInitialize(double (&a)[N], int v) { for(auto& z : a) z = v; }
struct CTrade
  {
   long long m = 0; double px = 0; void SetExpertMagicNumber(long long x) { m = x; } void SetDeviationInPoints(int) {} void SetTypeFillingBySymbol(const string&) {} int ResultRetcode() { return TRADE_RETCODE_DONE; } string ResultRetcodeDescription() { return ""; } double ResultPrice() { return px; }
   bool go(int s, double v, double sl, double tp, const string& c) { px = s > 0 ? sh::ask : sh::bid; sh::in(m, s, px, sl, tp, v, c); return true; } bool Buy(double v, const string&, double, double sl, double tp, const string& c) { return go(1, v, sl, tp, c); } bool Sell(double v, const string&, double, double sl, double tp, const string& c) { return go(-1, v, sl, tp, c); }
   bool wait(int s, double v, double p, double sl, double tp, const string& c, bool stop) { sh::W.push_back({sh::next++, m, s, p, sl, tp, v, sl, stop ? 1. : 0., sh::now, c}); return true; }
   bool BuyStop(double v, double p, const string&, double sl, double tp, int, int, const string& c) { return wait(1, v, p, sl, tp, c, true); } bool SellStop(double v, double p, const string&, double sl, double tp, int, int, const string& c) { return wait(-1, v, p, sl, tp, c, true); } bool BuyLimit(double v, double p, const string&, double sl, double tp, int, int, const string& c) { return wait(1, v, p, sl, tp, c, false); } bool SellLimit(double v, double p, const string&, double sl, double tp, int, int, const string& c) { return wait(-1, v, p, sl, tp, c, false); }
   bool OrderDelete(ulong k) { for(size_t i = 0; i < sh::W.size(); i++) if(sh::W[i].k == k) { sh::W.erase(sh::W.begin() + i); return true; } return false; } bool PositionModify(ulong k, double sl, double tp) { for(auto& p : sh::P) if(p.k == k) { p.sl = sl; p.tp = tp; return true; } return false; }
   bool PositionClose(ulong k) { static const char* no = getenv("KALPA_REFUSE"); static long asked = 0; if(no && ++asked % atol(no) != 0) return false;      /* a broker that refuses most closes, for tests */ for(size_t i = 0; i < sh::P.size(); i++) if(sh::P[i].k == k) { sh::shut(i, sh::P[i].side > 0 ? sh::bid : sh::ask, "own exit"); return true; } return false; }
  };
// what only KalpaOne asks for: margin is never short here, the timer never runs
enum { ACCOUNT_MARGIN_FREE = 900, ORDER_TYPE_BUY = 0, ORDER_TYPE_SELL = 1, TERMINAL_NOTIFICATIONS_ENABLED, TERMINAL_CONNECTED, TERMINAL_TRADE_ALLOWED, MQL_TRADE_ALLOWED, SYMBOL_TIME = 901, DEAL_SYMBOL, DEAL_TYPE, DEAL_TYPE_BUY = 0, DEAL_TIME = 905, DEAL_VOLUME, DEAL_PRICE }; enum ENUM_DAY_OF_WEEK { SUNDAY };
inline bool OrderCalcMargin(int, const string&, double, double, double& m) { m = 0; return true; } inline int TerminalInfoInteger(int) { return 1; } inline int MQLInfoInteger(int) { return 1; } inline bool SendNotification(const string&) { return true; } inline long long ChartID() { return 1; } inline datetime TimeLocal() { return sh::now; } inline datetime TimeTradeServer() { return sh::now; }
inline bool SymbolInfoSessionTrade(const string&, ENUM_DAY_OF_WEEK, uint, datetime&, datetime&) { return false; } inline void EventSetTimer(int) {} inline void EventKillTimer() {} inline string HistoryDealGetString(ulong, int) { return _Symbol; } inline int StringReplace(string&, const char*, const char*) { return 0; }
static const double EMPTY_VALUE = 1.7976931348623157e308;
enum { MQL_TESTER = 906 }; inline void ExpertRemove() {}
