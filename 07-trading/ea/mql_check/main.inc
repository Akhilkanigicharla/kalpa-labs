// a restart in the middle of a run: the broker's side (trades, orders, history, balance) and the terminal's global variables stay, everything the bot kept in memory is gone
template <class X> inline void put(FILE* f, const X& x) { fwrite(&x, sizeof x, 1, f); } template <class X> inline void got(FILE* f, X& x) { if(fread(&x, sizeof x, 1, f) != 1) exit(4); }
inline void puts_(FILE* f, const string& s) { put(f, s.size()); fwrite(s.data(), 1, s.size(), f); } inline string gots(FILE* f) { size_t n; got(f, n); std::string s(n, ' '); if(n && fread(&s[0], 1, n, f) != n) exit(4); return string(s); }
inline void keep(FILE* f, std::vector<sh::Pos>& v, bool w) { size_t n = v.size(); if(w) put(f, n); else { got(f, n); v.resize(n); } for(auto& p : v) { if(w) { put(f, p.k); put(f, p.m); put(f, p.side); put(f, p.e); put(f, p.sl); put(f, p.tp); put(f, p.v); put(f, p.sl0); put(f, p.cost); put(f, p.t); puts_(f, p.c); } else { got(f, p.k); got(f, p.m); got(f, p.side); got(f, p.e); got(f, p.sl); got(f, p.tp); got(f, p.v); got(f, p.sl0); got(f, p.cost); got(f, p.t); p.c = gots(f); } } }
inline void state(const char* path, bool w)
  {
   FILE* f = fopen(path, w ? "wb" : "rb"); if(!f) exit(4); if(w) { put(f, sh::bal); put(f, sh::next); } else { got(f, sh::bal); got(f, sh::next); } keep(f, sh::P, w); keep(f, sh::W, w);
   size_t n = sh::D.size(), g = gvv.size(); if(w) { put(f, n); for(auto& d : sh::D) put(f, d); put(f, g); for(auto& x : gvv) { puts_(f, x.first); put(f, x.second); } } else { got(f, n); sh::D.resize(n); for(auto& d : sh::D) got(f, d); got(f, g); for(size_t i = 0; i < g; i++) { string s = gots(f); double x; got(f, x); GlobalVariableSet(s, x); } } fclose(f);
  }
void OnDeinit(const int) __attribute__((weak));
int main(int n, char** v)
  {
   FILE* f = fopen(v[1], "rb"); double r[7]; std::vector<sh::Bar> m; while(fread(r, 8, 7, f) == 7) { m.push_back({(datetime)r[0], r[1], r[2], r[3], r[4], r[6]}); sh::spv.push_back(r[5]); } fclose(f); f = fopen(v[2], "r"); char z[256]; while(f && fgets(z, 256, f)) { string s(z); if(s.size() > 10) { s.erase(s.find_last_not_of("\r\n") + 1); sh::gate.push_back({StringToTime(s), s}); } } const char *rs = getenv("KALPA_RESUME"), *sp = getenv("KALPA_STOP"), *sf = getenv("KALPA_STATE"); const long long r0 = rs ? atoll(rs) : 0, s0 = sp ? atoll(sp) : 0; sh::out = fopen(v[3], rs ? "a" : "w"); if(n > 4) sh::bal = atof(v[4]);
   if(n > 5)
     {
      // the slow numbers: known from this hour of the broker's clock; the stamp inside the line is London's, as the server writes it
      string d(v[5]); if((f = fopen((d + "/slow.csv").c_str(), "r"))) { while(fgets(z, 256, f)) { string s(z); s.erase(s.find_last_not_of("\r\n") + 1); datetime k = StringToTime(s); MqlDateTime g; TimeToStruct(k - 10800, g); char u[32]; snprintf(u, sizeof u, "%04d.%02d.%02d %02d:00", g.year, g.mon, g.day, g.hour); sh::slow.push_back({k, string(u) + s.substr(s.find(','))}); } fclose(f); } for(const char* q : {"EURUSD", "USDJPY", "XAGUSD"}) if((f = fopen((d + "/" + q + ".bin").c_str(), "rb"))) { double w[2]; while(fread(w, 8, 2, f) == 2) sh::fx[q].push_back({(datetime)w[0], w[1]}); fclose(f); }
      if((f = fopen((d + "/years.csv").c_str(), "r"))) { int y; double a[7]; while(fscanf(f, "%d,%lf,%lf,%lf,%lf,%lf,%lf,%lf", &y, a, a + 1, a + 2, a + 3, a + 4, a + 5, a + 6) == 8) sh::years[y] = std::vector<double>(a, a + 7); fclose(f); }
     }
   for(int t = 0; t < NTF; t++) for(auto& b : m) { datetime s = sh::st(t, b.t); auto& q = sh::B[t]; if(q.empty() || q.back().t != s) q.push_back({s, b.o, b.h, b.l, b.c, b.v}); else { auto& x = q.back(); x.h = std::max(x.h, b.h); x.l = std::min(x.l, b.l); x.c = b.c; x.v += b.v; } }
   for(int t = 0; t < NTF; t++) { sh::cur[t] = (size_t)-1; sh::run_[t].t = -1; } bool on = false; long long errs = 0;
   for(size_t i = 0; i < m.size(); i++)
     {
      auto& b = m[i]; double p[4] = {b.o, b.c >= b.o ? b.l : b.h, b.c >= b.o ? b.h : b.l, b.c};
      // A669: KALPA_FINE=n walks from one of the minute's four prices to the next in n steps while a trade is open; a market order then isn't always sent at the minute's very best price
      static const int fine = getenv("KALPA_FINE") ? atoi(getenv("KALPA_FINE")) : 1; const double p4[4] = {p[0], p[1], p[2], p[3]}; const int sub = sh::P.empty() ? 1 : fine;
      for(int k = 0; k < 4; k++) for(int q = k ? 1 : sub; q <= sub; q++)
        {
         if(k && sub > 1) p[k] = q == sub ? p4[k] : p4[k - 1] + (p4[k] - p4[k - 1]) * q / sub; sh::now = b.t + (k ? (k - 1) * 15 + 15 * q / sub : 0); if(k == 0) for(int t = 0; t < NTF; t++) { datetime s = sh::st(t, b.t); if(sh::run_[t].t != s) { sh::cur[t]++; sh::run_[t] = {s, b.o, b.o, b.o, b.o}; } }
         if(s0 && b.t >= s0) { if(OnDeinit) OnDeinit(0); state(sf, true); fclose(sh::out); printf("STOPPED\n"); return 0; } const bool past = b.t < r0; if((i == 0 && k == 0) || past) { sh::bid = p[k]; sh::ask = p[k] + sh::spv[i]; } if(!past) { if(rs && !on && k == 0) state(sf, false); sh::walk(p[k], sh::spv[i], k == 0); } for(int t = 0; t < NTF; t++) { auto& x = sh::run_[t]; x.h = std::max(x.h, p[k]); x.l = std::min(x.l, p[k]); x.c = p[k]; }
         if(past) continue; if(!on) { if(i < 1) continue; if(OnInit() != INIT_SUCCEEDED) return 3; on = true; } static const long long from = getenv("KALPA_FROM") ? atoll(getenv("KALPA_FROM")) : 0; if(b.t >= from) OnTick(); for(auto& q : sh::P) if(q.sl <= 0 || q.side * (q.e - q.sl0) <= 0) errs++;
        }
     }
   fclose(sh::out); printf("END balance %.0f, still open %zu, log lines %lld, trades without a proper stop %lld\n", sh::bal, sh::P.size(), sh::nlog, errs); for(auto& w : sh::why) printf("NOT TAKEN %s: %lld\n", w.first.c_str(), w.second); for(auto& w : sh::said) printf("SAID %s: %lld\n", w.first.c_str(), w.second); return 0;
  }
