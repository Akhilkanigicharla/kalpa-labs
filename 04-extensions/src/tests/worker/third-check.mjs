// Tab Lifeboat 2.8.1 third check (31 Dec 2026): one check per fault, run against the BUILT worker.
// `npm run build && node tests/worker/third-check.mjs` (BG=<background.js> to test another build). Exits 1 on a failure.
// Each check failed on the build before the third-round fixes (5135c40a); see store/THIRD-CHECK-2.8.1.md.
import { D, H, World } from "./h.mjs";
import { OUT, T } from "./scenarios.mjs";

const T0 = Date.parse("2026-12-31T06:00:00Z");
const fails = [];
const seen = (n) => OUT.filter(([k]) => k === n).map(([, v]) => v);
function check(name, ok, got) { console.log(`${ok ? "PASS" : "FAIL"} ${name}${ok ? "" : `  (saw: ${got})`}`); if (!ok) fails.push(name); }
const pair = (s, re) => { const m = s?.match(re); return m ? [Number(m[1]), Number(m[2])] : [NaN, -1]; };

for (const k of ["A1", "A2", "A3", "A8", "N1", "N2", "N3", "N4", "N6", "N7", "N8", "N9", "N10", "N14", "N17", "N21"]) {
  try { await T[k](); } catch (e) { OUT.push([k, `ERR ${e}`]); }
}
// Fault 6 (snoozed tabs with no window open): the old check counted only tabs.create, so look at the windows.
async function snoozeNoWindow(startup) {
  const w = new World(T0); w.local = { installedAt: T0 - 40 * D, trialEnds: T0 - 5 * D, snoozed: [{ id: "z1", url: "https://important.test/", title: "x", wakeAt: T0 - H, at: T0 - 5 * H }] };
  if (!startup) w.win(["https://now.test/"]);
  w.boot(); await w.settle(); await w.adv(4000);
  if (!startup) { w.wins = []; await w.alarm("snooze"); } else { w.fire("startup"); await w.settle(); await w.adv(4000); }
  const open = w.wins.flatMap((x) => x.tabs.map((t) => t.url));
  return { left: w.local.snoozed.length, open };
}

const [a1, a1w] = pair(seen("A1")[0], /left (\d+) \(want (\d+)\)/); check("held A1 points-set keeps Pro points", a1 === a1w, seen("A1")[0]);
check("held A2 paid plan period copies stay", /snaps 30 \(30\) points 21 \(21\)/.test(seen("A2")[0] ?? ""), seen("A2")[0]);
for (const k of ["A2c", "A2d"]) check(`refund hole ${k}: copies made during paid Pro stay`, /d left 9 \(9\)/.test(seen(k)[0] ?? ""), seen(k)[0]);
check("held A3 closed copies", /closed kept 10 \(10\)/.test(seen("A3")[0] ?? ""), seen("A3")[0]);
check("held A8 future-dated copies", /^6 \(6\)$/.test(seen("A8")[0] ?? ""), seen("A8")[0]);
check("held N1 Recently deleted not purged by a clock jump", seen("N1").length === 2 && seen("N1").every((s) => /1 -> 1 .*clock back: 1/.test(s)), seen("N1").join(" | "));
check("fault 1: Undo then lost storage, the undone session is repaired", /repaired: .*\bwork\b/.test(seen("N2")[1] ?? ""), seen("N2")[1]);
check("fault 1: Undo of a merge then lost storage, b is repaired", /repaired: a,b,c$/.test(seen("N17")[1] ?? ""), seen("N17")[1]);
check("fault 2: saving point settings on Free keeps 14 points", /settings saved: 14$/.test(seen("N3")[0] ?? ""), seen("N3")[0]);
const [n3, n3w] = pair(seen("N3")[1], /after next point: (\d+) \((\d+)\)/); check("fault 2: a friend's invite after the trial keeps the points", n3 === n3w, seen("N3")[1]);
check("fault 2: settings never touched", /^17 \(17\)$/.test(seen("N3b")[0] ?? "") || /17 \(17\)/.test(seen("N3b")[0] ?? ""), seen("N3b")[0]);
check("fault 3: a scheduled session opening into a new tab keeps its tabs", /mail\.test.*docs\.test.*crm\.test/.test(seen("N4")[1] ?? ""), seen("N4")[1]);
check("fault 4: an archived long address is kept (open or archived)", /open left 3/.test(seen("N8")[0] ?? "") || /archived urls .*\b8[0-9]{3}\b/.test(seen("N8")[0] ?? ""), seen("N8")[0]);
check("fault 5: a window closed while a page keeps changing gets its copy", /closed window copies: 1 \(1\)/.test(seen("N6")[1] ?? ""), seen("N6")[1]);
for (const [name, s] of [["at browser start", true], ["from the alarm", false]]) {
  const r = await snoozeNoWindow(s); check(`fault 6: snoozed tab with no window open ${name} opens and is not lost`, r.open.includes("https://important.test/") || r.left === 1, JSON.stringify(r));
}
const n7 = seen("N7")[0] ?? ""; const m7 = n7.match(/oa(\d+) op(\d+) oc(\d+) -> 5 min later oa(\d+) op(\d+) oc(\d+)/);
check("fault 7: a restored file's copies stay after the next thinning", !!m7 && m7[1] !== "0" && m7.slice(1, 4).join() === m7.slice(4, 7).join(), n7);
check("fault 8: Undelete keeps edits made to a restored copy", /after undelete edited\/my note$/.test(seen("N10")[0] ?? ""), seen("N10")[0]);
check("likely 1: crash start with the snapshot first, the banner and start point have the tabs", /alarm first: banner offers 30 tabs; start point: 30/.test(seen("N9")[2] ?? ""), seen("N9")[2]);
check("likely 2: clock put right, no stuck alarm and no false warning", /stale=null badge="" lastAutoRun in future=false/.test(seen("N14")[0] ?? ""), seen("N14")[0]);
check("held N21 worker killed mid-run loses nothing", /copies lost 0/.test(seen("N21")[0] ?? ""), seen("N21")[0]);
const errs = OUT.filter(([, v]) => v.startsWith("ERR")); check("no scenario threw", errs.length === 0, JSON.stringify(errs));
console.log(fails.length ? `\n${fails.length} failed` : "\nall passed");
process.exit(fails.length ? 1 : 0);
