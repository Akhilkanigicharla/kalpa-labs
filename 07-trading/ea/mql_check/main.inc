int main(int n, char** v)
  {
   FILE* f = fopen(v[1], "rb"); double r[7]; std::vector<sh::Bar> m; while(fread(r, 8, 7, f) == 7) { m.push_back({(datetime)r[0], r[1], r[2], r[3], r[4], r[6]}); sh::spv.push_back(r[5]); } fclose(f); f = fopen(v[2], "r"); char z[256]; while(f && fgets(z, 256, f)) { string s(z); if(s.size() > 10) { s.erase(s.find_last_not_of("\r\n") + 1); sh::gate.push_back({StringToTime(s), s}); } } sh::out = fopen(v[3], "w"); if(n > 4) sh::bal = atof(v[4]);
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
      for(int k = 0; k < 4; k++)
        {
         sh::now = b.t + k * 15; if(k == 0) for(int t = 0; t < NTF; t++) { datetime s = sh::st(t, b.t); if(sh::run_[t].t != s) { sh::cur[t]++; sh::run_[t] = {s, b.o, b.o, b.o, b.o}; } }
         if(i == 0 && k == 0) { sh::bid = p[0]; sh::ask = p[0] + sh::spv[0]; } sh::walk(p[k], sh::spv[i], k == 0); for(int t = 0; t < NTF; t++) { auto& x = sh::run_[t]; x.h = std::max(x.h, p[k]); x.l = std::min(x.l, p[k]); x.c = p[k]; }
         if(!on) { if(i < 1) continue; if(OnInit() != INIT_SUCCEEDED) return 3; on = true; } static const long long from = getenv("KALPA_FROM") ? atoll(getenv("KALPA_FROM")) : 0; if(b.t >= from) OnTick(); for(auto& q : sh::P) if(q.sl <= 0 || q.side * (q.e - q.sl0) <= 0) errs++;
        }
     }
   fclose(sh::out); printf("END balance %.0f, still open %zu, log lines %lld, trades without a proper stop %lld\n", sh::bal, sh::P.size(), sh::nlog, errs); for(auto& w : sh::why) printf("NOT TAKEN %s: %lld\n", w.first.c_str(), w.second); for(auto& w : sh::said) printf("SAID %s: %lld\n", w.first.c_str(), w.second); return 0;
  }
