// Runs every PinVeil v2 attack script in its own process and fails if any attack worked.
// cd 00-hq/site && npm ci --ignore-scripts   (once: the server's dependencies)
// node 08-microapps/pinveil/security/attacks/run-all.mjs
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import path from "node:path";
const here = path.dirname(fileURLToPath(import.meta.url));
let bad = 0;
for (const f of ["api-attacks.mjs", "dash-attacks.mjs", "static-review.mjs"]) {
  const r = spawnSync(process.execPath, [path.join(here, f)], { stdio: "inherit" });
  if (r.status !== 0) bad++;
}
process.exitCode = bad ? 1 : 0;
