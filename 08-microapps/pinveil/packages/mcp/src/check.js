// pinveil_check_integration: reads a project (read-only) and reports the three mistakes that break PinVeil's
// security: a secret key in browser code, no server-side /verify, and trusting the browser's done event.
// Keys are never echoed back: findings show only the prefix and last four characters.
import { readdirSync, lstatSync, readFileSync } from "node:fs";
import path from "node:path";

const SKIP_DIRS = new Set(["node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", "out", "coverage", "vendor", ".venv", "venv", "__pycache__", ".cache", ".turbo", "target"]);
const EXT = /\.(m?[jt]sx?|cjs|vue|svelte|html?|php|py|astro|env(\..+)?)$/i;
const MAX_FILES = 3000, MAX_BYTES = 512 * 1024;

const SECRET = /\bpv_secret_(live|test)_[A-Za-z0-9_-]{8,}/g;
const PUBLIC_ENV = /\b(NEXT_PUBLIC|VITE|REACT_APP|PUBLIC|NUXT_PUBLIC|EXPO_PUBLIC|GATSBY)_[A-Z0-9_]*PINVEIL[A-Z0-9_]*SECRET[A-Z0-9_]*|\b(NEXT_PUBLIC|VITE|REACT_APP|PUBLIC|NUXT_PUBLIC|EXPO_PUBLIC|GATSBY)_[A-Z0-9_]*SECRET[A-Z0-9_]*PINVEIL[A-Z0-9_]*/g;
const USES_PAD = /PinVeil\.mount\s*\(|<PinVeilPad\b|from\s*["']@kalpalabs\/pinveil(\/(react|vue|svelte))?["']|usePinVeil\s*\(|<pin-veil-pad\b|use:pinveil\b|\[pinveil[\s\]]|class=["']pinveil-wp/;
const SERVER_VERIFY = /\/verify\b|\bpv\.verify\s*\(|\.verify\s*\(\s*(session|s\.session|sid|ses)|PinVeil_API::verify|pinveil\/v1\/result|verify_webhook|\bpinveil_verified\b/;
const DONE_HOOK = /(onDone\s*[:=(]|@done\s*=|on:done|addEventListener\(\s*["']pinveil-done["'])/g;
const TRUSTS = /(location\.(href|assign|replace)|router\.(push|replace)|navigate\s*\(|redirect\s*\(|set(Authed|Authenticated|Verified|Unlocked|LoggedIn|IsVerified)\s*\(|(verified|unlocked|authed|authenticated|isVerified|loggedIn)\s*=\s*true|localStorage\.setItem|document\.cookie\s*=)/;
const ASKS_SERVER = /\b(fetch|axios|\$fetch|ky|post|request|mutate|trpc|useMutation|submit)\b\s*[.(]/;

function isClientFile(rel, text) {
  const p = rel.replace(/\\/g, "/");
  if (/\.(html?|vue|svelte|jsx|tsx|astro)$/i.test(p)) return !/\/api\/|route\.[jt]s$|server\./i.test(p);
  if (/^["']use client["']/m.test(text)) return true;
  if (/(^|\/)(public|static|client|components|frontend|web|assets)\//i.test(p) && /\.(m?js|ts)$/i.test(p)) return true;
  if (/(^|\/)src\/(app|pages)\//.test(p) && !/\/api\/|route\.[jt]s$|\+server\.|\.server\./.test(p)) return true;
  if (/from\s+["']@kalpalabs\/pinveil(\/(react|vue|svelte))?["']|PinVeil\.mount\s*\(/.test(text)) return true;
  return false;
}
const isEnvFile = (rel) => /(^|\/)\.env(\..+)?$/.test(rel.replace(/\\/g, "/"));
const mask = (k) => k.slice(0, 8) + "…" + k.slice(-4);
const lineOf = (text, i) => text.slice(0, i).split("\n").length;

function* files(root) {
  const stack = [""];
  let n = 0;
  while (stack.length) {
    const rel = stack.pop();
    let entries;
    try { entries = readdirSync(path.join(root, rel), { withFileTypes: true }); } catch { continue; }
    for (const e of entries) {
      const r = rel ? rel + "/" + e.name : e.name;
      if (e.isSymbolicLink()) continue;
      if (e.isDirectory()) { if (!SKIP_DIRS.has(e.name)) stack.push(r); continue; }
      if (!e.isFile() || !(EXT.test(e.name) || /^\.env/.test(e.name))) continue;
      if (++n > MAX_FILES) return;
      yield r;
    }
  }
}

export function checkIntegration(root) {
  const findings = [];
  let usesPad = false, serverVerifies = false, scanned = 0, truncated = false;
  for (const rel of files(root)) {
    const full = path.join(root, rel);
    let st;
    try { st = lstatSync(full); } catch { continue; }
    if (st.size > MAX_BYTES) { truncated = true; continue; }
    const text = readFileSync(full, "utf8");
    scanned++;
    const client = isClientFile(rel, text);
    const add = (severity, rule, i, message, fix) => findings.push({ severity, rule, file: rel, line: i == null ? null : lineOf(text, i), message, fix });

    for (const m of text.matchAll(SECRET)) {
      const live = m[1] === "live";
      if (client) add("error", "secret-key-in-client", m.index, `A secret key (${mask(m[0])}) is in browser code. Anyone can read it and act as your server.`, "Delete it here, rotate it in the PinVeil dashboard, and call PinVeil only from your server with PINVEIL_SECRET_KEY.");
      else if (isEnvFile(rel)) { if (live && !/\.example$|\.sample$/.test(rel)) add("warning", "live-key-in-env-file", m.index, `A live secret key (${mask(m[0])}) is in ${rel}. Make sure this file is in .gitignore and never committed.`, "Keep live keys in your host's secret settings."); }
      else add(live ? "error" : "warning", "hard-coded-secret-key", m.index, `A secret key (${mask(m[0])}) is written into the code.`, "Read it from process.env.PINVEIL_SECRET_KEY (or os.environ) instead, and rotate it if this file was ever committed.");
    }
    for (const m of text.matchAll(PUBLIC_ENV)) add("error", "secret-key-in-public-env", m.index, `${m[0]} is a public build variable: its value is shipped to every browser.`, "Use a server-only name such as PINVEIL_SECRET_KEY.");

    if (USES_PAD.test(text)) usesPad = true;
    if (!client && SERVER_VERIFY.test(text) && /pinveil|PinVeil/.test(text)) serverVerifies = true;

    if (client) {
      for (const m of text.matchAll(DONE_HOOK)) {
        const body = text.slice(m.index, m.index + 600);
        if (TRUSTS.test(body) && !ASKS_SERVER.test(body)) {
          add("error", "trusts-browser-done", m.index, "The done handler unlocks or redirects without asking your server. The done event only means 'finished', not 'correct'.", "In onDone, send the session id to your server; let it call /verify and decide.");
        }
      }
    }
  }
  if (usesPad && !serverVerifies) {
    findings.push({ severity: "error", rule: "missing-server-verify", file: null, line: null, message: "The project shows a PinVeil pad but no server code calls /verify, so nothing checks whether the PIN was right.", fix: "Add a server route that calls verify(session) with the secret key and returns ok only for result === \"match\" for the logged-in user." });
  }
  const errors = findings.filter((f) => f.severity === "error").length;
  return { ok: errors === 0, errors, warnings: findings.length - errors, scanned_files: scanned, skipped_large_files: truncated, uses_pad: usesPad, server_verifies: serverVerifies, findings };
}
