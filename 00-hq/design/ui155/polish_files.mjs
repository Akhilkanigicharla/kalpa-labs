#!/usr/bin/env node
// The machine rows of DESIGN-POLISH.md for the named files or folders only: {check: "file, first hit"}. Used by ui155.py.
import fs from 'node:fs';
import path from 'node:path';
import { CHECKS, files } from '../polishcheck.mjs';

const root = process.cwd(), out = {};  // run from the checkout that is scored
for (const f of process.argv.slice(2).flatMap(files)) {
  const text = fs.readFileSync(f, 'utf8');
  for (const [id, , , run] of CHECKS) {
    const hits = out[id] ? [] : run(text, f) || [];
    if (hits.length) out[id] = `${path.relative(root, f)}, ${hits[0]}`;
  }
}
console.log(JSON.stringify(out));
