// Run: PW_DIR=<folder with node_modules/playwright> node 00-hq/screen-hand/test_hands.mjs
// A local page stands in for a product: the hands must walk one step, stop BEFORE the pay button, drop every
// request that is not a GET, never leave the page's own host, and report the broken link and the script error.
import { createRequire } from "node:module";
import assert from "node:assert/strict";
import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { kindOf, onePage } from "./hands.mjs";

assert.equal(kindOf("Buy the kit ₹199", "/pay"), "pay");
assert.equal(kindOf("Get a free 14-day pilot", "#signup"), "sign-up");
assert.equal(kindOf("Join on Telegram", "https://t.me/x"), "contact");
assert.equal(kindOf("Add to Chrome", "https://chromewebstore.google.com/detail/x"), "install");
assert.equal(kindOf("See details", "/details"), "page");
assert.equal(kindOf("Excel (.xlsx)", ""), "download");

const posts = [];
const pages = {
  "/": `<title>Shop</title><h1>Test shop</h1><button class="btn" onclick="fetch('/reset?tapped=1')">Reset demo</button>
        <a class="btn" href="/details">See details</a> <a href="/gone">Old page</a>
        <script>fetch("/track", {method: "POST", body: "x"}); navigator.sendBeacon("/beacon", "x"); setTimeout(() => { throw new Error("boom"); }, 50);</script>`,
  "/details": `<title>Details</title><h1>The kit</h1><form method="post" action="/order"><input name="email"><button class="btn primary">Buy now ₹199</button></form>
        <a class="btn" href="https://example.com/away">Partner</a>`,
};
const gets = [];
const srv = http.createServer((q, s) => {
  gets.push(q.url);
  if (q.method !== "GET") { posts.push(q.url); s.end("x"); return; }
  const body = pages[q.url.split("?")[0]];
  s.writeHead(body ? 200 : 404, { "content-type": "text/html" }); s.end(body || "<title>Page not found</title><h1>Page not found</h1>");
}).listen(0, "127.0.0.1");
await new Promise((r) => srv.once("listening", r));
const url = `http://127.0.0.1:${srv.address().port}/`;
const out = fs.mkdtempSync(path.join(os.tmpdir(), "hands-"));
const { chromium } = createRequire(path.join(process.env.PW_DIR || process.cwd(), "x.js"))("playwright");
const browser = await chromium.launch();
const r = await onePage(browser, "shop", { url, hosts: ["127.0.0.1"] }, out);
await browser.close(); srv.close();

assert.equal(r.status, 200);
assert.equal(r.steps.length, 2, "one tap to the details page, then stop");
assert.equal(r.steps[0].tap, "See details"); assert.equal(r.steps[0].moved, true);
assert.equal(r.end.kind, "pay", "the pay button ends the walk"); assert.match(r.end.text, /Buy now/);
assert.deepEqual(posts, [], "no POST reached the server: " + posts);
assert.ok(!gets.some((g) => g.includes("tapped=1")), "a bare button is never tapped");
assert.ok(r.dropped.some((d) => d.startsWith("POST")), "the page's own POSTs were dropped and counted");
assert.ok(r.broken_links.some((b) => b.startsWith("404") && b.includes("/gone")), "the broken link is reported");
assert.ok(r.js_errors.some((e) => e.includes("boom")), "the script error is reported");
assert.ok(fs.existsSync(path.join(out, "shop", "step0.png")) && fs.existsSync(path.join(out, "shop", "step1.png")), "a picture of every step");
console.log("hands: all checks pass (walks, stops before paying, sends nothing)");

// an error page is looked at and nothing on it is tapped
const srv2 = http.createServer((q, s) => { s.writeHead(404, { "content-type": "text/html" }); s.end('<title>Site not found</title><h1>Site not found</h1><a class="btn" href="/start">Start building</a>'); }).listen(0, "127.0.0.1");
await new Promise((r) => srv2.once("listening", r));
const b2 = await chromium.launch();
const e = await onePage(b2, "gone", { url: `http://127.0.0.1:${srv2.address().port}/`, hosts: ["127.0.0.1"] }, out);
await b2.close(); srv2.close();
assert.equal(e.status, 404); assert.equal(e.steps.length, 1); assert.equal(e.end.kind, "none"); assert.equal(e.steps[0].tap, undefined);
console.log("hands: an error page is not tapped");
