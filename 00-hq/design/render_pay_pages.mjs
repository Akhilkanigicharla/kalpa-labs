// Writes the server-rendered pay pages (kits + apps) as static files into 00-hq/site so ui_audit.py can picture them
// at 390 px like every other page. CI only: the files are never committed (see .gitignore) and use made-up test keys.
import { copyFileSync, mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as kits from "../site/netlify/functions/_kits/pay-core.mjs";
import * as apps from "../site/netlify/functions/_apps/pay-core.mjs";
import { standPage } from "../site/netlify/functions/_apps/stand.mjs";

const SITE = join(dirname(fileURLToPath(import.meta.url)), "..", "site");
const env = { RAZORPAY_KEY_ID: "rzp_test_AUDIT0nly", RAZORPAY_KEY_SECRET: "audit-only", APP_UNLOCK_SECRET: "a".repeat(40) };
// Photo Studio ships paused until /apps/photo/ is live (24 Dec 2026); switched on in memory here so the on-sale page is pictured.
apps.product("photo-in").on_sale = true;
const pages = [
  ["kits/pay/ssc-cgl", () => kits.payPage("ssc-cgl", { env })],
  ["kits/pay/ssc-cgl-closed", () => kits.payPage("ssc-cgl", { env: {} })],
  ["apps/pay/photo-in", () => apps.payPage("photo-in", { env })],
  ["apps/pay/naming-kit", () => apps.payPage("naming-kit", { env })],
  ["apps/stand", () => standPage({ env })],
];
// the deploy copies the design tokens to /apps/tokens.css (00-hq/launch/stage_apps.sh); do the same here
mkdirSync(join(SITE, "apps"), { recursive: true });
copyFileSync(join(SITE, "..", "design", "tokens.css"), join(SITE, "apps", "tokens.css"));
for (const [path, make] of pages) {
  const res = await make();
  const html = await res.text();
  mkdirSync(join(SITE, path), { recursive: true });
  writeFileSync(join(SITE, path, "index.html"), html);
  console.log(res.status, path);
}
