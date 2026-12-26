// Tab Lifeboat site build checks (pro pass, 18 Dec 2026). Run: node --test 04-extensions/site/build.test.mjs
// The build itself also refuses to finish with a raw placeholder, so CI's `node 04-extensions/site/build.mjs` catches it too.
import test from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const here = import.meta.dirname, dist = path.join(here, "_dist");
execFileSync(process.execPath, [path.join(here, "build.mjs")], { env: { ...process.env, CONTACT_EMAIL: "help@example.com" }, stdio: "pipe" });
const pages = fs.readdirSync(dist).filter((f) => f.endsWith(".html"));
const read = (f) => fs.readFileSync(path.join(dist, f), "utf8");

test("no built page contains a raw {{ placeholder", () => {
  assert.ok(pages.length >= 8);
  for (const f of pages) assert.ok(!read(f).includes("{{"), `${f} still has "{{"`);
});

test("every built page has the brand bar, and the 404 links home", () => {
  for (const f of pages.filter((p) => p !== "uninstall.html")) assert.match(read(f), /<header class="top">[\s\S]*class="brand"/, `${f}: no brand header`);
  assert.match(read("404.html"), /href="\.\/"/);
});

test("the home page has one Add to Chrome primary above the fold and a real product picture", () => {
  const h = read("index.html");
  const hero = h.slice(h.indexOf('<section class="hero'), h.indexOf("</section>"));
  assert.equal((hero.match(/class="btn"/g) || []).length, 1, "one primary in the hero");
  assert.match(hero, /Add to Chrome, free/);
  assert.match(hero, /href="privacy\.html"/, "privacy is a text link in the hero");
  for (const s of ["light", "dark"]) assert.ok(fs.existsSync(path.join(dist, `shots/popup-${s}.png`)), `popup-${s}.png copied`);
});

test("the home page shows sharing in three steps: decorative CSS mock, real captions, still frames with reduced motion", () => {
  const h = read("index.html");
  const demo = h.slice(h.indexOf('aria-labelledby="demo"'), h.indexOf("</section>", h.indexOf('aria-labelledby="demo"')));
  assert.match(demo, /<h2 id="demo">See it work<\/h2>/);
  assert.equal((demo.match(/<li class="step/g) || []).length, 3, "three steps");
  assert.equal((demo.match(/class="mock[^"]*" aria-hidden="true"/g) || []).length, 3, "each mock is hidden from screen readers");
  for (const t of ["Group your tabs", "Tap Share", "Your friend taps Open all"]) assert.match(demo, new RegExp(`<h3>${t}</h3>`));
  assert.doesNotMatch(demo, /<(img|video|iframe|script)\b|https?:\/\/(?!kalpalabs)/, "no media, scripts or outside assets in the mock");
  const css = fs.readFileSync(path.join(dist, "site.css"), "utf8");
  const m = css.match(/@media \(prefers-reduced-motion:no-preference\)\{\r?\n  \/\* each step/);
  const motion = m ? m.index : -1;
  assert.ok(motion > 0, "the demo animates only when motion is allowed");
  const outside = css.slice(css.indexOf("/* \"See it work\""), motion);
  assert.doesNotMatch(outside, /animation\s*:/, "no demo animation outside the no-preference block, so reduced motion shows still frames");
  assert.doesNotMatch(css.slice(motion), /@media \(prefers-reduced-motion:reduce\)/);
});
