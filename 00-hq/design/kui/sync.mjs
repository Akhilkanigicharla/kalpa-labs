#!/usr/bin/env node
// Copies the Kalpa UI system (this folder: kalpa-ui.css + fonts + licences) to every site that serves it.
//   node 00-hq/design/kui/sync.mjs          copy
//   node 00-hq/design/kui/sync.mjs --check  exit 1 if any copy differs (run by the Kalpa quality workflow)
// Tab Lifeboat gets its copy at build time (04-extensions/site/build.mjs -> vendor/kui/).
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(here, "../../..");
export const TARGETS = ["00-hq/site/kui", "08-microapps/pinveil/kui", "00-hq/site/tab-lifeboat/vendor/kui", "04-extensions/src/assets/kui"];
export const FILES = fs.readdirSync(here).filter((f) => /\.(css|woff2|txt)$/.test(f)).sort();
// The Tab Lifeboat popup and settings bundle only the Latin type they use (store package size); every site gets all files.
const ONLY = { "04-extensions/src/assets/kui": /^(IBMPlexSans-latin(-ext)?\.woff2|IBMPlexMono-latin-500\.woff2|OFL-ibm-plex\.txt)$/ };

const check = process.argv.includes("--check");
let bad = 0;
for (const t of TARGETS) {
  const dir = path.join(root, t);
  if (!check) fs.mkdirSync(dir, { recursive: true });
  for (const f of FILES.filter((f) => !ONLY[t] || ONLY[t].test(f))) {
    const src = fs.readFileSync(path.join(here, f));
    const dst = path.join(dir, f);
    const same = fs.existsSync(dst) && Buffer.compare(src, fs.readFileSync(dst)) === 0;
    if (same) continue;
    if (check) { console.log(`DRIFT ${t}/${f}`); bad++; } else fs.writeFileSync(dst, src);
  }
}
if (check && bad) { console.log(`${bad} file(s) differ from 00-hq/design/kui. Run: node 00-hq/design/kui/sync.mjs`); process.exit(1); }
console.log(check ? `kui copies OK (${TARGETS.length} sites, ${FILES.length} files)` : `kui copied to ${TARGETS.join(", ")}`);
