#!/usr/bin/env node
// Copies the Chart Story web app (08-microapps/chart-story/web) to the company site folder 00-hq/site/chart-story/,
// plus the Kalpa design tokens, so the site serves it at /chart-story/. `--check` changes nothing and exits 1 if the
// copy has drifted (CI). Run after any change in web/:  node 08-microapps/chart-story/tools/sync_web.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const SRC = path.join(ROOT, '08-microapps/chart-story/web');
const DST = path.join(ROOT, '00-hq/site/chart-story');
const EXTRA = { 'tokens.css': path.join(ROOT, '00-hq/design/tokens.css') };
const check = process.argv.includes('--check');

function list(dir, base = dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((e) => {
    const p = path.join(dir, e.name);
    if (e.name.startsWith('.')) return [];
    return e.isDirectory() ? list(p, base) : [path.relative(base, p)];
  });
}

const want = new Map(list(SRC).map((f) => [f, path.join(SRC, f)]));
for (const [k, v] of Object.entries(EXTRA)) want.set(k, v);
const have = fs.existsSync(DST) ? list(DST) : [];
const drift = [];
for (const [rel, src] of want) {
  const dst = path.join(DST, rel);
  const same = fs.existsSync(dst) && fs.readFileSync(dst).equals(fs.readFileSync(src));
  if (!same) { drift.push(`changed: ${rel}`); if (!check) { fs.mkdirSync(path.dirname(dst), { recursive: true }); fs.copyFileSync(src, dst); } }
}
for (const rel of have) if (!want.has(rel)) { drift.push(`extra: ${rel}`); if (!check) fs.rmSync(path.join(DST, rel)); }
if (check) {
  if (drift.length) { console.log(`Chart Story site copy is out of date (run tools/sync_web.mjs):\n  ${drift.join('\n  ')}`); process.exit(1); }
  console.log(`Chart Story site copy matches web/ (${want.size} files).`);
} else console.log(`Chart Story synced to 00-hq/site/chart-story/ (${drift.length} file(s) updated, ${want.size} in all).`);
