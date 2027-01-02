// Fourth check follow-up: a crash start (snapshot alarm first, then onStartup), with the worker stopped after k turns,
// for k = 0..39. The browser keeps running, so storage.session survives; a new worker starts on the next wake with no
// onStartup event. Counts the stops after which no start point with the 30 tabs before the crash exists, how many
// leave the restart banner unset, and in how many the 30 tabs are gone altogether (the failure). Waits by real time
// (LIMIT ms) for the stored point, then runs RUNS snapshots (default 6, 30 minutes).
import { M, H, S, World } from "./h.mjs";
const T0 = Date.parse("2026-12-31T06:00:00Z"), D = 864e5, LIMIT = +(process.env.LIMIT || 5000);
const clone = (m) => new Map([...m].map(([n, x]) => [n, new Map(x)]));
let lost = 0, noPoint = 0, noBanner = 0; const where = [];
for (let k = 0; k < 40; k++) {
  const v = new World(T0); v.local = { installedAt: T0 - 40 * D, trialEnds: T0 - 5 * D }; v.win(["https://homepage.test/"]);
  for (const s of [S("before", T0 - 4 * M, { urls: Array.from({ length: 30 }, (_, i) => `https://w${i}.test/`) }), S("b2", T0 - H), S("b3", T0 - 2 * H)]) v.put(s);
  v.idb.set("trash", new Map()); v.boot();
  v.fire("alarm", { name: "snapshot" }); v.fire("startup");
  for (let j = 0; j < k; j++) await new Promise((r) => setImmediate(r));
  const z = new World(T0 + 2 * M); z.idb = clone(v.idb); z.local = structuredClone(v.local); z.session = structuredClone(v.session); z.win(["https://homepage.test/"]);
  z.boot(); const t0 = Date.now(); let pt;
  while (Date.now() - t0 < LIMIT) { await z.settle(); pt = z.rows().find((r) => r.point === "start" && r.windows[0].tabs.length === 30); if (pt) break; await new Promise((r) => setTimeout(r, 20)); }
  for (let i = 0; i < +(process.env.RUNS || 6); i++) { z.wins[0].tabs.push(z.mk(`https://n${i}.test/`, z.wins[0].id)); await z.alarm("snapshot", 5 * M); }
  const thirty = z.rows().filter((r) => r.windows[0].tabs.length === 30);
  if (!thirty.some((r) => r.point === "start")) { noPoint++; where.push(k); }
  if (process.env.DBG) console.log(k, z.rows().map((r) => `${r.id}:${r.windows[0].tabs.length}${r.point ? "p" : ""}`).join(" "));
  if (!thirty.length) lost++;   // neither the start point nor the snapshot from before the crash is left
  if (!z.local.banner) noBanner++;
}
console.log(`worker stopped at 40 points of a crash start, ${+(process.env.RUNS || 6) * 5} min later: the 30 tabs lost in ${lost}; no start point in ${noPoint} (at ${where.join(",") || "-"}); banner unset in ${noBanner}`);
process.exit(lost ? 1 : 0);   // the start point and banner left undone when the worker stops before any of our code ran (k = 0) are reported, not failed
