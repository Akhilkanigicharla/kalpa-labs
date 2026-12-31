// Builds Map Story Studio into the company site folder (00-hq/site/map-story/), which is what Netlify serves:
//   studio.js            src/main.js bundled and minified by esbuild (no source map: anti-clone row 5 / eng 121, 144)
//   trip/trip.min.js         src/trip/main.js, the trip video maker (three.js inside)
//   ../pay/qr.min.js       src/pay-qr.js, the QR drawing of the shared pay sheet (00-hq/site/pay/)
//   data/world-v1.json   the skill's Natural Earth map, trimmed for the web (places >= 50,000 people or capitals; lake boxes)
//   fonts/NotoSerif-Bold.ttf  serif for cards and stamps (SIL OFL 1.1, from the skill's assets)
// node tools/build.mjs           write the files
// node tools/build.mjs --check   fail if a committed file differs from a fresh build (CI runs this)
import { build } from "esbuild";
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { webWorld } from "./webworld.mjs";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const here = (p) => fileURLToPath(new URL(p, import.meta.url));
const SKILL = here("../../skill/map-story/assets/");
const OUT = here("../../../../00-hq/site/map-story/");
const check = process.argv.includes("--check");
let stale = [];

function emit(path, content) {
  if (check) {
    if (!existsSync(path) || !readFileSync(path).equals(Buffer.from(content))) stale.push(path.replace(OUT, "00-hq/site/map-story/"));
    return;
  }
  mkdirSync(path.replace(/[^/]+$/, ""), { recursive: true });
  writeFileSync(path, content);
}

execFileSync(process.execPath, [here("examples.mjs"), ...(check ? ["--check"] : [])], { stdio: "inherit" });
emit(OUT + "data/world-v1.json", JSON.stringify(webWorld(JSON.parse(readFileSync(SKILL + "world.json", "utf8")))));
emit(OUT + "fonts/NotoSerif-Bold.ttf", readFileSync(SKILL + "fonts/NotoSerif-Bold.ttf"));
emit(OUT + "fonts/OFL.txt", readFileSync(SKILL + "fonts/OFL.txt"));
const res = await build({
  entryPoints: [here("../src/main.js")], bundle: true, format: "iife", target: ["es2020"], minify: true, write: false,
  sourcemap: false, legalComments: "inline", charset: "utf8", logLevel: "warning",
  banner: { js: "/* Kalpa Map Story Studio. (c) 2026 Kalpa Labs. Bundles mp4-muxer (MIT, Vanilagy). */" },
});
emit(OUT + "studio.js", res.outputFiles[0].contents);
const trip = await build({
  entryPoints: [here("../src/trip/main.js")], bundle: true, format: "iife", target: ["es2022"], minify: true, write: false,
  sourcemap: false, legalComments: "inline", charset: "utf8", logLevel: "warning",
  banner: { js: "/* Kalpa Map Story trip video maker. (c) 2026 Kalpa Labs. Bundles three.js (MIT) and mp4-muxer (MIT, Vanilagy). */" },
});
emit(OUT + "trip/trip.min.js", trip.outputFiles[0].contents);
const qr = await build({
  entryPoints: [here("../src/pay-qr.js")], bundle: true, format: "iife", target: ["es2020"], minify: true, write: false,
  sourcemap: false, legalComments: "none", charset: "utf8", logLevel: "warning",
  banner: { js: "/* Kalpa pay sheet: QR drawing. Bundles qrcode-generator 2.0.4, (c) 2009 Kazuhiko Arase (MIT, opensource.org/licenses/MIT). */" },
});
emit(OUT + "../pay/qr.min.js", qr.outputFiles[0].contents);
if (check && stale.length) { console.error("STALE build output (run npm run build in 08-microapps/map-story/web):\n" + stale.join("\n")); process.exit(1); }
console.log(check ? "map-story build: up to date" : "map-story build: written");
