#!/usr/bin/env node
// b8 Map Story: tiny Netlify Blobs bridge for the GitHub Actions order worker (worker.py calls it; one command per run).
// Uses the site's own pinned @netlify/blobs (00-hq/site/package-lock.json), so run `npm ci --prefix 00-hq/site` first.
// Needs NETLIFY_AUTH_TOKEN (GitHub secret) and NETLIFY_SITE_ID (GitHub variable). Store "mapstory", strong consistency,
// the same store the site functions use (00-hq/site/netlify/functions/_mapstory/core.mjs).
//
//   node blobs.mjs list <prefix>                 -> JSON ["key", ...]
//   node blobs.mjs get <key>                      -> JSON {"value": <json or null>, "etag": "..."}
//   node blobs.mjs set <key> <file.json> [etag]   -> JSON {"ok": true|false}  (with etag: only if nobody changed it since)
//   node blobs.mjs put <key> <file> [name]        -> JSON {"ok": true}       (binary, metadata {name, sha256, bytes})
//   node blobs.mjs meta <key>                     -> JSON {"metadata": {...}|null}
//   node blobs.mjs del <key>                      -> JSON {"ok": true}
//   node blobs.mjs sale <payment id>              -> JSON {"state": "paid"|"refunded"|"disputed"|null}  (store "app-sales", read only)
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const siteDir = resolve(here, "../../../00-hq/site");
const PID = /^(pay_|pp_|dd_)[A-Za-z0-9]{6,40}$/;   // as in _apps/sales.mjs
const KEY = /^(brief|order|video|skill|chart):[A-Za-z0-9_.-]{1,80}$/;

function out(v) { process.stdout.write(JSON.stringify(v) + "\n"); }
function fail(msg) { process.stderr.write(`blobs: ${msg}\n`); process.exit(2); }

async function store(name = "mapstory") {
  const siteID = process.env.NETLIFY_SITE_ID, token = process.env.NETLIFY_AUTH_TOKEN;
  if (!siteID || !token) fail("NETLIFY_SITE_ID and NETLIFY_AUTH_TOKEN are needed");
  const req = createRequire(resolve(siteDir, "package.json"));
  const { getStore } = await import(pathToFileURL(req.resolve("@netlify/blobs")).href);
  // MS_BLOBS_API_URL is only for the local test server (tests/test_service.py); production talks to Netlify.
  const apiURL = process.env.MS_BLOBS_API_URL || undefined;
  return getStore({ name, siteID, token, consistency: "strong", ...(apiURL ? { apiURL } : {}) });
}

async function main([cmd, a, b, c]) {
  if (cmd === "sale") {
    if (!PID.test(String(a || ""))) fail("bad payment id");
    const v = await (await store("app-sales")).get(`sale:${a}`, { type: "json" });
    return out({ state: (v && v.state) || null });
  }
  if (cmd !== "list" && !KEY.test(String(a || ""))) fail(`bad key: ${a}`);
  if (cmd === "list" && !/^(brief|order|video|skill):$/.test(String(a || ""))) fail(`bad prefix: ${a}`);
  const s = await store();
  if (cmd === "list") {
    const keys = [];
    // List everything and filter here: the store is small, and this works the same on Netlify and on the local test server.
    for await (const page of s.list({ paginate: true })) for (const bl of page.blobs) if (bl.key.startsWith(a)) keys.push(bl.key);
    return out(keys);
  }
  if (cmd === "get") {
    const r = await s.getWithMetadata(a, { type: "json" });
    return out({ value: r ? r.data : null, etag: r ? r.etag : null });
  }
  if (cmd === "set") {
    const value = JSON.parse(readFileSync(b, "utf8"));
    const r = await s.setJSON(a, value, c ? { onlyIfMatch: c } : {});
    return out({ ok: r ? r.modified !== false : true });
  }
  if (cmd === "put") {
    const data = readFileSync(b);
    const metadata = { name: String(c || "").slice(0, 80), sha256: createHash("sha256").update(data).digest("hex"), bytes: data.length };
    await s.set(a, data, { metadata });
    return out({ ok: true });
  }
  if (cmd === "meta") {
    const r = await s.getMetadata(a);
    return out({ metadata: r ? r.metadata : null });
  }
  if (cmd === "del") { await s.delete(a); return out({ ok: true }); }
  fail(`unknown command: ${cmd}`);
}

main(process.argv.slice(2)).catch((e) => fail(e && e.message ? e.message : String(e)));
