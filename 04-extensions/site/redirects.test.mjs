// Run: node --test 04-extensions/site/redirects.test.mjs
import test from "node:test";
import assert from "node:assert";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { NEW_HOME, PAGES, build, page, target } from "./redirects.mjs";

const hq = path.resolve(import.meta.dirname, "..", "..", "00-hq", "site", "tab-lifeboat");

test("every old page has a stand-in, and its new page exists on our own site", () => {
  for (const must of ["index.html", "privacy.html", "terms.html", "uninstall.html", "404.html"]) assert.ok(PAGES.includes(must), must);
  for (const f of PAGES) {
    assert.ok(target(f).startsWith(NEW_HOME), f);
    const there = target(f) === NEW_HOME ? "index.html" : f;
    assert.ok(fs.existsSync(path.join(hq, there)), `${there} is missing from 00-hq/site/tab-lifeboat`);
  }
});

test("a stand-in page sends the visitor on at once and says nothing about where the code lives", () => {
  for (const f of PAGES) {
    const h = page(f);
    assert.match(h, new RegExp(`<meta http-equiv="refresh" content="0; url=${target(f).replace(/[.]/g, "\\.")}">`));
    assert.match(h, /location\.replace\(/, "keeps ?l=ro and #parts on the way");
    assert.match(h, /<meta name="robots" content="noindex">/);
    assert.ok(!/github|kalpa-labs|repo/i.test(h), `${f} names the repository`);
    assert.ok(h.length < 900, "tiny");
  }
});

test("the folder holds only those pages", () => {
  const out = build(fs.mkdtempSync(path.join(os.tmpdir(), "redir-")));
  assert.deepEqual(fs.readdirSync(out).sort(), PAGES);
});
