// PinVeil MCP server: tools for coding agents (Claude Code, Cursor, VS Code). Test keys only.
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { z } from "zod";
import { readFileSync, existsSync } from "node:fs";
import { FRAMEWORK_NAMES, plan, RULES } from "./frameworks.js";
import { resolveRoot, inside, writeNew, appendLines, diffNew, diffAppend } from "./fsguard.js";
import { checkIntegration } from "./check.js";

export const VERSION = "0.2.0";
const DEFAULT_API_BASE = "https://kalpalabs.dpdns.org/pinveil/api/v1";

const text = (obj) => ({ content: [{ type: "text", text: typeof obj === "string" ? obj : JSON.stringify(obj, null, 2) }] });
const problem = (message) => ({ isError: true, content: [{ type: "text", text: message }] });

/** The test key from the environment; live keys are refused so an agent can never touch real customers. */
function testKey(env) {
  const k = env.PINVEIL_SECRET_KEY;
  if (!k) return { error: "Set PINVEIL_SECRET_KEY to a pv_secret_test_… key in this MCP server's environment (see README)." };
  if (/^pv_secret_live_/.test(k)) return { error: "PINVEIL_SECRET_KEY is a live key. This tool works with test keys (pv_secret_test_…) only." };
  if (!/^pv_secret_test_[A-Za-z0-9_-]{8,}$/.test(k)) return { error: "PINVEIL_SECRET_KEY must be a pv_secret_test_… key." };
  return { key: k };
}
function apiBase(env) {
  const b = String(env.PINVEIL_API_BASE || DEFAULT_API_BASE).replace(/\/+$/, "");
  const u = new URL(b);
  const local = ["localhost", "127.0.0.1", "[::1]"].includes(u.hostname);
  if (u.protocol !== "https:" && !(local && u.protocol === "http:")) throw new Error("PINVEIL_API_BASE must use https (http only for localhost).");
  return b;
}
async function call(env, fetchImpl, key, method, p, body) {
  const res = await fetchImpl(apiBase(env) + p, {
    method, signal: AbortSignal.timeout(10000), redirect: "manual",   // a redirect would carry the key elsewhere: never followed
    headers: Object.assign({ authorization: "Bearer " + key, accept: "application/json", "user-agent": "pinveil-mcp/" + VERSION }, body ? { "content-type": "application/json" } : {}),
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  if (!res.ok) {
    const e = (data && data.error) || {};
    const err = new Error((e.code || "http_" + res.status) + ": " + (e.message || "PinVeil answered " + res.status));
    err.status = res.status;
    throw err;
  }
  return data;
}

export function createServer({ env = process.env, fetch: fetchImpl = globalThis.fetch } = {}) {
  const server = new McpServer({ name: "pinveil", version: VERSION }, {
    instructions: "PinVeil adds a PIN pad whose digits never enter the web page. Start with pinveil_quickstart, apply with pinveil_add_to_project (preview first), test with pinveil_create_test_session + pinveil_verify, and finish with pinveil_check_integration. " + RULES.join(" "),
  });
  const Framework = z.enum(FRAMEWORK_NAMES);

  server.registerTool("pinveil_quickstart", {
    title: "PinVeil quickstart",
    description: "Install commands and ready-to-paste client + server code for one framework, with the rules that keep PinVeil secure.",
    inputSchema: { framework: Framework.describe("Your stack: " + FRAMEWORK_NAMES.join(", ")) },
    annotations: { readOnlyHint: true, openWorldHint: false },
  }, async ({ framework }) => {
    const p = plan(framework);
    const md = [`# PinVeil quickstart: ${framework}`, "", "## Install", ...p.install.map((l) => "    " + l), ""];
    if (p.env.length) md.push("## Environment (server only)", ...p.env.map((l) => "    " + l), "");
    for (const f of p.files) md.push(`## ${f.path}`, "```", f.content.trimEnd(), "```", "");
    md.push("## Rules", ...p.rules.map((r) => "- " + r));
    return { content: [{ type: "text", text: md.join("\n") }] };
  });

  server.registerTool("pinveil_add_to_project", {
    title: "Add PinVeil to a project",
    description: "Shows a patch (new files + .env.example line) that adds PinVeil to the project folder. Writes only when apply is true, only inside that folder, and never overwrites an existing file.",
    inputSchema: {
      folder: z.string().min(1).max(4096).describe("Absolute path of the project folder"),
      framework: Framework,
      apply: z.boolean().optional().describe("true to write the files; leave out to preview"),
    },
    annotations: { readOnlyHint: false, destructiveHint: false, idempotentHint: true, openWorldHint: false },
  }, async ({ folder, framework, apply }) => {
    let root;
    try { root = resolveRoot(folder); } catch (e) { return problem(e.message); }
    const p = plan(framework);
    const patches = [], results = [];
    try {
      for (const f of p.files) {
        const target = inside(root, f.path);
        if (existsSync(target)) { results.push({ path: f.path, status: "skipped: file exists" }); continue; }
        patches.push(diffNew(f.path, f.content));
        if (apply) results.push(writeNew(root, f.path, f.content));
      }
      if (p.env.length) {
        const target = inside(root, ".env.example");
        const have = existsSync(target) ? readFileSync(target, "utf8") : "";
        const add = p.env.filter((l) => !have.split(/\r?\n/).some((h) => h.split("=")[0] === l.split("=")[0]));
        if (add.length) { patches.push(diffAppend(".env.example", have, add)); if (apply) results.push(appendLines(root, ".env.example", add)); }
      }
    } catch (e) { return problem(e.message); }
    const out = { folder: root, framework, applied: !!apply, install: p.install, patch: patches.join("\n"), results, next: apply ? "Run the install lines, set PINVEIL_SECRET_KEY on the server, then run pinveil_check_integration." : "Nothing was written. Call again with apply: true to write these files." };
    return text(out);
  });

  server.registerTool("pinveil_create_test_session", {
    title: "Create a PinVeil test session",
    description: "Uses the pv_secret_test_ key from PINVEIL_SECRET_KEY (live keys are refused). Optionally sets a test PIN for the user first, then starts a session and returns session, token and pair_url for the browser.",
    inputSchema: {
      user: z.string().regex(/^[A-Za-z0-9._@-]{1,64}$/).default("test_user").describe("Test user id"),
      mode: z.enum(["shuffle", "shift", "veil"]).default("shuffle"),
      pin: z.string().regex(/^[0-9]{4,8}$/).optional().describe("Optional test PIN to set first (4-8 digits, not a real person's PIN)"),
    },
    annotations: { readOnlyHint: false, destructiveHint: false, openWorldHint: true },
  }, async ({ user, mode, pin }) => {
    const k = testKey(env);
    if (k.error) return problem(k.error);
    try {
      if (pin) await call(env, fetchImpl, k.key, "POST", "/accounts", { user, pin });
      const s = await call(env, fetchImpl, k.key, "POST", "/sessions", { user, mode });
      return text({ session: s.session, token: s.token, mode: s.mode, length: s.length, expires_at: s.expires_at, pair_url: s.pair_url, next: "Mount the pad with session + token, enter the PIN, then call pinveil_verify with this session." });
    } catch (e) { return problem("PinVeil refused: " + e.message); }
  });

  server.registerTool("pinveil_verify", {
    title: "Verify a PinVeil test session",
    description: "Reads the result of a finished test session (once), with the pv_secret_test_ key from PINVEIL_SECRET_KEY. Live keys are refused.",
    inputSchema: { session: z.string().regex(/^ses_[A-Za-z0-9_-]{8,64}$/) },
    annotations: { readOnlyHint: false, destructiveHint: false, openWorldHint: true },
  }, async ({ session }) => {
    const k = testKey(env);
    if (k.error) return problem(k.error);
    try { return text(await call(env, fetchImpl, k.key, "POST", "/verify", { session })); }
    catch (e) { return problem(e.status === 404 ? "Not finished yet, already verified once, or not your session." : "PinVeil refused: " + e.message); }
  });

  server.registerTool("pinveil_check_integration", {
    title: "Check a PinVeil integration",
    description: "Reads the project (no writes) and reports: secret keys in browser code or public env vars, no server-side /verify, and code that trusts the browser's done event.",
    inputSchema: { folder: z.string().min(1).max(4096).describe("Absolute path of the project folder") },
    annotations: { readOnlyHint: true, openWorldHint: false },
  }, async ({ folder }) => {
    let root;
    try { root = resolveRoot(folder); } catch (e) { return problem(e.message); }
    return text(checkIntegration(root));
  });

  return server;
}
