// PinVeil v2 static review (pen test 22 Dec 2026): source checks for the browser kit, site pages, SDKs, WordPress plugin,
// MCP server and server logging. Reads files only. node 08-microapps/pinveil/security/attacks/static-review.mjs
import { readFileSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { check, report } from "./kit.mjs";

const PV = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../.."), ROOT = path.resolve(PV, "../..");
const read = (p) => readFileSync(path.join(PV, p), "utf8");
function walk(dir, ext, out = []) {
  for (const f of readdirSync(dir)) {
    const p = path.join(dir, f);
    if (f === "node_modules" || f === "vendor" || f === "test" || f === "tests") continue;
    if (statSync(p).isDirectory()) walk(p, ext, out); else if (ext.test(f)) out.push(p);
  }
  return out;
}
const rel = (p) => path.relative(ROOT, p);

// Browser code: no HTML sinks, no eval, no postMessage listeners, no secret keys handled.
const browser = [...walk(path.join(PV, "src"), /\.js$/), ...walk(path.join(PV, "packages/js/src"), /\.js$/), path.join(PV, "tap.js"),
  path.join(PV, "packages/wordpress/pinveil/assets/pinveil-wp.js")];
const sinks = browser.filter((f) => /\.innerHTML\s*=|outerHTML\s*=|insertAdjacentHTML|document\.write|\beval\(|new Function\(|addEventListener\(\s*["']message/.test(readFileSync(f, "utf8")));
check("ST1", "browser code has no HTML sinks, eval or message listeners (text goes in as text)", !sinks.length, sinks.map(rel).join(" "));
check("ST2", "browser kit refuses a secret key and sends no cookies", /pv_secret_/.test(read("packages/js/src/pad.js")) && /secret_key_in_browser/.test(read("packages/js/src/pad.js")) && /credentials: "omit"/.test(read("packages/js/src/api.js")));
check("ST3", "pad picture is shown with <img> (never fetched by script) and no referrer", /referrerpolicy: "no-referrer"/.test(read("packages/js/src/pad.js")) && /img\.src = api\.padUrl/.test(read("packages/js/src/pad.js")));
const stores = browser.filter((f) => /(localStorage|sessionStorage)\.setItem\([^)]*\b(token|secret|sk|pin|session)\b/i.test(readFileSync(f, "utf8")));
check("ST4", "no token, session, secret or PIN is written to browser storage", !stores.length, stores.map(rel).join(" "));
check("ST5", "phone page wipes the pairing code from the address bar at once", /history\.replaceState/.test(read("src/phone-page.js")));

// Server SDKs: refuse publishable keys in place of secret keys, refuse running in a browser, never follow redirects.
const node = read("packages/node/src/index.cjs"), py = read("packages/python/src/pinveil/__init__.py"), mcp = read("packages/mcp/src/server.js");
check("ST6", "Node SDK: refuses browsers and publishable keys, hides the key, never follows redirects", /browser_not_allowed/.test(node) && /publishable key/.test(node) && /enumerable: false/.test(node) && /redirect: "manual"/.test(node) && /redirect_refused/.test(node));
check("ST7", "Python SDK: hides the key in repr, never follows redirects (urllib would resend Authorization)", /def __repr__/.test(py) && /class _NoRedirect/.test(py) && /_OPENER\.open/.test(py) && !/urllib\.request\.urlopen\(/.test(py));
check("ST8", "webhook verifiers compare in constant time and check the timestamp", /timingSafeEqual/.test(node) && /hmac\.compare_digest/.test(py) && /timestamp_out_of_range/.test(node));
check("ST9", "MCP server: test keys only, never follows redirects, writes through the folder guard only", /pv_secret_live_/.test(mcp) && /redirect: "manual"/.test(mcp) && !/writeFileSync|appendFileSync/.test(mcp) && /flag: "wx"/.test(read("packages/mcp/src/fsguard.js")));

// WordPress plugin: capability checks, nonces, escaping, no redirects, secret never printed.
const wp = walk(path.join(PV, "packages/wordpress/pinveil"), /\.php$/).map((f) => [f, readFileSync(f, "utf8")]);
const all = wp.map(([, t]) => t).join("\n");
check("ST10", "WordPress: REST routes check a wp_rest nonce; settings need manage_options; API calls don't follow redirects", /wp_verify_nonce\(.*'wp_rest'/.test(all) && /current_user_can\( 'manage_options' \)/.test(all) && /'redirection' => 0/.test(all));
const rawEcho = wp.filter(([, t]) => /echo\s+\$(?!\w*esc)/.test(t) || /echo\s+(get_option|\$_(GET|POST|REQUEST))/.test(t));
check("ST11", "WordPress: nothing is echoed without escaping", !rawEcho.length, rawEcho.map(([f]) => rel(f)).join(" "));
check("ST12", "WordPress: the secret key field is never filled back in (only a masked hint)", /name="pinveil_secret_key" value=""/.test(all) && /pinveil_mask_key/.test(all) && /'show_in_rest' => false/.test(all));
check("ST13", "WordPress: a fixed PinVeil user only from an administrator's post; result bound to the visitor who started it", /user_can\( \(int\) \$post->post_author, 'manage_options' \)/.test(all) && /'wp_user' \]? ?!== get_current_user_id/.test(all.replace(/\['wp_user'\]/g, "'wp_user' ]")) || /\$meta\['wp_user'\] \) !== get_current_user_id\(\)/.test(all));

// Server logging: never bodies, PINs, tokens or user ids.
const srvDir = path.join(ROOT, "00-hq/site/netlify/functions/_pinveil");
const logs = readdirSync(srvDir).flatMap((f) => readFileSync(path.join(srvDir, f), "utf8").split("\n").filter((l) => /console\.(log|info|warn|error)/.test(l)).map((l) => f + ": " + l.trim()));
check("ST14", "server logs only a route pattern and a short error text", logs.every((l) => !/\b(body|pin|token|taps|lays|secret|user)\b\s*[,)]/.test(l)), logs.length + " log lines");

// Site pages: strict meta CSP; the HQ site adds a stricter header CSP for /pinveil/*.
const toml = readFileSync(path.join(ROOT, "00-hq/site/netlify.toml"), "utf8");
check("ST15", "HQ site sends a strict CSP (no 'unsafe-inline', form-action 'none', frame-ancestors 'none') for /pinveil/*", /for = "\/pinveil\/\*"[\s\S]{0,200}Content-Security-Policy = "[^"]*style-src 'self';[^"]*form-action 'none';[^"]*frame-ancestors 'none'/.test(toml));
// The sample shop's page gets its CSP as a header from examples/shop/server.mjs (it names the API's origin, known only at start).
const pages = walk(PV, /\.html$/).filter((f) => !f.includes("/packages/") && !f.includes("/examples/shop/"));
const shopSrv = readFileSync(path.join(PV, "examples/shop/server.mjs"), "utf8");
check("ST16b", "the sample shop sends a CSP header with no 'unsafe-inline' and frame-ancestors 'none'", /content-security-policy/.test(shopSrv) && /frame-ancestors 'none'/.test(shopSrv) && !/unsafe-inline|unsafe-eval/.test(shopSrv));
const weak = pages.filter((f) => { const m = /http-equiv="Content-Security-Policy" content="([^"]+)"/.exec(readFileSync(f, "utf8")); return !m || /unsafe-inline|unsafe-eval/.test(m[1]); });
check("ST16", "every PinVeil page has a meta CSP without 'unsafe-inline' or 'unsafe-eval'", !weak.length, weak.map(rel).join(" "));
const repo = pages.filter((f) => /github\.com\/[^"]*kalpa|gitlab\.com/i.test(readFileSync(f, "utf8")));
check("ST17", "no public page links the code repository", !repo.length, repo.map(rel).join(" "));

report("PinVeil v2 static review");
