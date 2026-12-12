// Kalpa LLM router (A120): builds FreeLLMAPI's startup config from secrets at boot.
// Only providers with an official free tier whose terms we checked are allowed (allowed.json);
// the many unofficial "free" proxies FreeLLMAPI also supports are never enabled here.
const ALLOWED = require("./allowed.json");

// A244: PII-safe unless this deployment never sees customer data (no-training providers only).
function isPiiSafe(env) {
  return (env.ROUTER_ALLOW_TRAINING_PROVIDERS || "").trim() !== "1";
}

function build(env) {
  const keys = [];
  const piiSafe = isPiiSafe(env);
  for (const p of ALLOWED.providers) {
    if (piiSafe && p.pii !== true) continue;
    const v = (env[p.env] || "").trim();
    if (v) keys.push({ platform: p.platform, key: v, label: "kalpa", enabled: true });
  }
  // Only keys FreeLLMAPI's config schema knows: it rejects any other key and the router won't start.
  const cfg = { keys, routing: { strategy: "balanced" } };
  if (env.ROUTER_ADMIN_EMAIL && env.ROUTER_ADMIN_PASSWORD) {
    if (env.ROUTER_ADMIN_PASSWORD.length < 8) throw new Error("ROUTER_ADMIN_PASSWORD must be 8+ characters");
    cfg.admin = { email: env.ROUTER_ADMIN_EMAIL, password: env.ROUTER_ADMIN_PASSWORD };
  }
  return cfg;
}

if (require.main === module) {
  // Prints the config JSON on stdout for FREEAPI_CONFIG_JSON (no file on disk: works as any user, after restarts,
  // and keeps keys off the filesystem). Messages go to stderr; they name providers, never keys.
  const k = process.env.ENCRYPTION_KEY || "";
  if (!/^[0-9a-fA-F]{64}$/.test(k)) {
    console.error(`ENCRYPTION_KEY must be exactly 64 hex characters (got ${k.length}). Make a new one and paste all of it.`);
    process.exit(1);
  }
  // Hacker checklist (12 Dec 2026, "admin at signup"): the router is public, so it never starts without its admin login.
  // Akhil, 12 Dec 2026: "Both" (make the router require its admin login).
  if (!(process.env.ROUTER_ADMIN_EMAIL || "").trim() || !(process.env.ROUTER_ADMIN_PASSWORD || "")) {
    console.error("ROUTER_ADMIN_EMAIL and ROUTER_ADMIN_PASSWORD must both be set: the router is public and its dashboard needs a login.");
    process.exit(1);
  }
  const cfg = build(process.env);
  console.error(`router config: ${cfg.keys.length} provider key(s): ${cfg.keys.map((x) => x.platform).join(", ") || "none yet"}${isPiiSafe(process.env) ? " (PII-safe: no-training providers only)" : ""}`);
  process.stdout.write(JSON.stringify(cfg));
}
module.exports = { build, isPiiSafe };
