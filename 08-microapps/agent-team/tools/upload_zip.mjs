#!/usr/bin/env node
// b8 Agent Team Template: uploads the sold zip to Netlify Blobs (store "agentteam", key "zip:v1"), where
// /agent-team/api/file (00-hq/site/netlify/functions/_agentteam/core.mjs) reads it for paying buyers.
// The zip is built from the private pack, never from this public repo:
//   python3 /mnt/project-files/agent-template-pack/build-v1.py
//   NETLIFY_SITE_ID=... NETLIFY_AUTH_TOKEN=... node 08-microapps/agent-team/tools/upload_zip.mjs <path/to/agent-team-template-vX.Y.Z.zip> [--dry-run]
// Uses the site's pinned @netlify/blobs (run `npm ci --prefix 00-hq/site` first). Metadata: {name, sha256, bytes}.
// Refuses a file whose name is not agent-team-template-vX.Y.Z.zip, that is not a zip, or that holds caches or build paths.
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { basename, dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

export const NAME = /^agent-team-template-v\d{1,3}\.\d{1,3}\.\d{1,3}\.zip$/;
export const MAX_BYTES = 20 * 1024 * 1024;   // Netlify streams up to 20 MB from a function; v1.0.0 is ~155 KB
const BAD = [(n) => /__pycache__\/|\.pytest_cache\/|\.ruff_cache\//.test(n), (n) => n.endsWith(".pyc"), (n) => n === ".env" || n.endsWith("/.env"),
  (n) => n.includes("/audit/") && n.endsWith(".jsonl")];

// Names of the files inside a zip, read from its central directory (no unzip library needed).
export function zipNames(buf) {
  let end = -1;
  for (let i = buf.length - 22; i >= Math.max(0, buf.length - 65557); i--) if (buf.readUInt32LE(i) === 0x06054b50) { end = i; break; }
  if (end < 0) return null;
  const count = buf.readUInt16LE(end + 10), out = [];
  let p = buf.readUInt32LE(end + 16);
  for (let k = 0; k < count && p + 46 <= buf.length; k++) {
    if (buf.readUInt32LE(p) !== 0x02014b50) return null;
    const n = buf.readUInt16LE(p + 28), x = buf.readUInt16LE(p + 30), c = buf.readUInt16LE(p + 32);
    out.push(buf.toString("utf8", p + 46, p + 46 + n));
    p += 46 + n + x + c;
  }
  return out;
}

// [] when the file may be uploaded, else the reasons it may not.
export function problems(file, buf) {
  const why = [];
  if (!NAME.test(basename(file))) why.push("the file name must be agent-team-template-vX.Y.Z.zip");
  if (!buf.length || buf.length > MAX_BYTES) why.push(`the size must be 1 byte to ${MAX_BYTES} bytes`);
  const names = buf.length >= 4 && buf.readUInt32LE(0) === 0x04034b50 ? zipNames(buf) : null;
  if (!names) return [...why, "it is not a readable zip"];
  if (!names.every((n) => n.startsWith("agent-team-template/") && !n.includes(".."))) why.push("every file must sit under agent-team-template/");
  for (const n of names) if (BAD.some((bad) => bad(n))) why.push(`it holds ${n} (caches and logs never ship)`);
  for (const must of ["agent-team-template/README.md", "agent-team-template/LICENSE.md", "agent-team-template/agents/runner.py", "agent-team-template/docs/index.html"]) {
    if (!names.includes(must)) why.push(`${must} is missing`);
  }
  if (buf.includes("/mnt/project-files") || buf.includes("/home/claude")) why.push("a build path is inside the zip");
  return why;
}

async function main(argv) {
  const file = argv.find((a) => !a.startsWith("--"));
  if (!file) { console.error("usage: upload_zip.mjs <agent-team-template-vX.Y.Z.zip> [--dry-run]"); return 2; }
  const buf = readFileSync(file);
  const why = problems(file, buf);
  if (why.length) { console.error("STOP: " + why.join("; ")); return 1; }
  const metadata = { name: basename(file), sha256: createHash("sha256").update(buf).digest("hex"), bytes: buf.length };
  if (argv.includes("--dry-run")) { console.log(JSON.stringify({ ok: true, dry_run: true, ...metadata })); return 0; }
  const siteID = process.env.NETLIFY_SITE_ID, token = process.env.NETLIFY_AUTH_TOKEN;
  if (!siteID || !token) { console.error("NETLIFY_SITE_ID and NETLIFY_AUTH_TOKEN are needed (Akhil's own Netlify settings)"); return 2; }
  const site = resolve(dirname(fileURLToPath(import.meta.url)), "../../../00-hq/site");
  const { getStore } = await import(pathToFileURL(createRequire(resolve(site, "package.json")).resolve("@netlify/blobs")).href);
  await getStore({ name: "agentteam", siteID, token, consistency: "strong" }).set("zip:v1", buf, { metadata });
  console.log(JSON.stringify({ ok: true, ...metadata }));
  return 0;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) main(process.argv.slice(2)).then((c) => process.exit(c));
