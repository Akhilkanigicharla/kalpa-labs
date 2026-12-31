// In-memory stand-in for Supabase REST + Meta Graph API, used only by tests.
module.exports = function installFake(seed) {
  Object.assign(process.env, { WA_VERIFY_TOKEN: "verify", WA_ACCESS_TOKEN: "x", WA_APP_SECRET: "appsecret", SUPABASE_URL: "https://fake.supabase.co", SUPABASE_SERVICE_ROLE_KEY: "k",
    TURNSTILE_SECRET_KEY: "ts-secret", TURNSTILE_SITE_KEY: "1x00000000000000000000AA" });
  const store = Object.assign({ clients: [], vault: [], consents: [], reminder_log: [], sessions: [], leads: [], messages: [], ad_stats: [], members: [], jobs: [], bookings: [], processed: [], invoices: [], invoice_counters: [], wa_charges: [], bot_errors: [], audit_log: [], push_subs: [], agent_keys: [], client_activity: [] }, seed);
  const graph = { sent: [], calls: [], responses: {}, turnstile: [] };
  const usedTokens = new Set();
  global.fetch = async (url, opts = {}) => {
    const ok = (data) => ({ ok: true, status: 200, text: async () => JSON.stringify(data), json: async () => data });
    if (url.startsWith("https://graph.facebook.com")) {
      const path = url.replace(/^https:\/\/graph\.facebook\.com\/v[\d.]+\//, "");
      const reqBody = opts.body ? JSON.parse(opts.body) : null;
      graph.calls.push({ path, method: opts.method || "GET", body: reqBody, auth: (opts.headers || {}).Authorization });
      if (reqBody && reqBody.type === "text" && graph.failNextTextTo && reqBody.to === graph.failNextTextTo) { // simulate "outside 24 h window"
        graph.failNextTextTo = null; return { ok: false, status: 400, text: async () => "{}", json: async () => ({ error: { code: 131047, message: "Re-engagement message" } }) };
      }
      if (/\/messages$/.test(path)) graph.sent.push(JSON.parse(opts.body));
      const key = Object.keys(graph.responses).find((k) => path.startsWith(k));
      return ok(key ? graph.responses[key] : { success: true });
    }
    if (url === "https://challenges.cloudflare.com/turnstile/v0/siteverify") { // fake Cloudflare Turnstile: "pass-…" tokens verify once
      const f = Object.fromEntries(new URLSearchParams(String(opts.body))); graph.turnstile.push(f);
      const good = f.secret === "ts-secret" && /^pass-/.test(f.response || "") && !usedTokens.has(f.response);
      if (good) usedTokens.add(f.response);
      return ok(good ? { success: true, action: /^pass-action-(\w+)/.test(f.response) ? f.response.split("-")[2] : "booking", hostname: "botbhai.example" } : { success: false, "error-codes": ["invalid-input-response"] });
    }
    if (/^https:\/\/(fcm\.googleapis\.com|web\.push\.apple\.com)\//.test(url)) { // A134: fake push service; graph.pushStatus[url] = 410 → gone
      graph.pushes = graph.pushes || []; graph.pushes.push({ url, headers: opts.headers, body: opts.body });
      const st = (graph.pushStatus || {})[url] || 201; return { ok: st < 300, status: st, text: async () => "", json: async () => ({}) };
    }
    const u = new URL(url); const table = u.pathname.split("/").pop(); const method = opts.method || "GET";
    if (u.pathname.endsWith("/rpc/book_slot")) { // same logic as the SQL function
      const p = JSON.parse(opts.body);
      if (store.bookings.some((b) => b.client_id === p.p_client && b.contact === p.p_contact && b.date_iso === p.p_date && b.slot === p.p_slot && b.status === "confirmed")) return ok(true);
      const taken = store.bookings.filter((b) => b.client_id === p.p_client && b.date_iso === p.p_date && b.slot === p.p_slot && b.status === "confirmed" && !(p.p_replaces_date === p.p_date && p.p_replaces_slot === p.p_slot && b.contact === p.p_contact)).length;
      if (taken >= Math.max(p.p_capacity, 1)) return ok(false);
      if (p.p_replaces_date) store.bookings.filter((b) => b.client_id === p.p_client && b.contact === p.p_contact && b.date_iso === p.p_replaces_date && b.slot === p.p_replaces_slot && b.status === "confirmed").forEach((b) => { b.status = "rescheduled"; });
      store.bookings.push({ id: "bk" + (store.bookings.length + 1), client_id: p.p_client, contact: p.p_contact, name: p.p_name, service: p.p_service, date_iso: p.p_date, slot: p.p_slot, status: "confirmed", source: p.p_source });
      return ok(true);
    }
    if (u.pathname.endsWith("/rpc/book_interval")) { // same logic as the SQL function (real Postgres: supabase/test.sh)
      const p = JSON.parse(opts.body); const day = (b) => b.client_id === p.p_client && b.date_iso === p.p_date && b.status === "confirmed";
      if (!(p.p_end > p.p_start)) return ok(false);
      if (store.bookings.some((b) => day(b) && b.contact === p.p_contact && b.slot === p.p_slot)) return ok(true);
      const mine = (b) => p.p_replaces_date === p.p_date && p.p_replaces_slot === b.slot && b.contact === p.p_contact;
      const ov = store.bookings.filter((b) => day(b) && !mine(b) && (b.start_min == null ? b.slot === p.p_slot : b.start_min < p.p_end && p.p_start < b.end_min))
        .map((b) => ({ s: b.start_min == null ? p.p_start : b.start_min, e: b.end_min == null ? p.p_end : b.end_min, staff: b.staff }));
      if (p.p_staff && ov.some((o) => o.staff === p.p_staff)) return ok(false);
      const peak = Math.max(0, ...[p.p_start, ...ov.map((o) => Math.max(o.s, p.p_start))].map((t) => ov.filter((o) => o.s <= t && t < o.e).length));
      if (peak >= Math.max(p.p_capacity, 1)) return ok(false);
      if (p.p_replaces_date) store.bookings.filter((b) => b.client_id === p.p_client && b.contact === p.p_contact && b.date_iso === p.p_replaces_date && b.slot === p.p_replaces_slot && b.status === "confirmed").forEach((b) => { b.status = "rescheduled"; });
      store.bookings.push({ id: "bk" + (store.bookings.length + 1), client_id: p.p_client, contact: p.p_contact, name: p.p_name, service: p.p_service, date_iso: p.p_date, slot: p.p_slot, status: "confirmed", source: p.p_source, start_min: p.p_start, end_min: p.p_end, staff: p.p_staff });
      return ok(true);
    }
    if (u.pathname.endsWith("/rpc/create_invoice")) { // same logic as the SQL function (numbering tested on real Postgres in supabase/test.sh)
      const p = JSON.parse(opts.body); const [y, m] = p.p_issued.split("-").map(Number); const s0 = m < 4 ? y - 1 : y;
      const fy = `${String(s0).slice(2)}-${String(s0 + 1).slice(2)}`;
      let c = store.invoice_counters.find((x) => x.fy === fy); if (!c) store.invoice_counters.push(c = { fy, last: 0 }); c.last++;
      const row = { id: "inv" + (store.invoices.length + 1), client_id: p.p_client, number: `KL/${fy}/${String(c.last).padStart(3, "0")}`, issued_on: p.p_issued,
        due_on: p.p_due, period: p.p_period, bill_to: p.p_bill_to, lines: p.p_lines, total_paise: p.p_total, status: "due", paid_on: null, paid_ref: null,
        view_key: require("crypto").randomBytes(16).toString("hex"), sent_at: null, created_at: new Date().toISOString() };
      store.invoices.push(row); return ok(row);
    }
    if (u.pathname.endsWith("/rpc/mark_paid")) { // same logic as the SQL function (tested on real Postgres in supabase/test.sh)
      const p = JSON.parse(opts.body); store.receipt_counters = store.receipt_counters || [];
      if (!["cash", "upi"].includes(p.p_method) || !(p.p_amount > 0) || !/^\d{4}$/.test(p.p_fy)) return ok({ error: "bad_input" });
      const b = store.bookings.find((x) => x.id === p.p_booking && x.client_id === p.p_client);
      if (!b) return ok({ error: "not_found" });
      if (b.paid_at) return ok({ fresh: false, n: b.receipt_no, fy: b.receipt_fy, paid_at: b.paid_at, amount_paise: b.amount_paise, method: b.paid_method });
      if (["cancelled", "rescheduled"].includes(b.status)) return ok({ error: "not_payable" });
      let c = store.receipt_counters.find((x) => x.client_id === p.p_client && x.fy === p.p_fy);
      if (!c) store.receipt_counters.push(c = { client_id: p.p_client, fy: p.p_fy, last: 0 }); c.last++;
      Object.assign(b, { paid_at: new Date().toISOString(), paid_method: p.p_method, amount_paise: p.p_amount, receipt_fy: p.p_fy, receipt_no: c.last, status: "completed" });
      return ok({ fresh: true, n: c.last, fy: p.p_fy, paid_at: b.paid_at, amount_paise: p.p_amount, method: p.p_method });
    }
    if (u.pathname.endsWith("/rpc/client_token")) { // Supabase Vault read (A51): same name scheme as the SQL function
      const p = JSON.parse(opts.body); const row = store.vault.find((v) => v.name === `client:${p.p_client}:${p.p_kind}`);
      return ok(row ? row.secret : null);
    }
    if (u.pathname.endsWith("/rpc/rate_hit")) { // same logic as the SQL function
      const p = JSON.parse(opts.body); store.rate_hits = store.rate_hits || []; const now = Date.now();
      const n = store.rate_hits.filter((h) => h.key === p.p_key && h.at > now - p.p_window_s * 1000).length;
      if (n >= p.p_max) return ok(false);
      store.rate_hits.push({ key: p.p_key, at: now }); return ok(true);
    }
    const hashed = { dashboard_key_hash: (t) => t, owner_code_hash: (t) => t.slice(0, 8) }; // fixtures hold the plain key; the real DB trigger stores only these hashes
    const get = (r, k) => (hashed[k] && r.dashboard_token ? require("crypto").createHash("sha256").update(hashed[k](r.dashboard_token)).digest("hex") : k.includes("->") ? k.split(/->>?/).reduce((o, p) => (o == null ? undefined : o[p]), r) : r[k]);
    const filt = (rows) => { for (const [k0, v] of u.searchParams) { const k = k0;
      if (v.startsWith("eq.")) rows = rows.filter((r) => String(get(r, k)) === decodeURIComponent(v.slice(3)));
      if (v.startsWith("gte.")) rows = rows.filter((r) => get(r, k) != null && String(get(r, k)) >= v.slice(4));
      if (v.startsWith("lt.")) rows = rows.filter((r) => get(r, k) != null && String(get(r, k)) < v.slice(3));
      if (v.startsWith("lte.")) rows = rows.filter((r) => get(r, k) != null && String(get(r, k)) <= v.slice(4));
      if (v === "not.is.null") rows = rows.filter((r) => get(r, k) != null);
      if (v === "is.null") rows = rows.filter((r) => get(r, k) == null);
      if (v.startsWith("in.(")) { const set = v.slice(4, -1).split(","); rows = rows.filter((r) => set.includes(String(get(r, k)))); } }
      return rows; };
    if (method === "GET") { // limit / offset / order=col.asc|desc, like PostgREST
      let rows = filt(store[table]).slice(); if (table === "clients") rows = rows.map((r) => (r.dashboard_token ? Object.assign({}, r, { dashboard_key_hash: get(r, "dashboard_key_hash"), owner_code_hash: get(r, "owner_code_hash") }) : r)); const ord = u.searchParams.get("order");
      if (ord) { const [c, d] = ord.split(",")[0].split(".");
        rows.sort((a, b) => (String(a[c]) < String(b[c]) ? -1 : String(a[c]) > String(b[c]) ? 1 : 0) * (d === "desc" ? -1 : 1)); }
      const off = +(u.searchParams.get("offset") || 0), lim = u.searchParams.get("limit");
      return ok(rows.slice(off, off + Math.min(lim == null ? 1000 : +lim, 1000))); } // Supabase max rows = 1,000
    if (method === "DELETE") { const gone = new Set(filt(store[table])); store[table] = store[table].filter((r) => !gone.has(r)); return ok([]); }
    if (method === "PATCH") { const b = JSON.parse(opts.body); const hit = filt(store[table]); hit.forEach((r) => Object.assign(r, b)); return ok(/return=representation/.test((opts.headers || {}).Prefer || "") ? hit.map((r) => Object.assign({}, r)) : []); }
    const body = [].concat(JSON.parse(opts.body)); const keys = (u.searchParams.get("on_conflict") || "").split(",").filter(Boolean);
    const ignore = /ignore-duplicates/.test((opts.headers || {}).Prefer || ""); const out = [];
    for (const row of body) { const i = keys.length ? store[table].findIndex((r) => keys.every((k) => r[k] === row[k])) : -1;
      if (i >= 0 && ignore) continue;
      if (i >= 0) store[table][i] = Object.assign({}, store[table][i], row); // PostgREST merge-duplicates replaces given columns
      else store[table].push(Object.assign({ id: String(store[table].length + 1) }, row));
      out.push(i >= 0 ? store[table][i] : store[table][store[table].length - 1]); }
    return ok(out);
  };
  return { store, graph };
};
