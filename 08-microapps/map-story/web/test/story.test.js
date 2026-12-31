import test from "node:test";
import assert from "node:assert/strict";
import { clean, warnings, toSkill, LIMITS } from "../src/story/schema.js";
import { compile, sceneAt } from "../src/story/compile.js";
import { parseText, storyToText, durationFor } from "../src/story/parse-text.js";
import { TEMPLATES, fromTemplate } from "../src/story/templates.js";
import { humanNumber, rollDigits } from "../src/story/format.js";
import { world } from "./helpers.js";

test("clean() survives hostile and huge input", () => {
  const evil = { title: "<img src=x onerror=alert(1)>".repeat(10), aspect: "99:1", style: "neon", fps: 999, __proto__x: 1,
    scenes: Array.from({ length: 99 }, () => ({ duration: -5, subtitle: "x".repeat(5000), pins: Array(50).fill({ place: "Delhi" }), evil: "drop me", card: { text: "\u0000hi" } })) };
  const s = clean(evil);
  assert.equal(s.scenes.length, LIMITS.scenes);
  assert.equal(s.aspect, "9:16"); assert.equal(s.style, "atlas"); assert.equal(s.fps, 30);
  assert.ok(s.title.length <= LIMITS.title);
  const sc = s.scenes[0];
  assert.equal(sc.duration, LIMITS.minDur);
  assert.equal(sc.subtitle.length, LIMITS.subtitle);
  assert.equal(sc.pins.length, LIMITS.pins);
  assert.equal(sc.card.text, "hi", "control characters are removed");
  assert.equal(sc.evil, undefined);
  assert.deepEqual(clean(null).scenes.length, 1, "an empty story still has one scene");
  assert.deepEqual(JSON.parse(JSON.stringify(clean(s))), JSON.parse(JSON.stringify(s)), "clean is stable (ids kept)");
});

test("subtitle speed warning (Kruger et al. 2022) and total length cap", () => {
  const s = clean({ scenes: [{ duration: 2, subtitle: "This sentence is far too long to read in only two short seconds of video." }, { duration: 6, subtitle: "Fine." }] });
  const w = warnings(s);
  assert.equal(w.length, 1); assert.equal(w[0].scene, 0); assert.match(w[0].msg, /Try \d/);
  const long = clean({ scenes: Array.from({ length: 12 }, () => ({ duration: 20 })) });
  assert.ok(warnings(long).some((x) => x.scene === -1));
});

test("toSkill() gives JSON the Claude skill accepts (only its scene keys)", () => {
  const s = clean({ scenes: [{ duration: 3, view: "India", choropleth: { ind: "SP.POP.TOTL", values: { IND: 1 } }, number: { value: "33", live: { ind: "x", iso: "IND" } } }] });
  const k = toSkill(s);
  const allowed = ["duration", "view", "highlight", "pins", "routes", "card", "number", "stamp", "subtitle", "note"];
  for (const sc of k.scenes) for (const key of Object.keys(sc)) assert.ok(allowed.includes(key), key);
  assert.equal(k.scenes[0].number.live, undefined);
  assert.equal(k.lang, undefined);
});

test("world lookups match the skill: names, ISO codes, states, aliases, suggestions", () => {
  const w = world();
  assert.equal(w.region("IND").iso, "IND");
  assert.equal(w.region("telangana").name, "Telangana");
  assert.ok(w.place("Hyderabad, IND")[0] > 78 && w.place("Hyderabad, IND")[0] < 79);
  assert.ok(w.place("Poona") || w.place("Pune"), "aliases or names resolve");
  assert.equal(w.place([200, 0]), null, "out-of-range coordinates are refused");
  assert.ok(w.suggest("Telangna").includes("Telangana"));
  const ru = w.view("Russia");
  assert.ok(ru[2] - ru[0] < 200, "Russia's box does not span the whole world (date line)");
  assert.deepEqual(w.view("world"), [-170, -58, 190, 78]);
  assert.equal(w.view({ around: "Nowhereville123" }), null);
});

test("every template compiles with no missing places", () => {
  for (const t of TEMPLATES) {
    const c = compile(fromTemplate(t.id), world());
    assert.deepEqual(c.issues, [], t.id);
    assert.ok(c.total > 0);
  }
});

test("compile reports unknown places with a suggestion and keeps going", () => {
  const c = compile(clean({ scenes: [{ duration: 3, view: "Telangna", pins: [{ place: "Atlantisss" }], highlight: ["Gujarat"] }] }), world());
  assert.equal(c.issues.length, 2);
  assert.match(c.issues[0].msg, /Did you mean Telangana/);
  assert.equal(c.scenes[0].highlight.length, 1);
  assert.equal(c.scenes[0].pins.length, 0);
});

test("found places: used by the map, kept with the story while it names them, and turned into points for the skill", () => {
  const hampi = { n: "Hampi", x: 76.461, y: 15.3358, note: "Karnataka, India" };
  const s = clean({ places: { hampi, nowhere: { n: "x", x: 1, y: 1 }, bad: { x: 999, y: 0 } }, scenes: [{ duration: 3, view: { fit: ["Hyderabad", "Hampi"] }, pins: [{ place: "Hampi" }], routes: [{ from: "Hyderabad", to: "Hampi" }] }] });
  assert.deepEqual(Object.keys(s.places), ["hampi"]);
  const c = compile(s, world());
  assert.deepEqual(c.issues, []);
  assert.deepEqual(c.scenes[0].pins[0].pt, [76.461, 15.3358]);
  const k = toSkill(s).scenes[0];
  assert.deepEqual([k.pins[0].place, k.pins[0].label, k.routes[0].to, k.view.fit[1]], [[76.461, 15.3358], "Hampi", [76.461, 15.3358], [76.461, 15.3358]]);
  assert.deepEqual(clean(JSON.parse(JSON.stringify(s))), s);
  assert.equal(compile(clean({ scenes: [{ duration: 3, view: "Hampi" }] }), world()).issues.length, 1, "another story doesn't inherit it");
});

test("one line for a missing name, whatever the scene uses it for", () => {
  const c = compile(parseText("Hyderabad -> Hampi: a\nHampi -> Gokarna: b"), world());
  assert.deepEqual(c.issues.map((x) => [x.name, x.scenes]), [["Hampi", [0, 1]], ["Gokarna", [1]]]);
  assert.ok(c.issues.every((x) => !/[{}[\]]/.test(x.msg)));
});

test("sceneAt walks the timeline and clamps at both ends", () => {
  const c = compile(clean({ scenes: [{ duration: 2 }, { duration: 3 }] }), world());
  assert.equal(sceneAt(c, -1).s.index, 0);
  assert.equal(sceneAt(c, 2.5).s.index, 1);
  assert.ok(Math.abs(sceneAt(c, 2.5).local - 0.5) < 1e-9);
  assert.equal(sceneAt(c, 99).s.index, 1);
});

test("type your story: lines become scenes, routes, stamps; round trip", () => {
  const w = world();
  const s = parseText("India: In 1930 the British taxed salt.\nGujarat (1930): Gandhi set out on foot.\nAhmedabad -> Surat: 385 km in 24 days.\nThey reached the sea.", { isRegion: (n) => !!w.region(n) });
  assert.equal(s.scenes.length, 4);
  assert.deepEqual(s.scenes[0].view, { from: "world", to: "India" });
  assert.equal(s.scenes[0].highlight[0].region, "India");
  assert.equal(s.scenes[1].stamp.text, "1930");
  assert.equal(s.scenes[2].routes[0].from, "Ahmedabad");
  assert.equal(s.scenes[2].pins.length, 2);
  assert.equal(s.scenes[3].view.fit ? "fit" : s.scenes[3].view, "fit", "a subtitle-only line keeps the camera");
  assert.deepEqual(compile(s, w).issues, []);
  assert.match(storyToText(s), /^India: In 1930/);
  assert.ok(durationFor("") >= 3 && durationFor("x".repeat(500)) <= 8);
  assert.equal(parseText("").scenes.length, 1);
});

test("number words: international, Indian (lakh/crore), Telugu and Hindi", () => {
  assert.equal(humanNumber(1428627663), "1.43 billion");
  assert.equal(humanNumber(1428627663, { style: "indian" }), "142.9 crore");
  assert.equal(humanNumber(250000, { style: "indian", lang: "hi" }), "2.5 लाख");
  assert.equal(humanNumber(72.53, { unit: "years" }), "72.5 years");
  assert.equal(humanNumber(36.4, { unit: "%" }), "36.4%");
  assert.equal(humanNumber(NaN), "");
});

test("odometer: digits roll, symbols stay, final value is exact", () => {
  const end = rollDigits("₹7,200", 1);
  assert.deepEqual(end.map((p) => (p.ch != null ? p.ch : String(p.roll))).join(""), "₹7,200");
  const mid = rollDigits("₹7,200", 0.5);
  assert.equal(mid[0].ch, "₹"); assert.equal(mid[2].ch, ",");
  assert.ok(mid[1].roll >= 3 && mid[1].roll < 4, "7200 * 0.5 = 3600: thousands digit near 3.6");
  assert.deepEqual(rollDigits("no digits", 0.3).map((p) => p.ch).join(""), "no digits");
});
