// Likely fault 1 (crash start, snapshot alarm first), checked by waiting for the stored start point with a real time
// limit instead of counting turns. Prints how long it took, or "never" after the limit. Used under load.
import { M, H, S, World } from "./h.mjs";
const T0 = Date.parse("2026-12-31T06:00:00Z"), D = 864e5;
const LIMIT = +(process.env.LIMIT || 20000);
const w = new World(T0); w.local = { installedAt: T0 - 40 * D, trialEnds: T0 - 5 * D }; w.win(["https://homepage.test/"]);
for (const s of [S("before", T0 - 4 * M, { urls: Array.from({ length: 30 }, (_, i) => `https://w${i}.test/`) }), S("b2", T0 - H), S("b3", T0 - 2 * H)]) w.put(s);
w.idb.set("trash", new Map()); w.boot();
w.fire("alarm", { name: "snapshot" }); w.mono += 30; await w.settle(20); w.fire("startup");
const t0 = Date.now(); let pt = null;
while (Date.now() - t0 < LIMIT) { await w.settle(); pt = w.rows().find((r) => r.point === "start"); if (pt) break; await new Promise((r) => setTimeout(r, 20)); }
const ms = Date.now() - t0;
for (let i = 0; i < 3; i++) { w.wins[0].tabs.push(w.mk(`https://n${i}.test/`, w.wins[0].id)); await w.alarm("snapshot", 5 * M); }
const later = w.rows().find((r) => r.point === "start");
console.log(pt ? `start point ${pt.windows[0].tabs.length} tabs after ${ms} ms; 15 min later still there: ${later?.windows[0].tabs.length === 30}` : `never (waited ${ms} ms)`);
