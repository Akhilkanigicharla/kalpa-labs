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
  assert.match(read("404.html"), /href="\/kalpa-labs\/"/);
});

test("the home page has one Add to Chrome primary above the fold and a real product picture", () => {
  const h = read("index.html");
  const hero = h.slice(h.indexOf('<section class="hero'), h.indexOf("</section>"));
  assert.equal((hero.match(/class="btn"/g) || []).length, 1, "one primary in the hero");
  assert.match(hero, /Add to Chrome, free/);
  assert.match(hero, /href="privacy\.html"/, "privacy is a text link in the hero");
  for (const s of ["light", "dark"]) assert.ok(fs.existsSync(path.join(dist, `shots/popup-${s}.png`)), `popup-${s}.png copied`);
});
