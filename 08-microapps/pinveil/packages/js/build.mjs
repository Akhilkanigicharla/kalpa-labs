// Build: ESM (code-split, for bundlers) + two minified IIFEs for a plain <script> tag. Reports gzipped sizes
// and fails if dist/pinveil.min.js is 20 KB or more gzipped.
import { build } from "esbuild";
import { gzipSync } from "node:zlib";
import { readFileSync, rmSync, mkdirSync } from "node:fs";

const NOTICE = `/*! @kalpalabs/pinveil ${JSON.parse(readFileSync("package.json", "utf8")).version} (c) Kalpa Labs. All rights reserved.
 * Includes qrcode-generator 2.0.4, Copyright (c) 2009 Kazuhiko Arase, MIT licence
 * (http://www.opensource.org/licenses/mit-license.php). "QR Code" is a registered trademark of DENSO WAVE INCORPORATED. */`;
const PHONE_NOTICE = NOTICE.split("\n")[0] + " */";

rmSync("dist", { recursive: true, force: true });
mkdirSync("dist", { recursive: true });
const common = { bundle: true, target: "es2020", legalComments: "none", logLevel: "warning" };

await build({
  ...common,
  entryPoints: { index: "src/index.js", phone: "src/phone.js", react: "src/react.js", vue: "src/vue.js", svelte: "src/svelte.js" },
  outdir: "dist/esm", format: "esm", splitting: true, external: ["react", "vue"], banner: { js: NOTICE },
});
await build({ ...common, entryPoints: ["src/iife.js"], outfile: "dist/pinveil.min.js", format: "iife", globalName: "PinVeil", minify: true, banner: { js: NOTICE } });
await build({ ...common, entryPoints: ["src/phone-iife.js"], outfile: "dist/pinveil-phone.min.js", format: "iife", globalName: "PinVeilPhone", minify: true, banner: { js: PHONE_NOTICE } });

const size = (f) => { const b = readFileSync(f); return { raw: b.length, gz: gzipSync(b, { level: 9 }).length }; };
const kb = (n) => (n / 1024).toFixed(1) + " KB";
for (const f of ["dist/pinveil.min.js", "dist/pinveil-phone.min.js"]) { const s = size(f); console.log(`${f}: ${kb(s.raw)} raw, ${kb(s.gz)} gzipped`); }
if (size("dist/pinveil.min.js").gz >= 20 * 1024) { console.error("Size budget broken: pinveil.min.js must stay under 20 KB gzipped."); process.exit(1); }
