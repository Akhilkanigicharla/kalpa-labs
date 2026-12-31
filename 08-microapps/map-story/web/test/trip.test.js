// The trip maker's own maths and rules: distances, routes, the film plan, place search and the trip a buyer edits.
import { test } from "node:test";
import assert from "node:assert/strict";
import { arc, km, measure, pointAt, soften, toLngLat } from "../src/trip/geo.js";
import { NoRoute, createRouter, decode } from "../src/trip/route.js";
import { COUNTDOWN, makePlan } from "../src/trip/plan.js";
import { bucket, createSearch, norm, rank } from "../src/trip/places.js";
import * as M from "../src/trip/model.js";

const near = (a, b, t, m) => assert.ok(Math.abs(a - b) <= t, `${m || ""} ${a} should be within ${t} of ${b}`);
const HYD = [78.4744, 17.3753], LON = [-0.1276, 51.5072], NYC = [-74.006, 40.7128], FJI = [178.4, -18.1], SAM = [-171.8, -13.8];

test("distances match published great circle figures", () => { near(km(LON, NYC), 5570, 10); near(km(HYD, HYD), 0, 1e-6); near(km(FJI, SAM), 1150, 60, "across the date line"); });
test("a flight line keeps its ends, crosses the date line the short way and never breaks", () => {
  const p = arc(FJI, SAM, 0.1), l = measure(p); assert.deepEqual([p[0], p[p.length - 1]], [FJI, SAM]); assert.ok(l.length < 1400);
  assert.ok(l.v.every((v) => v.every(Number.isFinite))); near(km(toLngLat(pointAt(l, 1e9)), SAM), 0, 0.01);
});
test("smoothing a line keeps its real length and ends", () => { const l = measure(arc(LON, NYC)), s = soften(l, 50); assert.equal(s.length, l.length); near(km(s.points[0], LON), 0, 0.1); });

// A tiny road tile, written the way roads_build.py writes it.
function tile(edges) {
  const out = [...Buffer.from("KRT1")], vi = (n) => { while (n > 127) { out.push((n % 128) | 128); n = Math.floor(n / 128); } out.push(n); }, zz = (n) => vi(n < 0 ? -2 * n - 1 : 2 * n);
  vi(edges.length); for (const [cls, pts] of edges) { out.push(cls); vi(pts.length); let x = 0, y = 0; for (const [a, b] of pts) { const X = Math.round(a * 32768), Y = Math.round(b * 32768); zz(X - x); zz(Y - y); x = X; y = Y; } }
  return Uint8Array.from(out);
}
const MAP = tile([[2, [[10, 20], [10.1, 20], [10.2, 20]]], [2, [[10.2, 20], [10.2, 20.2]]], [4, [[10, 20], [10.2, 20.2]]], [3, [[10.21, 20.21], [10.215, 20.21]]]]);
test("a road tile reads back and the main road wins over the small shortcut", async () => {
  assert.equal(decode(MAP).length, 4);
  const r = await createRouter(async (p) => (p === "l/10_20" ? MAP : null)).route([10, 20], [10.2, 20.2]);
  near(r.length, km([10, 20], [10.2, 20]) + km([10.2, 20], [10.2, 20.2]), 0.3); assert.ok(r.gapKm < 0.1);
});
test("a stop beside a cut-off lane still joins the road network", async () => { const r = await createRouter(async (p) => (p === "l/10_20" ? MAP : null)).route([10, 20], [10.212, 20.211]); assert.ok(r.length > 20); });
test("no road says so in plain words, and a damaged tile is refused", async () => {
  await assert.rejects(createRouter(async () => null).route([10, 20], [10.5, 20.2]), (e) => e instanceof NoRoute && /No road/.test(e.message));
  assert.throws(() => decode(Uint8Array.from([1, 2, 3, 4, 5])), /road tile/);
  await assert.rejects(createRouter(async () => null).route([-170, -60], [170, 60]), NoRoute);
});
test("a tile that failed to load is asked for again next time", async () => { let n = 0; const r = createRouter(async (p) => { if (p !== "l/10_20") return null; if (!n++) throw new Error("offline"); return MAP; }); await assert.rejects(r.route([10, 20], [10.2, 20.2]), /offline/); assert.ok((await r.route([10, 20], [10.2, 20.2])).length > 40); });

const stop = (name, p, more) => ({ id: name, name, lng: p[0], lat: p[1], ...more }), leg = (a, b, way = "road", mode = "car") => ({ line: measure(arc(a, b)), way, mode });
test("every moment of the film has a sane camera, and the counter never runs backwards", () => {
  const trip = { pace: "normal", stops: [stop("London", LON), stop("New York", NYC), stop("London", LON), stop("Hyderabad", HYD)] }, legs = [leg(LON, NYC, "air", "plane"), null, leg(LON, HYD, "air", "plane")], p = makePlan(trip, legs);
  let last = 0; for (let t = 0; t <= p.total + 1; t += 1 / 30) { const s = p.at(t); assert.ok(s.cam.v.every(Number.isFinite) && s.cam.span > 0 && s.cam.span < 16000); assert.ok(s.km >= last - 1e-6, `at ${t}`); last = s.km; }
  near(last, km(LON, NYC) + km(LON, HYD), 1); assert.equal(p.places, 3);
});
test("the camera never jumps between two frames", () => {
  const p = makePlan({ stops: [stop("a", [77, 12]), stop("b", [77.6, 12.4]), stop("c", [80, 13])] }, [leg([77, 12], [77.6, 12.4]), leg([77.6, 12.4], [80, 13])]);
  for (let t = 0, a = p.at(0).cam; t < p.total; t += 1 / 30) { const b = p.at(t).cam; assert.ok(Math.acos(Math.min(1, a.v[0] * b.v[0] + a.v[1] * b.v[1] + a.v[2] * b.v[2])) * 6371 < b.span * 0.12); a = b; }
});
test("a guessing game keeps its answer for the end", () => {
  const stops = [stop("a", [77, 12]), stop("b", [78, 12])], legs = [leg([77, 12], [78, 12])], plain = makePlan({ stops }, legs), game = makePlan({ stops, guess: true }, legs);
  const len = (q, kind) => { const g = q.segs.find((x) => x.kind === kind); return g.t1 - g.t0; }; near(len(game, "recap"), 3.2 + COUNTDOWN, 1e-9); assert.ok(len(game, "move") < len(plain, "move")); assert.ok(len(game, "stay") > len(plain, "stay")); assert.ok(plain.at(plain.total - 0.5).labels.length > 0); assert.equal(game.at(game.total - 0.5).labels.length, 0);
  assert.equal(M.clean({ guess: true }).guess, true); assert.equal(M.clean({ guess: "yes" }).guess, false);
});
test("the map reaches both poles", async () => { const src = await (await import("node:fs/promises")).readFile(new URL("../src/trip/globe.js", import.meta.url), "utf8"); assert.match(src, /y <= 0 \? 90 : y >= n \? -90/); });
test("a typed distance is the one that gets counted", () => { const p = makePlan({ stops: [stop("a", [77, 12]), stop("b", [78, 12])] }, [{ ...leg([77, 12], [78, 12]), km: 250 }]); near(p.at(p.total).km, 250, 1e-6); });

test("search: accents, other names, and the nearer of two same-named towns", async () => {
  assert.equal(norm("São  Tomé"), "sao tome"); assert.equal(norm("చెన్నై").length > 2, true); assert.ok(bucket("goa") < 4096); assert.equal(bucket("goa"), bucket("goa beach"));
  const rows = [["Salem", 11.65, 78.16, "IN", "Tamil Nadu", 7, ""], ["Salem", 44.94, -123.03, "US", "Oregon", 7.2, ""], ["Bengaluru", 12.97, 77.59, "IN", "Karnataka", 9, "", "Bangalore"]];
  assert.equal(rank(rows, "salem", null)[0].region, "Oregon"); assert.equal(rank(rows, "salem", [78.1, 9.9])[0].region, "Tamil Nadu"); assert.equal(rank(rows, "bang", null)[0].name, "Bangalore");
  const find = createSearch(async () => rows); assert.deepEqual(await find("s"), []); assert.equal((await find("Salem")).length, 2);
});

test("editing: add, move, remove, home and back keep a clean trip", () => {
  let t = M.blank(); for (const [n, x] of [["A", 77], ["B", 78], ["C", 79]]) t = M.addStop(t, { name: n, lng: x, lat: 12 });
  const names = (q) => q.stops.map((s) => s.name).join(""); assert.equal(names(M.moveStop(t, 2, 0)), "CAB"); assert.equal(names(M.addStop(t, { name: "Z", lng: 76, lat: 12 }, 0)), "ZABC", "a stop before the start keeps the rest"); assert.equal(names(M.removeStop(t, 1)), "AC");
  assert.equal(names(M.backHome(t)), "ABCA"); const h = M.tripFromHome(t); assert.equal(h.stops[3].jump, true); assert.equal(new Set(h.stops.map((s) => s.id)).size, 4); assert.equal(names(t), "ABC", "the old trip is untouched, so undo works");
  assert.equal(M.setStop(M.setStop(t, 1, { km: 90 }), 0, { lat: 13, lng: 77 }).stops[1].km, undefined, "a moved start drops the typed distance");
});
test("a saved or imported trip is cleaned", () => {
  const t = M.clean({ title: "x\u202e<b>", aspect: "2:1", stops: [{ name: "ok", lng: 1, lat: 2, by: "rocket", jump: true }, { name: "bad", lng: 900, lat: 2 }, null, ...Array(300).fill({ lng: 1, lat: 1 })] });
  assert.ok(!t.title.includes("\u202e")); assert.equal(t.aspect, "9:16"); assert.equal(t.stops[0].by, "car"); assert.equal(t.stops[0].jump, undefined); assert.ok(t.stops.length <= M.MAX_STOPS); assert.equal(new Set(t.stops.map((s) => s.id)).size, t.stops.length); assert.doesNotThrow(() => M.clean(null));
});
test("pasted lists, map links, points and GPX files", () => {
  const n = (s) => M.parsePaste(s).places.map((p) => p.name).join("|");
  assert.equal(n("Hyderabad - Hampi - Goa"), "Hyderabad|Hampi|Goa"); assert.equal(n("1. Paris\n2) Lyon\n• Nice"), "Paris|Lyon|Nice"); assert.equal(n("Delhi, Agra, Jaipur"), "Delhi|Agra|Jaipur"); assert.equal(n("Oslo to Bergen"), "Oslo|Bergen"); assert.equal(n("Paris, France"), "Paris, France"); assert.equal(n("Stratford-upon-Avon → Bath"), "Stratford-upon-Avon|Bath");
  const g = M.parsePaste("https://www.google.com/maps/dir/New+York/40.1,-75.2/Washington/@39,-75,8z/data=!3m1").places; assert.equal(g.length, 3); assert.equal(g[1].lat, 40.1); assert.equal(M.parsePaste("https://maps.app.goo.gl/abc").short, true);
  assert.deepEqual([M.coords("17.5 S, 149.5 W").lat, M.coords("17.5 S, 149.5 W").lng], [-17.5, -149.5]);
  assert.deepEqual(M.parseGpx('<gpx><trkpt lat="1" lon="2"/><trkpt lon="3" lat="1.5"></trkpt></gpx>'), [[2, 1], [3, 1.5]]); assert.equal(M.parseGpx("<gpx/>"), null);
});

test("a name typed without an accent is that name first, then the accented one", () => {
  const rows = [["Léh", 48.29, 20.98, "HU", "Borsod", 5, ""], ["Leh", 34.16, 77.58, "IN", "Ladakh", 4.8, ""]];
  assert.equal(rank(rows, "leh", null, "Leh")[0].cc, "IN");
  assert.equal(rank(rows, "leh", null, "Léh")[0].cc, "HU");
});
