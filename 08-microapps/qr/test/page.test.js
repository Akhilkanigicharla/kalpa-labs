// Page checks that need no browser or packages (audit 17 Dec 2026: laws L3 and L19, SEO 17).
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const read = (f) => fs.readFileSync(path.join(__dirname, "..", f), "utf8");

test("one filled primary per screen: the stand button is a ghost button", () => {
  const html = read("index.html");
  assert.match(html, /<button class="btn ghost" type="submit" data-ts="standMake">/);
  assert.strictEqual((html.match(/<button class="btn" type="submit"/g) || []).length, 1);
});

test("privacy link has a clean slug; first visit follows the phone language", () => {
  assert.match(read("index.html"), /<a href="privacy" data-t="privacy">/);
  assert.doesNotMatch(read("index.html"), /href="privacy\.html"/);
  assert.match(read("src/app.js"), /navigator\.language/);
});

test("printed stand: a ghost link to /apps/stand/ in all three languages, and the page fills from this tab only", () => {
  const html = read("index.html");
  assert.match(html, /<a class="btn ghost" id="standBuy" href="\/apps\/stand\/" data-ts="standBuy"><\/a>/);
  const ui = read("src/stand-ui.js");
  assert.equal((ui.match(/standBuy: "/g) || []).length, 3);
  assert.match(ui, /sessionStorage\.setItem\("kalpa-stand-draft"/);
  assert.doesNotMatch(ui, /fetch\(|XMLHttpRequest|sendBeacon/, "the QR app still sends nothing anywhere");
});
