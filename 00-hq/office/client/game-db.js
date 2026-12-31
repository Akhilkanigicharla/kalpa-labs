// The Kingdom reads and saves through window.claude.use("db"), as it did on its old page. Here that is our own Worker.
(() => {
  const subs = {}, last = {}; let started = false, busy = null;
  const snap = rows => ({ docs: rows.map(r => ({ id: r.id, exists: true, data: () => r.data })) });
  const tell = (name, rows) => { const key = JSON.stringify(rows); if (last[name] === key) return; last[name] = key; (subs[name] || []).forEach(s => s.ok(snap(rows))); };
  const load = () => busy ||= office.get("/api/game").then(all => { for (const name in subs) tell(name, all[name] || []); })
    .catch(e => { for (const name in subs) subs[name].forEach(s => s.bad && s.bad(e)); for (const n in last) delete last[n]; }).finally(() => { busy = null; });
  const db = { collection: name => ({
    onSnapshot(ok, bad) { (subs[name] ||= []).push({ ok, bad }); if (!started) { started = true; queueMicrotask(load); office.every(60000, load); } },
    doc: id => ({ set: async v => { if (name !== "status") throw new Error("read only"); await office.post("/api/status", { id, s: v.s }); await busy; load(); } }),
  }) };
  window.claude = { use: async what => what === "db" ? db : what === "user" ? { can: async () => true } : null };
})();
